use rusqlite::{params, Connection, Result};
use serde_json::{json, Value};
use std::collections::HashMap;
use chrono::{NaiveDateTime, Utc, Duration, Timelike};
use rand::Rng;

pub fn get_conn() -> Result<Connection> {
    let db_path = crate::sync::get_local_db_path();
    let conn = Connection::open(&db_path)?;
    conn.busy_timeout(std::time::Duration::from_millis(5000))?;
    Ok(conn)
}

pub fn find_pdf_relative_path(base_path: &str, filename: &str) -> Option<String> {
    fn walk(dir: &std::path::Path, target: &str, base: &std::path::Path) -> Option<String> {
        if let Ok(entries) = std::fs::read_dir(dir) {
            for entry in entries.filter_map(Result::ok) {
                let path = entry.path();
                if path.is_dir() {
                    if let Some(name) = path.file_name().and_then(|n| n.to_str()) {
                        if name.starts_with('.') || name == "target" || name == "Cerebrum_IA" {
                            continue;
                        }
                    }
                    if let Some(found) = walk(&path, target, base) {
                        return Some(found);
                    }
                } else if path.is_file() {
                    if let Some(name) = path.file_name().and_then(|n| n.to_str()) {
                        if name.eq_ignore_ascii_case(target) {
                            if let Ok(rel) = path.strip_prefix(base) {
                                return Some(rel.to_string_lossy().replace("\\", "/"));
                            }
                        }
                    }
                }
            }
        }
        None
    }
    walk(std::path::Path::new(base_path), filename, std::path::Path::new(base_path))
}

pub fn extract_pdf_from_html(resposta: &str) -> (String, Option<String>, Option<i64>) {
    if let Ok(re_pdf) = regex::Regex::new(r#"(?s)<div class="pdf-link-wrapper"[^>]*>.*?openPdfFile\('([^']*)',\s*(\d+)\).*?</div>"#) {
        if let Some(caps) = re_pdf.captures(resposta) {
            let pdf_path = caps.get(1).map(|m| m.as_str().to_string());
            let pdf_page = caps.get(2).and_then(|m| m.as_str().parse::<i64>().ok()).unwrap_or(1);
            let new_resposta = re_pdf.replace(resposta, "").to_string();
            let mut clean_resp = new_resposta.trim().to_string();
            while clean_resp.ends_with("<br>") || clean_resp.ends_with("<br/>") || clean_resp.ends_with("<br />") {
                if clean_resp.ends_with("<br>") {
                    clean_resp = clean_resp[..clean_resp.len()-4].trim().to_string();
                } else if clean_resp.ends_with("<br/>") {
                    clean_resp = clean_resp[..clean_resp.len()-5].trim().to_string();
                } else if clean_resp.ends_with("<br />") {
                    clean_resp = clean_resp[..clean_resp.len()-6].trim().to_string();
                }
            }
            return (clean_resp, pdf_path, Some(pdf_page));
        }
    }
    (resposta.to_string(), None, None)
}

pub fn init_db(conn: &Connection) -> Result<()> {
    conn.execute(
        "CREATE TABLE IF NOT EXISTS user (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username VARCHAR(80) UNIQUE NOT NULL,
            email VARCHAR(120) UNIQUE NOT NULL,
            password_hash VARCHAR(128) NOT NULL,
            active_concurso_id INTEGER,
            limite_diario INTEGER DEFAULT 30,
            tema VARCHAR(10) DEFAULT 'dark',
            limite_conceitos INTEGER DEFAULT 20
        )",
        [],
    )?;

    conn.execute(
        "CREATE TABLE IF NOT EXISTS concurso (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            usuario_id INTEGER,
            nome VARCHAR(100) NOT NULL,
            descricao TEXT,
            FOREIGN KEY(usuario_id) REFERENCES user(id) ON DELETE CASCADE
        )",
        [],
    )?;


    conn.execute(
        "CREATE TABLE IF NOT EXISTS materia (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            concurso_id INTEGER NOT NULL,
            nome VARCHAR(100) NOT NULL,
            FOREIGN KEY(concurso_id) REFERENCES concurso(id) ON DELETE CASCADE
        )",
        [],
    )?;

    conn.execute(
        "CREATE TABLE IF NOT EXISTS flashcard (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            materia_id INTEGER NOT NULL,
            pergunta TEXT NOT NULL,
            resposta TEXT NOT NULL,
            assunto VARCHAR(200),
            tipo VARCHAR(20) DEFAULT 'questao',
            FOREIGN KEY(materia_id) REFERENCES materia(id) ON DELETE CASCADE
        )",
        [],
    )?;

    conn.execute(
        "CREATE TABLE IF NOT EXISTS progresso_card (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            usuario_id INTEGER NOT NULL,
            flashcard_id INTEGER NOT NULL,
            intervalo INTEGER DEFAULT 0,
            e_factor REAL DEFAULT 2.5,
            repeticoes INTEGER DEFAULT 0,
            proxima_revisao DATETIME DEFAULT CURRENT_TIMESTAMP,
            estado VARCHAR(20) DEFAULT 'novo',
            FOREIGN KEY(usuario_id) REFERENCES user(id) ON DELETE CASCADE,
            FOREIGN KEY(flashcard_id) REFERENCES flashcard(id) ON DELETE CASCADE
        )",
        [],
    )?;

    conn.execute(
        "CREATE TABLE IF NOT EXISTS historico_revisao (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            usuario_id INTEGER NOT NULL,
            flashcard_id INTEGER NOT NULL,
            nota_selecionada INTEGER NOT NULL,
            data_resposta DATETIME DEFAULT CURRENT_TIMESTAMP,
            tempo_resposta_segundos REAL NOT NULL,
            FOREIGN KEY(usuario_id) REFERENCES user(id) ON DELETE CASCADE,
            FOREIGN KEY(flashcard_id) REFERENCES flashcard(id) ON DELETE CASCADE
        )",
        [],
    )?;

    conn.execute(
        "CREATE TABLE IF NOT EXISTS metricas_aprendizado_usuario (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            usuario_id INTEGER NOT NULL,
            materia_id INTEGER NOT NULL,
            taxa_esquecimento_atual REAL DEFAULT 0.0,
            tempo_medio_resposta REAL DEFAULT 0.0,
            modificador_peso_ia REAL DEFAULT 1.0,
            FOREIGN KEY(usuario_id) REFERENCES user(id) ON DELETE CASCADE,
            FOREIGN KEY(materia_id) REFERENCES materia(id) ON DELETE CASCADE
        )",
        [],
    )?;

    conn.execute(
        "CREATE TABLE IF NOT EXISTS metricas_assunto (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            usuario_id INTEGER NOT NULL,
            assunto VARCHAR(200) NOT NULL,
            materia_id INTEGER,
            total_revisoes INTEGER DEFAULT 0,
            total_erros INTEGER DEFAULT 0,
            taxa_erro REAL DEFAULT 0.0,
            modificador_ia REAL DEFAULT 1.0,
            FOREIGN KEY(usuario_id) REFERENCES user(id) ON DELETE CASCADE,
            FOREIGN KEY(materia_id) REFERENCES materia(id) ON DELETE CASCADE
        )",
        [],
    )?;

    // Add columns dynamically for temporary extra daily limit
    let _ = conn.execute("ALTER TABLE user ADD COLUMN limite_extra_hoje INTEGER DEFAULT 0", []);
    let _ = conn.execute("ALTER TABLE user ADD COLUMN data_limite_extra_reset VARCHAR(20) DEFAULT ''", []);
    let _ = conn.execute("ALTER TABLE user ADD COLUMN retencao_alvo REAL DEFAULT 0.90", []);
    let _ = conn.execute("ALTER TABLE user ADD COLUMN data_ultimo_tuning VARCHAR(20) DEFAULT ''", []);
    let _ = conn.execute("ALTER TABLE user ADD COLUMN priorizar_cesgranrio INTEGER DEFAULT 0", []);
    let _ = conn.execute("ALTER TABLE user ADD COLUMN limite_conceitos INTEGER DEFAULT 20", []);

    // Add columns for PDF separation
    let _ = conn.execute("ALTER TABLE flashcard ADD COLUMN pdf_path TEXT", []);
    let _ = conn.execute("ALTER TABLE flashcard ADD COLUMN pdf_page INTEGER", []);
    let _ = conn.execute("ALTER TABLE flashcard ADD COLUMN tipo VARCHAR(20) DEFAULT 'questao'", []);

    // Perform database migration of existing HTML PDF links to separate fields
    if let Ok(mut stmt) = conn.prepare("SELECT id, resposta FROM flashcard WHERE resposta LIKE '%pdf-link-wrapper%'") {
        if let Ok(mut rows) = stmt.query([]) {
            let mut updates = Vec::new();
            while let Ok(Some(row)) = rows.next() {
                if let (Ok(id), Ok(resposta)) = (row.get::<_, i64>(0), row.get::<_, String>(1)) {
                    let (clean_resp, pdf_path, pdf_page) = extract_pdf_from_html(&resposta);
                    if pdf_path.is_some() {
                        updates.push((id, clean_resp, pdf_path, pdf_page));
                    }
                }
            }
            for (id, clean_resp, pdf_path, pdf_page) in updates {
                let _ = conn.execute(
                    "UPDATE flashcard SET resposta = ?, pdf_path = ?, pdf_page = ? WHERE id = ?",
                    params![clean_resp, pdf_path, pdf_page, id],
                );
            }
        }
    }

    // FSRS v3.5 Migrations
    let _ = conn.execute("ALTER TABLE concurso ADD COLUMN usuario_id INTEGER", []);
    let _ = conn.execute("ALTER TABLE progresso_card ADD COLUMN stability REAL DEFAULT 0.0", []);
    let _ = conn.execute("ALTER TABLE progresso_card ADD COLUMN difficulty REAL DEFAULT 0.0", []);
    let _ = conn.execute("ALTER TABLE progresso_card ADD COLUMN retencao_alvo REAL DEFAULT 0.90", []);
    
    let _ = conn.execute("ALTER TABLE historico_revisao ADD COLUMN cfi REAL DEFAULT 0.0", []);
    let _ = conn.execute("ALTER TABLE historico_revisao ADD COLUMN tipo_erro VARCHAR(50)", []);
    
    // Unique index to prevent duplicate progress rows for the same card and user
    let _ = conn.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS idx_progresso_card_usuario_flashcard ON progresso_card (usuario_id, flashcard_id)",
        [],
    );

    let _ = conn.execute(
        "CREATE TABLE IF NOT EXISTS pesos_materia_diarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            usuario_id INTEGER NOT NULL,
            materia_id INTEGER NOT NULL,
            peso REAL DEFAULT 0.0,
            FOREIGN KEY(usuario_id) REFERENCES user(id) ON DELETE CASCADE,
            FOREIGN KEY(materia_id) REFERENCES materia(id) ON DELETE CASCADE,
            UNIQUE(usuario_id, materia_id)
        )",
        [],
    );

    let _ = conn.execute(
        "CREATE TABLE IF NOT EXISTS bloqueio_assunto (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            usuario_id INTEGER NOT NULL,
            assunto VARCHAR(200) NOT NULL,
            data_bloqueio DATETIME DEFAULT CURRENT_TIMESTAMP,
            feynman_confirmado INTEGER DEFAULT 0,
            FOREIGN KEY(usuario_id) REFERENCES user(id) ON DELETE CASCADE
        )",
        [],
    );

    // Seed default Concursos
    let count: i64 = conn.query_row("SELECT COUNT(*) FROM concurso", [], |row| row.get(0))?;
    if count == 0 {
        conn.execute("INSERT INTO concurso (nome, descricao) VALUES ('Área Bancária', 'Concursos da Área Bancária')", [])?;
        
        // Seed Materias for Área Bancária (concurso_id = 1)
        conn.execute("INSERT INTO materia (concurso_id, nome) VALUES (1, 'Conhecimentos Bancários')", [])?;
        conn.execute("INSERT INTO materia (concurso_id, nome) VALUES (1, 'Tecnologia da Informação')", [])?;
        conn.execute("INSERT INTO materia (concurso_id, nome) VALUES (1, 'Atendimento Bancário e Vendas')", [])?;
        conn.execute("INSERT INTO materia (concurso_id, nome) VALUES (1, 'Língua Portuguesa')", [])?;
        conn.execute("INSERT INTO materia (concurso_id, nome) VALUES (1, 'Matemática, Probabilidade e Estatística')", [])?;
        conn.execute("INSERT INTO materia (concurso_id, nome) VALUES (1, 'Atualidades do Mercado Financeiro')", [])?;
        conn.execute("INSERT INTO materia (concurso_id, nome) VALUES (1, 'Comportamentos Éticos e Compliance')", [])?;
        conn.execute("INSERT INTO materia (concurso_id, nome) VALUES (1, 'Legislação Específica da Caixa')", [])?;
        conn.execute("INSERT INTO materia (concurso_id, nome) VALUES (1, 'Língua Inglesa')", [])?;

        // Seed Flashcards for Área Bancária
        conn.execute(
            "INSERT INTO flashcard (materia_id, assunto, pergunta, resposta) VALUES 
            (7, 'Lei Anticorrupção (LAC)', 'Qual a natureza da responsabilidade das pessoas jurídicas sob a Lei Anticorrupção (LAC - Lei 12.846)?', 'Responsabilidade Objetiva (independe de dolo ou culpa).')",
            []
        )?;
        conn.execute(
            "INSERT INTO flashcard (materia_id, assunto, pergunta, resposta) VALUES 
            (7, 'Lei Anticorrupção (LAC)', 'Qual órgão do Poder Executivo Federal é competente para celebrar acordos de leniência no âmbito da LAC?', 'Controladoria-Geral da União (CGU).')",
            []
        )?;
        conn.execute(
            "INSERT INTO flashcard (materia_id, assunto, pergunta, resposta) VALUES 
            (7, 'Ética, Moral e Conduta', 'Qual a diferença fundamental entre Moral e Ética?', 'A Moral é prática, cultural e temporalmente variável; a Ética é teórica, reflexiva e permanente/universal.')",
            []
        )?;
        conn.execute(
            "INSERT INTO flashcard (materia_id, assunto, pergunta, resposta) VALUES 
            (2, 'Redes de Computadores, Intranet e Internet', 'Qual a diferença de caminhos de luz entre Fibras Ópticas Monomodo e Multimodo?', 'Monomodo: um único caminho de luz, maior alcance e taxa, mais cara (WANs). Multimodo: múltiplos caminhos de luz, menor alcance, mais barata (LANs).')",
            []
        )?;
        conn.execute(
            "INSERT INTO flashcard (materia_id, assunto, pergunta, resposta) VALUES 
            (2, 'Segurança da Informação', 'O que diferencia um Vírus de um Worm no modo de infecção e propagação?', 'Vírus: precisa de arquivo hospedeiro e execução explícita. Worm: é autônomo, autorreplicante e propaga-se diretamente pela rede.')",
            []
        )?;
        conn.execute(
            "INSERT INTO flashcard (materia_id, assunto, pergunta, resposta) VALUES 
            (3, 'Ouvidoria e Normas CMN', 'O que é a finalidade de última instância da Ouvidoria das instituições do SFN (Resolução CMN 4.860)?', 'Atender reclamações que não foram solucionadas nos canais de atendimento primário (SAC, agências).')",
            []
        )?;
        conn.execute(
            "INSERT INTO flashcard (materia_id, assunto, pergunta, resposta) VALUES 
            (3, 'Código de Defesa do Consumidor', 'O que reza a Súmula 297 do Superior Tribunal de Justiça (STJ)?', '\"O Código de Defesa do Consumidor é aplicável às instituições financeiras.\"')",
            []
        )?;
    }

    // Check if concurso table has usuario_id column, if not migrate it
    let has_user_id = {
        let mut stmt = conn.prepare("PRAGMA table_info(concurso)")?;
        let mut rows = stmt.query([])?;
        let mut found = false;
        while let Some(row) = rows.next()? {
            let col_name: String = row.get(1)?;
            if col_name == "usuario_id" {
                found = true;
                break;
            }
        }
        found
    };

    if !has_user_id {
        println!("[Migration] Migrating 'concurso' table to support multi-user isolation...");
        // 1. Rename table
        let _ = conn.execute("ALTER TABLE concurso RENAME TO concurso_old", []);
        
        // 2. Create new table without UNIQUE constraint on nome but with usuario_id
        conn.execute(
            "CREATE TABLE concurso (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                usuario_id INTEGER,
                nome VARCHAR(100) NOT NULL,
                descricao TEXT,
                FOREIGN KEY(usuario_id) REFERENCES user(id) ON DELETE CASCADE
            )",
            [],
        )?;
        
        // 3. Copy data, default usuario_id to first user ID or 1 (assuming user 1 is Pedro)
        let _ = conn.execute(
            "INSERT INTO concurso (id, nome, descricao, usuario_id)
             SELECT id, nome, descricao, COALESCE((SELECT id FROM user LIMIT 1), 1) FROM concurso_old",
            [],
        );
        
        // 4. Drop old table
        let _ = conn.execute("DROP TABLE concurso_old", []);
        println!("[Migration] 'concurso' table migrated successfully.");
    }

    Ok(())
}

fn to_hex(bytes: &[u8]) -> String {
    bytes.iter().map(|b| format!("{:02x}", b)).collect()
}

pub fn check_password(stored_hash: &str, password: &str) -> bool {
    let parts: Vec<&str> = stored_hash.split('$').collect();
    if parts.len() != 3 {
        return false;
    }
    
    let params_str = parts[0];
    let salt = parts[1];
    let expected_hash = parts[2];
    
    let mut n = 32768;
    let mut r = 8;
    let mut p = 1;
    
    if params_str.starts_with("scrypt:") {
        let param_parts: Vec<&str> = params_str[7..].split(':').collect();
        if param_parts.len() == 3 {
            n = param_parts[0].parse().unwrap_or(32768);
            r = param_parts[1].parse().unwrap_or(8);
            p = param_parts[2].parse().unwrap_or(1);
        }
    }
    
    let log_n = (n as f64).log2().round() as u8;
    
    let params = match scrypt::Params::new(log_n, r, p, 64) {
        Ok(p) => p,
        Err(_) => return false,
    };
    
    let mut result = [0u8; 64];
    if scrypt::scrypt(password.as_bytes(), salt.as_bytes(), &params, &mut result).is_err() {
        return false;
    }
    
    to_hex(&result) == expected_hash
}

pub fn hash_password(password: &str) -> String {
    let log_n = 15;
    let r = 8;
    let p = 1;
    
    let salt: String = rand::thread_rng()
        .sample_iter(&rand::distributions::Alphanumeric)
        .take(16)
        .map(char::from)
        .collect();
        
    let params = scrypt::Params::new(log_n, r, p, 64).unwrap();
    let mut result = [0u8; 64];
    scrypt::scrypt(password.as_bytes(), salt.as_bytes(), &params, &mut result).unwrap();
    
    let hash_hex = to_hex(&result);
    format!("scrypt:32768:8:1${}${}", salt, hash_hex)
}

fn parse_datetime(s: &str) -> Option<NaiveDateTime> {
    NaiveDateTime::parse_from_str(s, "%Y-%m-%d %H:%M:%S%.f")
        .or_else(|_| NaiveDateTime::parse_from_str(s, "%Y-%m-%d %H:%M:%S"))
        .or_else(|_| NaiveDateTime::parse_from_str(s, "%Y-%m-%dT%H:%M:%S"))
        .ok()
}

fn now_str() -> String {
    Utc::now().naive_utc().format("%Y-%m-%d %H:%M:%S.%f").to_string()
}

fn today_start_str() -> String {
    let now = Utc::now().naive_utc();
    let today = NaiveDateTime::new(now.date(), chrono::NaiveTime::from_hms_opt(0, 0, 0).unwrap());
    today.format("%Y-%m-%d %H:%M:%S.%f").to_string()
}

pub fn db_login(username: &str, password: &str) -> Result<Value, String> {
    let conn = get_conn().map_err(|e| e.to_string())?;
    
    let mut stmt = conn.prepare("SELECT id, username, email, password_hash, active_concurso_id, limite_diario, tema FROM user WHERE username = ?")
        .map_err(|e| e.to_string())?;
    
    let user_row = stmt.query_row([username], |row| {
        Ok((
            row.get::<_, i64>(0)?,
            row.get::<_, String>(1)?,
            row.get::<_, String>(2)?,
            row.get::<_, String>(3)?,
            row.get::<_, Option<i64>>(4)?,
            row.get::<_, i64>(5)?,
            row.get::<_, String>(6)?,
        ))
    });

    match user_row {
        Ok((id, uname, email, stored_hash, active_concurso_id, limite_diario, tema)) => {
            if check_password(&stored_hash, password) {
                Ok(json!({
                    "id": id,
                    "username": uname,
                    "email": email,
                    "active_concurso_id": active_concurso_id,
                    "limite_diario": limite_diario,
                    "tema": tema
                }))
            } else {
                Err("Credenciais inválidas.".to_string())
            }
        }
        Err(rusqlite::Error::QueryReturnedNoRows) => Err("Usuário não encontrado.".to_string()),
        Err(e) => Err(e.to_string()),
    }
}

pub fn db_register(username: &str, email: &str, password: &str) -> Result<Value, String> {
    let conn = get_conn().map_err(|e| e.to_string())?;
    
    // Check if exists
    let exists: i64 = conn.query_row("SELECT COUNT(*) FROM user WHERE username = ? OR email = ?", params![username, email], |row| row.get(0))
        .map_err(|e| e.to_string())?;
    if exists > 0 {
        return Err("Usuário ou e-mail já cadastrado.".to_string());
    }

    let hashed = hash_password(password);

    // 1. Insert user with active_concurso_id = NULL initially
    conn.execute(
        "INSERT INTO user (username, email, password_hash, active_concurso_id, limite_diario, tema) VALUES (?, ?, ?, NULL, 30, 'dark')",
        params![username, email, hashed],
    ).map_err(|e| e.to_string())?;

    let new_id = conn.last_insert_rowid();

    // 2. Create default concurso for this user
    conn.execute(
        "INSERT INTO concurso (usuario_id, nome, descricao) VALUES (?, 'Meus Estudos', 'Meu primeiro baralho de cartões')",
        params![new_id],
    ).map_err(|e| e.to_string())?;

    let default_concurso_id = conn.last_insert_rowid();

    // 3. Create default Materia geral for this concurso
    conn.execute(
        "INSERT INTO materia (concurso_id, nome) VALUES (?, 'Geral')",
        [default_concurso_id],
    ).map_err(|e| e.to_string())?;

    // 4. Update user's active_concurso_id to the default concurso
    conn.execute(
        "UPDATE user SET active_concurso_id = ? WHERE id = ?",
        params![default_concurso_id, new_id],
    ).map_err(|e| e.to_string())?;

    Ok(json!({
        "id": new_id,
        "username": username,
        "email": email,
        "active_concurso_id": default_concurso_id,
        "limite_diario": 30,
        "tema": "dark"
    }))
}

pub fn db_get_dashboard(user_id: i64) -> Result<Value, String> {
    let conn = get_conn().map_err(|e| e.to_string())?;

    // Get user active_concurso_id
    let active_concurso_id: Option<i64> = conn.query_row(
        "SELECT active_concurso_id FROM user WHERE id = ?",
        [user_id],
        |row| row.get(0),
    ).map_err(|e| e.to_string())?;

    let mut active_concurso = None;
    let mut total_cards = 0;
    let mut cards_pendentes = 0;
    let mut total_conceitos = 0;
    let mut conceitos_pendentes = 0;

    if let Some(concurso_id) = active_concurso_id {
        let name_desc: Option<(String, Option<String>)> = conn.query_row(
            "SELECT nome, descricao FROM concurso WHERE id = ?",
            [concurso_id],
            |row| Ok((row.get(0)?, row.get(1)?)),
        ).ok();

        if let Some((nome, descricao)) = name_desc {
            active_concurso = Some(json!({
                "id": concurso_id,
                "nome": nome,
                "descricao": descricao
            }));

            // Total cards (questions) under active Concurso
            total_cards = conn.query_row(
                "SELECT COUNT(*) FROM flashcard f 
                 JOIN materia m ON f.materia_id = m.id 
                 WHERE m.concurso_id = ? AND COALESCE(f.tipo, 'questao') != 'conceito'",
                [concurso_id],
                |row| row.get::<_, i64>(0),
            ).unwrap_or(0);

            // Total conceitos under active Concurso
            total_conceitos = conn.query_row(
                "SELECT COUNT(*) FROM flashcard f 
                 JOIN materia m ON f.materia_id = m.id 
                 WHERE m.concurso_id = ? AND COALESCE(f.tipo, 'questao') = 'conceito'",
                [concurso_id],
                |row| row.get::<_, i64>(0),
            ).unwrap_or(0);

            // Due cards (questions) count
            let now = now_str();
            let due_cards = conn.query_row(
                "SELECT COUNT(*) FROM progresso_card pc
                 JOIN flashcard f ON pc.flashcard_id = f.id
                 JOIN materia m ON f.materia_id = m.id
                 WHERE pc.usuario_id = ? AND pc.proxima_revisao <= ? AND m.concurso_id = ? AND COALESCE(f.tipo, 'questao') != 'conceito'",
                params![user_id, now, concurso_id],
                |row| row.get::<_, i64>(0),
            ).unwrap_or(0);

            // Due conceitos count
            let due_conceitos = conn.query_row(
                "SELECT COUNT(*) FROM progresso_card pc
                 JOIN flashcard f ON pc.flashcard_id = f.id
                 JOIN materia m ON f.materia_id = m.id
                 WHERE pc.usuario_id = ? AND pc.proxima_revisao <= ? AND m.concurso_id = ? AND COALESCE(f.tipo, 'questao') = 'conceito'",
                params![user_id, now, concurso_id],
                |row| row.get::<_, i64>(0),
            ).unwrap_or(0);

            // Unseen cards (questions) count (not in progresso_card)
            let unseen_cards = conn.query_row(
                "SELECT COUNT(*) FROM flashcard f
                 JOIN materia m ON f.materia_id = m.id
                 WHERE m.concurso_id = ? AND COALESCE(f.tipo, 'questao') != 'conceito' AND f.id NOT IN (
                    SELECT flashcard_id FROM progresso_card WHERE usuario_id = ?
                 )",
                params![concurso_id, user_id],
                |row| row.get::<_, i64>(0),
            ).unwrap_or(0);

            // Unseen conceitos count (not in progresso_card)
            let unseen_conceitos = conn.query_row(
                "SELECT COUNT(*) FROM flashcard f
                 JOIN materia m ON f.materia_id = m.id
                 WHERE m.concurso_id = ? AND COALESCE(f.tipo, 'questao') = 'conceito' AND f.id NOT IN (
                    SELECT flashcard_id FROM progresso_card WHERE usuario_id = ?
                 )",
                params![concurso_id, user_id],
                |row| row.get::<_, i64>(0),
            ).unwrap_or(0);

            cards_pendentes = due_cards + unseen_cards;
            conceitos_pendentes = due_conceitos + unseen_conceitos;
        }
    }

    // Get all concursos for this user only
    let mut stmt = conn.prepare("SELECT id, nome, descricao FROM concurso WHERE usuario_id = ?").map_err(|e| e.to_string())?;
    let concursos = stmt.query_map([user_id], |row| {
        Ok(json!({
            "id": row.get::<_, i64>(0)?,
            "nome": row.get::<_, String>(1)?,
            "descricao": row.get::<_, Option<String>>(2)?
        }))
    }).map_err(|e| e.to_string())?.collect::<Result<Vec<Value>>>().map_err(|e| e.to_string())?;

    // Get subject learning metrics
    let mut stmt_metrics = conn.prepare(
        "SELECT m.nome, mu.taxa_esquecimento_atual, mu.tempo_medio_resposta, mu.modificador_peso_ia
         FROM metricas_aprendizado_usuario mu
         JOIN materia m ON mu.materia_id = m.id
         WHERE mu.usuario_id = ?"
    ).map_err(|e| e.to_string())?;
    
    let metrics = stmt_metrics.query_map([user_id], |row| {
        Ok(json!({
            "materia_nome": row.get::<_, String>(0)?,
            "taxa_esquecimento_atual": row.get::<_, f64>(1)?,
            "tempo_medio_resposta": row.get::<_, f64>(2)?,
            "modificador_peso_ia": row.get::<_, f64>(3)?
        }))
    }).map_err(|e| e.to_string())?.collect::<Result<Vec<Value>>>().map_err(|e| e.to_string())?;

    Ok(json!({
        "active_concurso": active_concurso,
        "total_cards": total_cards,
        "cards_pendentes": cards_pendentes,
        "total_conceitos": total_conceitos,
        "conceitos_pendentes": conceitos_pendentes,
        "concursos": concursos,
        "metrics": metrics
    }))
}

pub fn db_switch_concurso(user_id: i64, concurso_id: i64) -> Result<(), String> {
    let conn = get_conn().map_err(|e| e.to_string())?;
    conn.execute(
        "UPDATE user SET active_concurso_id = ? WHERE id = ?",
        params![concurso_id, user_id],
    ).map_err(|e| e.to_string())?;
    Ok(())
}

pub fn db_get_next_card(user_id: i64, concurso_id: i64, card_type: Option<&str>) -> Result<Value, String> {
    let conn = get_conn().map_err(|e| e.to_string())?;

    // Check if there is any blocked subject (leeched) for the user
    let blocked_subject_info: Option<(String, String, i64)> = conn.query_row(
        "SELECT ba.assunto, COALESCE(f.pdf_path, ''), COALESCE(f.pdf_page, 1)
         FROM bloqueio_assunto ba
         LEFT JOIN flashcard f ON f.assunto = ba.assunto
         WHERE ba.usuario_id = ? AND ba.feynman_confirmado = 0
         LIMIT 1",
        [user_id],
        |row| Ok((row.get(0)?, row.get(1)?, row.get(2)?))
    ).ok();

    if let Some((blocked_subj, pdf_p, pdf_pg)) = blocked_subject_info {
        return Ok(json!({
            "subject_blocked": true,
            "blocked_subject": blocked_subj,
            "pdf_path": pdf_p,
            "pdf_page": pdf_pg
        }));
    }

    // Get user daily limit and extra limits
    let (limite_diario, mut limite_extra_hoje, data_limite_extra_reset, priorizar_cesgranrio, limite_conceitos): (i64, i64, String, i64, i64) = conn.query_row(
        "SELECT limite_diario, COALESCE(limite_extra_hoje, 0), COALESCE(data_limite_extra_reset, ''), COALESCE(priorizar_cesgranrio, 0), COALESCE(limite_conceitos, 20) FROM user WHERE id = ?",
        [user_id],
        |row| Ok((row.get(0)?, row.get(1)?, row.get(2)?, row.get(3)?, row.get(4)?)),
    ).unwrap_or((30, 0, String::new(), 0, 20));

    // Reset extra limit if a new day has started
    let today_date_str = Utc::now().naive_utc().format("%Y-%m-%d").to_string();
    if today_date_str != data_limite_extra_reset {
        let _ = conn.execute(
            "UPDATE user SET limite_extra_hoje = 0, data_limite_extra_reset = ? WHERE id = ?",
            params![today_date_str, user_id],
        );
        limite_extra_hoje = 0;
    }

    let active_card_type = card_type.unwrap_or("questao");
    let target_type = if active_card_type == "conceito" { "conceito" } else { "questao" };

    let total_limite = if active_card_type == "conceito" {
        limite_conceitos
    } else {
        limite_diario + limite_extra_hoje
    };

    // Count reviews today of this specific type
    let today_start = today_start_str();
    let revisoes_hoje: i64 = if active_card_type == "conceito" {
        conn.query_row(
            "SELECT COUNT(*) FROM historico_revisao hr
             JOIN flashcard f ON hr.flashcard_id = f.id
             JOIN materia m ON f.materia_id = m.id
             WHERE hr.usuario_id = ? AND hr.data_resposta >= ? AND m.concurso_id = ? AND COALESCE(f.tipo, 'questao') = 'conceito'",
            params![user_id, today_start, concurso_id],
            |row| row.get(0),
        ).unwrap_or(0)
    } else {
        conn.query_row(
            "SELECT COUNT(*) FROM historico_revisao hr
             JOIN flashcard f ON hr.flashcard_id = f.id
             JOIN materia m ON f.materia_id = m.id
             WHERE hr.usuario_id = ? AND hr.data_resposta >= ? AND m.concurso_id = ? AND COALESCE(f.tipo, 'questao') != 'conceito'",
            params![user_id, today_start, concurso_id],
            |row| row.get(0),
        ).unwrap_or(0)
    };

    if revisoes_hoje >= total_limite {
        return Ok(json!({
            "limit_reached": true,
            "limite_diario": total_limite,
            "revisoes_hoje": revisoes_hoje,
            "card_type": active_card_type
        }));
    }

    // Get baseline average response time
    let media_geral_res: Option<f64> = conn.query_row(
        "SELECT AVG(tempo_resposta_segundos) FROM historico_revisao WHERE usuario_id = ?",
        [user_id],
        |row| row.get(0)
    ).ok().flatten();
    let media_geral_tempo = media_geral_res.unwrap_or(5.0).max(1.0);

    // Calculate number of new cards introduced today (first review is today) of this specific type
    let novos_hoje: i64 = conn.query_row(
        "SELECT COUNT(DISTINCT hr.flashcard_id)
         FROM historico_revisao hr
         JOIN flashcard f ON hr.flashcard_id = f.id
         JOIN materia m ON f.materia_id = m.id
         WHERE hr.usuario_id = ? AND hr.data_resposta >= ? AND m.concurso_id = ? AND COALESCE(f.tipo, 'questao') = ?
           AND hr.flashcard_id NOT IN (
               SELECT flashcard_id FROM historico_revisao WHERE usuario_id = ? AND data_resposta < ?
           )",
        params![user_id, today_start, concurso_id, target_type, user_id, today_start],
        |row| row.get(0)
    ).unwrap_or(0);

    // Get subject difficulty weights and response times by materia
    let mut stmt = conn.prepare("SELECT materia_id, modificador_peso_ia, tempo_medio_resposta FROM metricas_aprendizado_usuario WHERE usuario_id = ?")
        .map_err(|e| e.to_string())?;
    let mut weights = HashMap::new();
    let mut response_times = HashMap::new();
    let mut rows = stmt.query([user_id]).map_err(|e| e.to_string())?;
    while let Some(row) = rows.next().map_err(|e| e.to_string())? {
        let mat_id: i64 = row.get(0).map_err(|e| e.to_string())?;
        let weight: f64 = row.get(1).map_err(|e| e.to_string())?;
        let r_time: f64 = row.get(2).map_err(|e| e.to_string())?;
        weights.insert(mat_id, weight);
        response_times.insert(mat_id, r_time);
    }

    // Get difficulty modifier by assunto
    let mut stmt_assunto_diff = conn.prepare("SELECT assunto, modificador_ia FROM metricas_assunto WHERE usuario_id = ?")
        .map_err(|e| e.to_string())?;
    let mut assunto_diffs = HashMap::new();
    let mut rows_ad = stmt_assunto_diff.query([user_id]).map_err(|e| e.to_string())?;
    while let Some(row) = rows_ad.next().map_err(|e| e.to_string())? {
        let assunto: String = row.get(0).map_err(|e| e.to_string())?;
        let diff: f64 = row.get(1).map_err(|e| e.to_string())?;
        assunto_diffs.insert(assunto, diff);
    }

    // Ensure pesos_materia_diarios is initialized
    let materias_list = conn.prepare("SELECT id FROM materia WHERE concurso_id = ?").map_err(|e| e.to_string())?
        .query_map([concurso_id], |row| row.get::<_, i64>(0)).map_err(|e| e.to_string())?
        .collect::<Result<Vec<i64>, rusqlite::Error>>().map_err(|e| e.to_string())?;
        
    let weights_count: i64 = conn.query_row(
        "SELECT COUNT(*) FROM pesos_materia_diarios WHERE usuario_id = ? AND materia_id IN (
            SELECT id FROM materia WHERE concurso_id = ?
         )",
        params![user_id, concurso_id],
        |row| row.get(0)
    ).unwrap_or(0);

    if weights_count == 0 && !materias_list.is_empty() {
        let default_weight = 1.0 / (materias_list.len() as f64);
        for mat_id in &materias_list {
            let _ = conn.execute(
                "INSERT OR IGNORE INTO pesos_materia_diarios (usuario_id, materia_id, peso) VALUES (?, ?, ?)",
                params![user_id, mat_id, default_weight],
            );
        }
    }

    // Fetch daily weights
    let mut pesos = HashMap::new();
    let mut stmt_weights = conn.prepare("SELECT materia_id, COALESCE(peso, 0.0) FROM pesos_materia_diarios WHERE usuario_id = ?")
        .map_err(|e| e.to_string())?;
    let mut rows_w = stmt_weights.query([user_id]).map_err(|e| e.to_string())?;
    while let Some(row) = rows_w.next().map_err(|e| e.to_string())? {
        let mat_id: i64 = row.get(0).map_err(|e| e.to_string())?;
        let p: f64 = row.get(1).map_err(|e| e.to_string())?;
        pesos.insert(mat_id, p);
    }

    let all_equal = if pesos.is_empty() {
        true
    } else {
        let first_val = *pesos.values().next().unwrap();
        pesos.values().all(|&v| (v - first_val).abs() < 1e-5)
    };

    let mut final_pesos = pesos.clone();
    if all_equal && !materias_list.is_empty() {
        let t_now = now_str();
        // Count due cards today per subject
        let mut due_counts = HashMap::new();
        let mut stmt_due_count = conn.prepare(
            "SELECT f.materia_id, COUNT(*)
             FROM progresso_card pc
             JOIN flashcard f ON pc.flashcard_id = f.id
             JOIN materia m ON f.materia_id = m.id
             WHERE pc.usuario_id = ? AND pc.proxima_revisao <= ? AND m.concurso_id = ? AND COALESCE(f.tipo, 'questao') = ?
             GROUP BY f.materia_id"
        ).map_err(|e| e.to_string())?;
        let mut rows_dc = stmt_due_count.query(params![user_id, t_now, concurso_id, target_type]).map_err(|e| e.to_string())?;
        while let Some(row) = rows_dc.next().map_err(|e| e.to_string())? {
            let mat_id: i64 = row.get(0).map_err(|e| e.to_string())?;
            let count: i64 = row.get(1).map_err(|e| e.to_string())?;
            due_counts.insert(mat_id, count);
        }

        // Count unseen cards per subject
        let mut unseen_counts = HashMap::new();
        let mut stmt_unseen_count = conn.prepare(
            "SELECT f.materia_id, COUNT(*)
             FROM flashcard f
             JOIN materia m ON f.materia_id = m.id
             WHERE m.concurso_id = ? AND COALESCE(f.tipo, 'questao') = ? AND f.id NOT IN (
                 SELECT flashcard_id FROM progresso_card WHERE usuario_id = ?
             )
             GROUP BY f.materia_id"
        ).map_err(|e| e.to_string())?;
        let mut rows_uc = stmt_unseen_count.query(params![concurso_id, target_type, user_id]).map_err(|e| e.to_string())?;
        while let Some(row) = rows_uc.next().map_err(|e| e.to_string())? {
            let mat_id: i64 = row.get(0).map_err(|e| e.to_string())?;
            let count: i64 = row.get(1).map_err(|e| e.to_string())?;
            unseen_counts.insert(mat_id, count);
        }

        let mut total_pending = 0;
        let mut pendings = HashMap::new();
        for &mat_id in &materias_list {
            let dc = *due_counts.get(&mat_id).unwrap_or(&0);
            let uc = *unseen_counts.get(&mat_id).unwrap_or(&0);
            let pending = dc + uc;
            pendings.insert(mat_id, pending);
            total_pending += pending;
        }

        if total_pending > 0 {
            for &mat_id in &materias_list {
                let pending = *pendings.get(&mat_id).unwrap_or(&0);
                let w = (pending as f64) / (total_pending as f64);
                final_pesos.insert(mat_id, w);
            }
        }
    }

    // Calculate count of reviews today grouped by materia_id of this type
    let mut stmt_materia_counts = conn.prepare(
        "SELECT f.materia_id, COUNT(*)
         FROM historico_revisao hr
         JOIN flashcard f ON hr.flashcard_id = f.id
         JOIN materia m ON f.materia_id = m.id
         WHERE hr.usuario_id = ? AND hr.data_resposta >= ? AND m.concurso_id = ? AND COALESCE(f.tipo, 'questao') = ?
         GROUP BY f.materia_id"
    ).map_err(|e| e.to_string())?;

    let mut materia_counts = HashMap::new();
    let mut rows_mat = stmt_materia_counts.query(params![user_id, today_start, concurso_id, target_type]).map_err(|e| e.to_string())?;
    while let Some(row) = rows_mat.next().map_err(|e| e.to_string())? {
        let mat_id: i64 = row.get(0).map_err(|e| e.to_string())?;
        let count: i64 = row.get(1).map_err(|e| e.to_string())?;
        materia_counts.insert(mat_id, count);
    }

    // Select candidate cards
    // 1. Due cards (FSRS: include stability, difficulty, retencao_alvo) filtered by type
    let now = now_str();
    let mut stmt_due = conn.prepare(
        "SELECT f.id, f.materia_id, m.nome, f.pergunta, f.resposta, f.assunto, pc.repeticoes, pc.intervalo, COALESCE(pc.stability, 0.0), COALESCE(pc.difficulty, 0.0), pc.proxima_revisao, f.pdf_path, f.pdf_page, COALESCE(pc.retencao_alvo, 0.90)
         FROM progresso_card pc
         JOIN flashcard f ON pc.flashcard_id = f.id
         JOIN materia m ON f.materia_id = m.id
         WHERE pc.usuario_id = ? AND pc.proxima_revisao <= ? AND m.concurso_id = ? AND COALESCE(f.tipo, 'questao') = ?"
    ).map_err(|e| e.to_string())?;

    let due_candidates = stmt_due.query_map(params![user_id, now, concurso_id, target_type], |row| {
        let materia_id = row.get::<_, i64>(1)?;
        let weight = *weights.get(&materia_id).unwrap_or(&1.0);
        let proxima_revisao_str: String = row.get(10)?;
        Ok(json!({
            "type": "due",
            "card_id": row.get::<_, i64>(0)?,
            "materia_id": materia_id,
            "materia_nome": row.get::<_, String>(2)?,
            "pergunta": row.get::<_, String>(3)?,
            "resposta": row.get::<_, String>(4)?,
            "assunto": row.get::<_, Option<String>>(5)?.unwrap_or_default(),
            "repeticoes": row.get::<_, i64>(6)?,
            "intervalo": row.get::<_, i64>(7)?,
            "stability": row.get::<_, f64>(8)?,
            "difficulty": row.get::<_, f64>(9)?,
            "proxima_revisao": proxima_revisao_str,
            "weight": weight,
            "pdf_path": row.get::<_, Option<String>>(11)?.unwrap_or_default(),
            "pdf_page": row.get::<_, Option<i64>>(12)?.unwrap_or(1),
            "retencao_alvo": row.get::<_, f64>(13)?
        }))
    }).map_err(|e| e.to_string())?.collect::<Result<Vec<Value>>>().map_err(|e| e.to_string())?;

    // 2. Unseen cards — diversified by assunto (max 2 per assunto per materia, randomized) of this type
    let limit_novos = if active_card_type == "conceito" { 20 } else { 20 + limite_extra_hoje };
    let unseen_candidates = if novos_hoje >= limit_novos || (revisoes_hoje >= total_limite && due_candidates.is_empty()) {
        Vec::new()
    } else {
        let mut stmt_unseen = conn.prepare(
            "SELECT id, materia_id, materia_nome, pergunta, resposta, assunto, pdf_path, pdf_page FROM (
                SELECT f.id, f.materia_id, m.nome AS materia_nome, f.pergunta, f.resposta, 
                       COALESCE(f.assunto, '') AS assunto, f.pdf_path, f.pdf_page,
                       ROW_NUMBER() OVER (PARTITION BY f.materia_id, COALESCE(f.assunto, '') ORDER BY RANDOM()) AS rn
                FROM flashcard f
                JOIN materia m ON f.materia_id = m.id
                WHERE m.concurso_id = ? AND COALESCE(f.tipo, 'questao') = ? AND f.id NOT IN (
                    SELECT flashcard_id FROM progresso_card WHERE usuario_id = ?
                )
             ) WHERE rn <= 2"
        ).map_err(|e| e.to_string())?;

        let res = stmt_unseen.query_map(params![concurso_id, target_type, user_id], |row| {
            let materia_id = row.get::<_, i64>(1)?;
            let weight = *weights.get(&materia_id).unwrap_or(&1.0);
            Ok(json!({
                "type": "new",
                "card_id": row.get::<_, i64>(0)?,
                "materia_id": materia_id,
                "materia_nome": row.get::<_, String>(2)?,
                "pergunta": row.get::<_, String>(3)?,
                "resposta": row.get::<_, String>(4)?,
                "assunto": row.get::<_, String>(5)?,
                "repeticoes": 0,
                "intervalo": 0,
                "stability": 0.0,
                "difficulty": 0.0,
                "weight": weight,
                "pdf_path": row.get::<_, Option<String>>(6)?.unwrap_or_default(),
                "pdf_page": row.get::<_, Option<i64>>(7)?.unwrap_or(1),
                "retencao_alvo": 0.90
            }))
        }).map_err(|e| e.to_string())?.collect::<Result<Vec<Value>>>().map_err(|e| e.to_string())?;
        res
    };

    // Combine candidates
    let mut all_candidates = [due_candidates, unseen_candidates].concat();
    if all_candidates.is_empty() {
        let total_cards_in_db: i64 = conn.query_row(
            "SELECT COUNT(*) FROM flashcard f JOIN materia m ON f.materia_id = m.id WHERE m.concurso_id = ? AND COALESCE(f.tipo, 'questao') = ?",
            params![concurso_id, target_type],
            |row| row.get(0)
        ).unwrap_or(0);
        let can_increase = total_cards_in_db > revisoes_hoje;

        return Ok(json!({
            "no_cards": true,
            "can_increase": can_increase,
            "revisoes_hoje": revisoes_hoje,
            "limite_diario": total_limite,
            "card_type": active_card_type
        }));
    }

    // Compute dynamic weights / FSRS priority scoring
    for c in &mut all_candidates {
        let materia_id = c["materia_id"].as_i64().unwrap_or(0);
        let assunto = c["assunto"].as_str().unwrap_or("");

        // 1. Spaced Repetition Base Priority
        let mut base_priority = 0.15f64; // Default for new cards
        let mut elapsed_days = 1.0;
        if c["type"] == "due" {
            let pr_str = c["proxima_revisao"].as_str().unwrap_or("");
            if let Some(proxima_revisao) = parse_datetime(pr_str) {
                let intervalo = c["intervalo"].as_i64().unwrap_or(0);
                let ultima_revisao = proxima_revisao - Duration::days(intervalo);
                let now_time = Utc::now().naive_utc();
                let elapsed_duration = now_time.signed_duration_since(ultima_revisao);
                
                let t = elapsed_duration.num_minutes() as f64 / 1440.0;
                let t = t.max(0.0);
                elapsed_days = t;
                let s = (intervalo as f64).max(1.0);
                
                let r = fsrs_retrievability(t, s);
                let overdue_factor = if t > s { (t - s) / s } else { 0.0 };
                base_priority = (1.0 - r) * (1.0 + overdue_factor);
            }
        }

        // 2. Difficulty Multiplier (Discipline modifier * Subject modifier * Response Time Ratio)
        let dm = c["weight"].as_f64().unwrap_or(1.0);
        let da = *assunto_diffs.get(assunto).unwrap_or(&1.0);
        let tr = *response_times.get(&materia_id).unwrap_or(&media_geral_tempo);
        let time_ratio = tr / media_geral_tempo;
        let diff_multiplier = dm * da * (1.0 + time_ratio);

        let mut dynamic_weight = base_priority * diff_multiplier;
        if priorizar_cesgranrio == 1 {
            let p_text = c["pergunta"].as_str().unwrap_or("");
            if p_text.to_uppercase().contains("CESGRANRIO") {
                dynamic_weight *= 5.0;
            }
        }
        c["dynamic_weight"] = json!(dynamic_weight);
        c["elapsed_days"] = json!(elapsed_days);
    }

    // Apply strict weights-based cota filter: MaxCards_materia = total_limite * peso
    let mut filtered_candidates: Vec<Value> = Vec::new();
    
    for c in &all_candidates {
        let mat_id = c["materia_id"].as_i64().unwrap_or(0);
        let peso = *final_pesos.get(&mat_id).unwrap_or(&0.0);
        let max_cards = ((total_limite as f64) * peso).round() as i64;
        let max_cards = if max_cards == 0 && peso > 0.0 { 1 } else { max_cards };
        let done_today = *materia_counts.get(&mat_id).unwrap_or(&0);

        if done_today < max_cards {
            filtered_candidates.push(c.clone());
        }
    }

    if filtered_candidates.is_empty() {
        // Relax cota constraint if daily limit isn't reached yet
        filtered_candidates = all_candidates.clone();
    }

    // Group candidates by materia_id
    let mut groups: HashMap<i64, Vec<Value>> = HashMap::new();
    for c in filtered_candidates {
        let mat_id = c["materia_id"].as_i64().unwrap_or(0);
        groups.entry(mat_id).or_insert_with(Vec::new).push(c);
    }

    // Sort each group by dynamic_weight descending
    for group in groups.values_mut() {
        group.sort_by(|a, b| {
            let dw_a = a["dynamic_weight"].as_f64().unwrap_or(0.0);
            let dw_b = b["dynamic_weight"].as_f64().unwrap_or(0.0);
            dw_b.partial_cmp(&dw_a).unwrap_or(std::cmp::Ordering::Equal)
        });
    }

    // Fetch last reviews from database to continue interleaving smoothly (track both materia and assunto)
    let last_reviews: Vec<(i64, String)> = conn.prepare(
        "SELECT f.materia_id, COALESCE(f.assunto, '') FROM historico_revisao hr
         JOIN flashcard f ON hr.flashcard_id = f.id
         WHERE hr.usuario_id = ?
         ORDER BY hr.id DESC LIMIT 5"
    ).map_err(|e| e.to_string())?
    .query_map([user_id], |row| Ok((row.get::<_, i64>(0)?, row.get::<_, String>(1)?)))
    .map_err(|e| e.to_string())?
    .collect::<std::result::Result<Vec<(i64, String)>, rusqlite::Error>>().unwrap_or_default();

    let mut last_materia: i64 = 0;
    let mut consec_materia_count: i64 = 0;
    let mut last_assunto = String::new();
    let mut consec_assunto_count: i64 = 0;
    for (m_id, a_name) in &last_reviews {
        if last_materia == 0 {
            last_materia = *m_id;
            consec_materia_count = 1;
            last_assunto = a_name.clone();
            consec_assunto_count = 1;
        } else {
            if *m_id == last_materia {
                consec_materia_count += 1;
            } else {
                break;
            }
            if *a_name == last_assunto {
                consec_assunto_count += 1;
            }
        }
    }

    // Interleave candidate extraction (Round-Robin Mixado with assunto diversity)
    let mut mixed_queue = Vec::new();
    let mut temp_groups = groups.clone();

    while !temp_groups.is_empty() {
        let mut best_mat_id = None;
        let mut best_weight = -1.0;

        for (&mat_id, group) in &temp_groups {
            if group.is_empty() {
                continue;
            }
            // Skip materia if same materia shown 3+ times consecutively (unless it's the only one)
            if mat_id == last_materia && consec_materia_count >= 3 && temp_groups.len() > 1 {
                continue;
            }

            // Check the top card's assunto — skip if same assunto shown 2+ times consecutively
            let card_assunto = group[0]["assunto"].as_str().unwrap_or("");
            if mat_id == last_materia && card_assunto == last_assunto && consec_assunto_count >= 2 {
                // Try to find a card in this group with a different assunto
                let alt_idx = group.iter().position(|c| {
                    c["assunto"].as_str().unwrap_or("") != last_assunto
                });
                if alt_idx.is_none() && temp_groups.len() > 1 {
                    continue; // all cards in this materia are same assunto; skip to other materia
                }
            }

            let card_weight = group[0]["dynamic_weight"].as_f64().unwrap_or(0.0);
            if card_weight > best_weight {
                best_weight = card_weight;
                best_mat_id = Some(mat_id);
            }
        }

        if let Some(mat_id) = best_mat_id {
            let group = temp_groups.get_mut(&mat_id).unwrap();
            
            // Within the selected materia, prefer a card with a different assunto if possible
            let pick_idx = if mat_id == last_materia && consec_assunto_count >= 2 {
                group.iter().position(|c| {
                    c["assunto"].as_str().unwrap_or("") != last_assunto
                }).unwrap_or(0)
            } else {
                0
            };
            
            let card = group.remove(pick_idx);
            let card_assunto = card["assunto"].as_str().unwrap_or("").to_string();
            
            if temp_groups[&mat_id].is_empty() {
                temp_groups.remove(&mat_id);
            }

            mixed_queue.push(card);

            // Update tracking
            if mat_id == last_materia {
                consec_materia_count += 1;
            } else {
                last_materia = mat_id;
                consec_materia_count = 1;
            }
            if card_assunto == last_assunto {
                consec_assunto_count += 1;
            } else {
                last_assunto = card_assunto;
                consec_assunto_count = 1;
            }
        } else {
            // Force break and take any if skip applies to all
            for (&mat_id, group) in &mut temp_groups {
                if !group.is_empty() {
                    let card = group.remove(0);
                    let card_assunto = card["assunto"].as_str().unwrap_or("").to_string();
                    mixed_queue.push(card);
                    last_materia = mat_id;
                    consec_materia_count = 1;
                    last_assunto = card_assunto;
                    consec_assunto_count = 1;
                    break;
                }
            }
            temp_groups.retain(|_, v| !v.is_empty());
        }
    }

    if mixed_queue.is_empty() {
        let total_cards_in_db: i64 = conn.query_row(
            "SELECT COUNT(*) FROM flashcard f JOIN materia m ON f.materia_id = m.id WHERE m.concurso_id = ? AND COALESCE(f.tipo, 'questao') = ?",
            params![concurso_id, target_type],
            |row| row.get(0)
        ).unwrap_or(0);
        let can_increase = total_cards_in_db > revisoes_hoje;

        return Ok(json!({
            "no_cards": true,
            "can_increase": can_increase,
            "revisoes_hoje": revisoes_hoje,
            "limite_diario": total_limite,
            "card_type": active_card_type
        }));
    }

    let mut selected = mixed_queue[0].clone();
    let selected_materia_id = selected["materia_id"].as_i64().unwrap();
    let selected_assunto = selected["assunto"].as_str().unwrap_or("");

    // Calculate FSRS projected intervals for the selected card
    let reps = selected["repeticoes"].as_i64().unwrap_or(0);
    let stability = selected["stability"].as_f64().unwrap_or(0.0);
    let difficulty = selected["difficulty"].as_f64().unwrap_or(0.0);
    let retencao_alvo = selected["retencao_alvo"].as_f64().unwrap_or(0.90);
    let elapsed_days = selected["elapsed_days"].as_f64().unwrap_or(1.0);

    let mod_materia = *weights.get(&selected_materia_id).unwrap_or(&1.0);
    let mod_assunto = *assunto_diffs.get(selected_assunto).unwrap_or(&1.0);

    let p_again = calcular_proxima_revisao_fsrs(0, reps, stability, difficulty, retencao_alvo, 5.0, 5.0, elapsed_days, mod_materia, mod_assunto).3;
    let p_hard = calcular_proxima_revisao_fsrs(3, reps, stability, difficulty, retencao_alvo, 5.0, 5.0, elapsed_days, mod_materia, mod_assunto).3;
    let p_good = calcular_proxima_revisao_fsrs(7, reps, stability, difficulty, retencao_alvo, 5.0, 5.0, elapsed_days, mod_materia, mod_assunto).3;
    let p_easy = calcular_proxima_revisao_fsrs(10, reps, stability, difficulty, retencao_alvo, 5.0, 5.0, elapsed_days, mod_materia, mod_assunto).3;

    let scale_int = |mut val: i64| -> i64 {
        if val > 1 && total_limite < 50 {
            let scale = 0.7f64.max(1.0f64.min(total_limite as f64 / 50.0));
            val = 1.max((val as f64 * scale) as i64);
        }
        val
    };

    let projected_intervals = json!({
        "0": scale_int(p_again),
        "3": scale_int(p_hard),
        "7": scale_int(p_good),
        "10": scale_int(p_easy)
    });

    selected["projected_intervals"] = projected_intervals;
    selected["e_factor"] = json!(stability.max(2.5));

    let restantes = total_limite - revisoes_hoje;

    Ok(json!({
        "limit_reached": false,
        "card": selected,
        "revisoes_hoje": revisoes_hoje,
        "restantes": restantes,
        "limite": total_limite,
        "mod_materia": mod_materia,
        "mod_assunto": mod_assunto,
        "priorizar_cesgranrio": priorizar_cesgranrio == 1,
        "card_type": active_card_type
    }))
}
pub fn db_submit_review(
    user_id: i64,
    card_id: i64,
    score: i64,
    tempo_resposta: f64,
    tipo_erro: Option<String>,
) -> Result<Value, String> {
    let conn = get_conn().map_err(|e| e.to_string())?;

    // Get card information
    let (materia_id, assunto): (i64, String) = conn.query_row(
        "SELECT materia_id, COALESCE(assunto, '') FROM flashcard WHERE id = ?",
        [card_id],
        |row| Ok((row.get(0)?, row.get(1)?)),
    ).map_err(|e| e.to_string())?;

    // Compute CFI (Cognitive Friction Index)
    let cfi = (10.0 - score as f64) * tempo_resposta.max(1.0).ln();

    // Insert history
    let now = now_str();
    conn.execute(
        "INSERT INTO historico_revisao (usuario_id, flashcard_id, nota_selecionada, data_resposta, tempo_resposta_segundos, cfi, tipo_erro) 
         VALUES (?, ?, ?, ?, ?, ?, ?)",
        params![user_id, card_id, score, now, tempo_resposta, cfi, tipo_erro],
    ).map_err(|e| e.to_string())?;

    // Fetch existing progress (using ORDER BY and LIMIT 1 for robustness against any duplicate rows)
    let progress_res: Option<(i64, i64, f64, f64, f64, f64)> = conn.query_row(
        "SELECT repeticoes, intervalo, COALESCE(e_factor, 2.5), COALESCE(stability, 0.0), COALESCE(difficulty, 0.0), COALESCE(retencao_alvo, 0.90) 
         FROM progresso_card WHERE usuario_id = ? AND flashcard_id = ? 
         ORDER BY id DESC LIMIT 1",
        params![user_id, card_id],
        |row| Ok((row.get(0)?, row.get(1)?, row.get(2)?, row.get(3)?, row.get(4)?, row.get(5)?)),
    ).ok();

    let (reps, int_val, _ef, stability_opt, difficulty_opt, retencao_alvo) = progress_res.unwrap_or((0, 0, 2.5, 0.0, 0.0, 0.90));
    let stability = if stability_opt == 0.0 && reps > 0 { int_val as f64 } else { stability_opt };
    let difficulty = if difficulty_opt == 0.0 && reps > 0 { 5.0 } else { difficulty_opt };

    // Get modifiers
    let mod_materia: f64 = conn.query_row(
        "SELECT modificador_peso_ia FROM metricas_aprendizado_usuario WHERE usuario_id = ? AND materia_id = ?",
        params![user_id, materia_id],
        |row| row.get(0)
    ).unwrap_or(1.0);

    let mod_assunto: f64 = conn.query_row(
        "SELECT modificador_ia FROM metricas_assunto WHERE usuario_id = ? AND assunto = ?",
        params![user_id, assunto],
        |row| row.get(0)
    ).unwrap_or(1.0);

    // Get median response time threshold for the card's subject
    let limiar_mediano_assunto: f64 = conn.query_row(
        "SELECT COALESCE(AVG(tempo_resposta_segundos), 5.0) FROM historico_revisao hr 
         JOIN flashcard f ON hr.flashcard_id = f.id 
         WHERE f.assunto = ?",
        [assunto.clone()],
        |row| row.get(0)
    ).unwrap_or(5.0);

    // Calculate elapsed days since the last review
    let last_review_date_str: Option<String> = conn.query_row(
        "SELECT MAX(data_resposta) FROM historico_revisao WHERE usuario_id = ? AND flashcard_id = ? AND data_resposta < ?",
        params![user_id, card_id, now],
        |row| row.get(0)
    ).ok();
    
    let elapsed_days = if let Some(date_str) = last_review_date_str {
        if let Some(last_date) = parse_datetime(&date_str) {
            let now_time = Utc::now().naive_utc();
            let diff = now_time.signed_duration_since(last_date);
            (diff.num_seconds() as f64 / 86400.0).max(0.0)
        } else {
            (int_val as f64).max(1.0)
        }
    } else {
        (int_val as f64).max(1.0)
    };

    // Calculate next review parameters
    let (novas_rep, novo_stability, novo_difficulty, mut novo_int, mut proxima_data) = calcular_proxima_revisao_fsrs(
        score, reps, stability, difficulty, retencao_alvo, tempo_resposta, limiar_mediano_assunto, elapsed_days, mod_materia, mod_assunto
    );

    // Apply daily limit scale
    let limite_diario: i64 = conn.query_row(
        "SELECT limite_diario FROM user WHERE id = ?",
        [user_id],
        |row| row.get(0),
    ).unwrap_or(30);

    if novo_int > 1 && limite_diario < 50 {
        let scale = 0.7f64.max(1.0f64.min(limite_diario as f64 / 50.0));
        novo_int = 1.max((novo_int as f64 * scale) as i64);
        proxima_data = Utc::now().naive_utc() + Duration::days(novo_int);
    }

    let proxima_data_str = proxima_data.format("%Y-%m-%d %H:%M:%S.%f").to_string();
    let estado = if score < 6 { "aprendizado" } else { "revisao" };

    if progress_res.is_some() {
        conn.execute(
            "UPDATE progresso_card SET repeticoes = ?, intervalo = ?, stability = ?, difficulty = ?, proxima_revisao = ?, estado = ? 
             WHERE usuario_id = ? AND flashcard_id = ?",
            params![novas_rep, novo_int, novo_stability, novo_difficulty, proxima_data_str, estado, user_id, card_id],
        ).map_err(|e| e.to_string())?;
    } else {
        conn.execute(
            "INSERT INTO progresso_card (usuario_id, flashcard_id, e_factor, repeticoes, intervalo, stability, difficulty, proxima_revisao, estado, retencao_alvo) 
             VALUES (?, ?, 2.5, ?, ?, ?, ?, ?, ?, ?)",
            params![user_id, card_id, novas_rep, novo_int, novo_stability, novo_difficulty, proxima_data_str, estado, retencao_alvo],
        ).map_err(|e| e.to_string())?;
    }

    // Calibrate user learning metrics synchronously
    if let Err(e) = calibrar_aprendizado_usuario(&conn, user_id) {
        println!("[IA Calibration Error] {}", e);
    }

    // Run Auto-Tuning of Target Retention and Leech Defense checks
    let _ = auto_tune_retencao_alvo(&conn, user_id);
    let _ = verificar_e_bloquear_leech(&conn, user_id, &assunto, card_id);

    if score == 0 {
        let tipo_erro_clone = tipo_erro.clone();
        std::thread::spawn(move || {
            let base_dir = "H:\\Meu Drive\\Pedro - CDSID\\Banco do Brasil";
            let script_path = format!("{}\\scratch\\generate_reinforcement.py", base_dir);
            let user_str = user_id.to_string();
            let card_str = card_id.to_string();
            let err_type = tipo_erro_clone.unwrap_or_default();
            
            println!("[Background Worker] Spawning generate_reinforcement.py for card {} with error type '{}'", card_str, err_type);
            
            let status = std::process::Command::new("python")
                .args(&[&script_path, &user_str, &card_str, &err_type])
                .status();
                
            match status {
                Ok(s) if s.success() => println!("[Background Worker] Reinforcement card generated and ingested successfully."),
                Ok(s) => eprintln!("[Background Worker] Script exited with error status: {:?}", s),
                Err(e) => eprintln!("[Background Worker] Failed to run reinforcement script: {}", e),
            }
        });
    }

    Ok(json!({
        "success": true,
        "novo_intervalo": novo_int,
        "novo_stability": novo_stability,
        "novo_difficulty": novo_difficulty,
        "proxima_revisao": proxima_data.format("%Y-%m-%d %H:%M:%S").to_string()
    }))
}

pub fn db_add_extra_limit(user_id: i64, extra_limit: i64) -> Result<(), String> {
    let conn = get_conn().map_err(|e| e.to_string())?;

    let _ = conn.execute("ALTER TABLE user ADD COLUMN limite_extra_hoje INTEGER DEFAULT 0", []);
    let _ = conn.execute("ALTER TABLE user ADD COLUMN data_limite_extra_reset VARCHAR(20) DEFAULT ''", []);

    let today_date_str = Utc::now().naive_utc().format("%Y-%m-%d").to_string();

    let (current_extra, reset_date): (i64, String) = conn.query_row(
        "SELECT COALESCE(limite_extra_hoje, 0), COALESCE(data_limite_extra_reset, '') FROM user WHERE id = ?",
        [user_id],
        |row| Ok((row.get(0)?, row.get(1)?)),
    ).unwrap_or((0, String::new()));

    let new_extra = if reset_date == today_date_str {
        current_extra + extra_limit
    } else {
        extra_limit
    };

    conn.execute(
        "UPDATE user SET limite_extra_hoje = ?, data_limite_extra_reset = ? WHERE id = ?",
        params![new_extra, today_date_str, user_id],
    ).map_err(|e| e.to_string())?;

    Ok(())
}


fn fsrs_retrievability(t: f64, s: f64) -> f64 {
    if s <= 0.0 {
        0.9 // By definition, S is the interval when R = 0.9
    } else {
        (1.0 + (19.0 / 81.0) * (t / s)).powf(-0.5)
    }
}

fn interpolate_w(w: &[f64], g: f64) -> f64 {
    let index = (g - 1.0).floor() as usize;
    if index >= w.len() - 1 {
        w[w.len() - 1]
    } else {
        let frac = g - 1.0 - index as f64;
        w[index] * (1.0 - frac) + w[index + 1] * frac
    }
}

pub fn calcular_proxima_revisao_fsrs(
    score: i64,
    reps: i64,
    stability_prev: f64,
    difficulty_prev: f64,
    retencao_alvo: f64,
    tempo_resposta: f64,
    limiar_mediano_assunto: f64,
    elapsed_days: f64,
    modificador_peso_materia: f64,
    modificador_assunto: f64,
) -> (i64, f64, f64, i64, NaiveDateTime) {
    // 1. Normalize slider rating (0-10) to FSRS grade g (1.0-4.0)
    let raw_g = 1.0 + ((score as f64) / 10.0) * 3.0;

    // 2. Hesitation Penalty: decrease grade if response time exceeds threshold
    let g = if score > 0 && limiar_mediano_assunto > 0.0 && tempo_resposta > limiar_mediano_assunto {
        let ratio = tempo_resposta / limiar_mediano_assunto;
        1.0f64.max(raw_g - ratio)
    } else {
        raw_g
    };

    // FSRS default weights (w0 to w16)
    const W: [f64; 17] = [
        0.4, 0.6, 2.4, 5.8,      // S0 (Again, Hard, Good, Easy)
        4.93, 0.94, 0.86, 0.01,  // D0 and D updates
        1.49, 0.14, 0.94,        // S recall multipliers
        2.18, 0.05, 0.34, 1.26, 0.29, 2.61 // S lapse multipliers
    ];

    let stability;
    let difficulty;
    let novas_repeticoes;

    if reps == 0 || stability_prev <= 0.0 {
        // Initial review (new card)
        novas_repeticoes = 1;
        stability = interpolate_w(&W[0..4], g);
        let d0 = W[4] - W[5] * (g - 3.0);
        difficulty = 1.0f64.max(10.0f64.min(d0));
    } else {
        // Subsequent review
        let r = fsrs_retrievability(elapsed_days, stability_prev);

        if score == 0 {
            // Lapse (forgot the card)
            novas_repeticoes = 0;
            // S' for lapse
            let s_lapse = W[11]
                * difficulty_prev.powf(-W[12])
                * ((stability_prev + 1.0).powf(W[13]) - 1.0)
                * (W[14] * (1.0 - r)).exp();
            stability = 0.1f64.max(s_lapse);

            // D' for lapse
            let d_prime = difficulty_prev + W[6];
            difficulty = 1.0f64.max(10.0f64.min(d_prime));
        } else {
            // Recall (remembered the card)
            novas_repeticoes = reps + 1;
            
            // D' for recall
            let d_raw = difficulty_prev - W[6] * (g - 3.0);
            let d_prime = W[7] * (W[4] - W[5] * (3.0 - 3.0)) + (1.0 - W[7]) * d_raw; // Mean reversion
            difficulty = 1.0f64.max(10.0f64.min(d_prime));

            // S' for recall
            let s_inc = 1.0 + (W[8].exp()) * (11.0 - difficulty) * stability_prev.powf(-W[9]) * ((W[10] * (1.0 - r)).exp() - 1.0);
            stability = (stability_prev * s_inc).max(0.1);
        }
    }

    // Apply global subject context gravity modifiers
    let mod_combinado = modificador_peso_materia * modificador_assunto;
    let mut stability_final = stability;
    if mod_combinado > 1.0 {
        stability_final = (stability / mod_combinado).max(0.1);
    }

    // Calculate next interval based on stability and Target Retention
    let mut novo_intervalo = if score <= 2 {
        0 // Restudy same day
    } else {
        let multiplier = retencao_alvo.powf(-2.0) - 1.0;
        let scale = 19.0 / 81.0;
        ((stability_final / scale) * multiplier).round() as i64
    };

    if score > 2 && novo_intervalo < 1 {
        novo_intervalo = 1;
    }

    let proxima_data = Utc::now().naive_utc() + Duration::days(novo_intervalo);

    (novas_repeticoes, stability, difficulty, novo_intervalo, proxima_data)
}

pub fn calibrar_aprendizado_usuario(conn: &Connection, usuario_id: i64) -> Result<()> {
    // --- 0. Response Time Baseline ---
    let media_geral_res: Option<f64> = conn.query_row(
        "SELECT AVG(tempo_resposta_segundos) FROM historico_revisao WHERE usuario_id = ?",
        [usuario_id],
        |row| row.get(0)
    ).ok().flatten();
    
    let mut media_geral_tempo = media_geral_res.unwrap_or(5.0);
    if media_geral_tempo <= 0.0 {
        media_geral_tempo = 5.0;
    }

    // --- 1. Calibrate by Materia ---
    let mut stmt_mats = conn.prepare(
        "SELECT DISTINCT f.materia_id FROM historico_revisao hr
         JOIN flashcard f ON hr.flashcard_id = f.id
         WHERE hr.usuario_id = ?"
    )?;
    
    let materias_revisadas = stmt_mats.query_map([usuario_id], |row| row.get::<_, i64>(0))?
        .collect::<Result<Vec<i64>>>()?;

    for materia_id in materias_revisadas {
        let mut stmt_history = conn.prepare(
            "SELECT hr.nota_selecionada, hr.tempo_resposta_segundos 
             FROM historico_revisao hr
             JOIN flashcard f ON hr.flashcard_id = f.id
             WHERE hr.usuario_id = ? AND f.materia_id = ?
             ORDER BY hr.data_resposta DESC
             LIMIT 20"
        )?;

        let history = stmt_history.query_map(params![usuario_id, materia_id], |row| {
            Ok((row.get::<_, i64>(0)?, row.get::<_, f64>(1)?))
        })?.collect::<Result<Vec<(i64, f64)>>>()?;

        if history.is_empty() {
            continue;
        }

        let count = history.len() as f64;
        let sum_nota: i64 = history.iter().map(|h| h.0).sum();
        let sum_tempo: f64 = history.iter().map(|h| h.1).sum();
        let falhas = history.iter().filter(|h| h.0 < 6).count() as f64;

        let media_nota = sum_nota as f64 / count;
        let media_tempo = sum_tempo / count;
        let taxa_esq = falhas / count;

        let zona_risco = (media_nota < 5.0) || (media_tempo > 1.5 * media_geral_tempo);

        let metric_exists: Option<f64> = conn.query_row(
            "SELECT modificador_peso_ia FROM metricas_aprendizado_usuario WHERE usuario_id = ? AND materia_id = ?",
            params![usuario_id, materia_id],
            |row| row.get(0)
        ).ok();

        let mut modificador = metric_exists.unwrap_or(1.0);

        if zona_risco {
            let score_deficit = 0.0f64.max(5.0f64 - media_nota);
            let incremento_nota = score_deficit * 0.1;
            let tempo_ratio = media_tempo / media_geral_tempo;
            let incremento_tempo = if tempo_ratio > 1.5 { 0.2f64.min((tempo_ratio - 1.5) * 0.1) } else { 0.0 };
            let novo_peso = 1.0 + 0.15 + incremento_nota + incremento_tempo;
            modificador = 1.5f64.min(novo_peso);
        } else {
            modificador = 1.0f64.max(modificador - 0.05);
        }

        if metric_exists.is_some() {
            conn.execute(
                "UPDATE metricas_aprendizado_usuario 
                 SET taxa_esquecimento_atual = ?, tempo_medio_resposta = ?, modificador_peso_ia = ?
                 WHERE usuario_id = ? AND materia_id = ?",
                params![taxa_esq, media_tempo, modificador, usuario_id, materia_id],
            )?;
        } else {
            conn.execute(
                "INSERT INTO metricas_aprendizado_usuario (usuario_id, materia_id, taxa_esquecimento_atual, tempo_medio_resposta, modificador_peso_ia)
                 VALUES (?, ?, ?, ?, ?)",
                params![usuario_id, materia_id, taxa_esq, media_tempo, modificador],
            )?;
        }
    }

    // --- 2. Calibrate by Assunto ---
    let mut stmt_assuntos = conn.prepare(
        "SELECT f.assunto, f.materia_id, COUNT(hr.id) as total, SUM(CASE WHEN hr.nota_selecionada < 6 THEN 1 ELSE 0 END) as erros
         FROM flashcard f
         JOIN historico_revisao hr ON hr.flashcard_id = f.id
         WHERE hr.usuario_id = ? AND f.assunto IS NOT NULL AND f.assunto != ''
         GROUP BY f.assunto, f.materia_id"
    )?;

    struct AssuntoRow {
        assunto: String,
        materia_id: i64,
        total: i64,
        erros: i64,
    }

    let assuntos_revisados = stmt_assuntos.query_map([usuario_id], |row| {
        Ok(AssuntoRow {
            assunto: row.get(0)?,
            materia_id: row.get(1)?,
            total: row.get(2)?,
            erros: row.get(3)?,
        })
    })?.collect::<Result<Vec<AssuntoRow>>>()?;

    for row in assuntos_revisados {
        if row.total == 0 {
            continue;
        }

        let taxa_erro = row.erros as f64 / row.total as f64;
        let novo_mod = if taxa_erro > 0.70 {
            2.5
        } else if taxa_erro > 0.50 {
            1.8
        } else if taxa_erro > 0.30 {
            1.4
        } else if taxa_erro > 0.15 {
            1.15
        } else {
            1.0
        };

        let metric_exists: Option<f64> = conn.query_row(
            "SELECT modificador_ia FROM metricas_assunto WHERE usuario_id = ? AND assunto = ?",
            params![usuario_id, row.assunto],
            |row| row.get(0)
        ).ok();

        let mut current_mod = metric_exists.unwrap_or(1.0);
        let delta = novo_mod - current_mod;
        current_mod = current_mod + (-0.3f64).max(0.3f64.min(delta));
        current_mod = current_mod.max(1.0);

        if metric_exists.is_some() {
            conn.execute(
                "UPDATE metricas_assunto SET total_revisoes = ?, total_erros = ?, taxa_erro = ?, modificador_ia = ?
                 WHERE usuario_id = ? AND assunto = ?",
                params![row.total, row.erros, taxa_erro, current_mod, usuario_id, row.assunto],
            )?;
        } else {
            conn.execute(
                "INSERT INTO metricas_assunto (usuario_id, assunto, materia_id, total_revisoes, total_erros, taxa_erro, modificador_ia)
                 VALUES (?, ?, ?, ?, ?, ?, ?)",
                params![usuario_id, row.assunto, row.materia_id, row.total, row.erros, taxa_erro, current_mod],
            )?;
        }
    }

    Ok(())
}

pub fn auto_tune_retencao_alvo(conn: &Connection, usuario_id: i64) -> Result<(), String> {
    let (mut retencao_alvo, data_ultimo_tuning): (f64, String) = conn.query_row(
        "SELECT COALESCE(retencao_alvo, 0.90), COALESCE(data_ultimo_tuning, '') FROM user WHERE id = ?",
        [usuario_id],
        |row| Ok((row.get(0)?, row.get(1)?))
    ).unwrap_or((0.90, String::new()));

    let now_date = Utc::now().naive_utc().format("%Y-%m-%d").to_string();

    let should_tune = if data_ultimo_tuning.is_empty() {
        true
    } else if let Some(last_date) = parse_datetime(&format!("{} 00:00:00", data_ultimo_tuning)) {
        let diff = Utc::now().naive_utc().signed_duration_since(last_date);
        diff.num_days() >= 7
    } else {
        true
    };

    if !should_tune {
        return Ok(());
    }

    let seven_days_ago = (Utc::now().naive_utc() - Duration::days(7)).format("%Y-%m-%d %H:%M:%S").to_string();
    let stats: Option<(i64, i64)> = conn.query_row(
        "SELECT COUNT(*), SUM(CASE WHEN nota_selecionada >= 6 THEN 1 ELSE 0 END) 
         FROM historico_revisao 
         WHERE usuario_id = ? AND data_resposta >= ?",
         params![usuario_id, seven_days_ago],
        |row| Ok((row.get(0)?, row.get(1)?))
    ).ok();

    if let Some((total, correct)) = stats {
        if total >= 5 {
            let true_r = correct as f64 / total as f64;
            let mut adjusted = false;
            if true_r > 0.95 {
                retencao_alvo = (retencao_alvo - 0.02).max(0.70);
                adjusted = true;
            } else if true_r < 0.85 {
                retencao_alvo = (retencao_alvo + 0.02).min(0.97);
                adjusted = true;
            }

            if adjusted {
                conn.execute(
                    "UPDATE user SET retencao_alvo = ?, data_ultimo_tuning = ? WHERE id = ?",
                    params![retencao_alvo, now_date, usuario_id]
                ).map_err(|e| e.to_string())?;

                conn.execute(
                    "UPDATE progresso_card SET retencao_alvo = ? WHERE usuario_id = ?",
                    params![retencao_alvo, usuario_id]
                ).map_err(|e| e.to_string())?;
                
                println!("[AutoTune] Adjusted Target Retention to {:.2} for user {} (True_R: {:.2}%)", retencao_alvo, usuario_id, true_r * 100.0);
            } else {
                conn.execute(
                    "UPDATE user SET data_ultimo_tuning = ? WHERE id = ?",
                    params![now_date, usuario_id]
                ).map_err(|e| e.to_string())?;
            }
        }
    }

    Ok(())
}

pub fn verificar_e_bloquear_leech(
    conn: &Connection,
    usuario_id: i64,
    assunto: &str,
    card_id: i64,
) -> Result<(), String> {
    if assunto.is_empty() {
        return Ok(());
    }

    let mut should_block = false;

    let difficulty: f64 = conn.query_row(
        "SELECT COALESCE(difficulty, 0.0) FROM progresso_card WHERE usuario_id = ? AND flashcard_id = ? ORDER BY id DESC LIMIT 1",
        params![usuario_id, card_id],
        |row| row.get(0)
    ).unwrap_or(0.0);

    if difficulty >= 8.5 {
        println!("[Leech Defense] Card {} has difficulty {:.2} >= 8.5. Subject '{}' will be blocked.", card_id, difficulty, assunto);
        should_block = true;
    }

    if !should_block {
        let consecutive_errors: i64 = conn.query_row(
            "SELECT COUNT(*) FROM (
                SELECT nota_selecionada FROM historico_revisao 
                WHERE usuario_id = ? AND flashcard_id = ? 
                ORDER BY data_resposta DESC LIMIT 4
             ) WHERE nota_selecionada < 6",
            params![usuario_id, card_id],
            |row| row.get(0)
        ).unwrap_or(0);

        if consecutive_errors >= 4 {
            println!("[Leech Defense] Card {} has {} consecutive errors. Subject '{}' will be blocked.", card_id, consecutive_errors, assunto);
            should_block = true;
        }
    }

    if !should_block {
        let seven_days_ago = (Utc::now().naive_utc() - Duration::days(7)).format("%Y-%m-%d %H:%M:%S").to_string();
        let theory_errors: i64 = conn.query_row(
            "SELECT COUNT(*) FROM historico_revisao hr 
             JOIN flashcard f ON hr.flashcard_id = f.id 
             WHERE hr.usuario_id = ? AND f.assunto = ? 
               AND (hr.tipo_erro LIKE '%Teoria%' OR hr.tipo_erro LIKE '%teoria%')
               AND hr.data_resposta >= ?",
            params![usuario_id, assunto, seven_days_ago],
            |row| row.get(0)
        ).unwrap_or(0);

        if theory_errors >= 3 {
            println!("[Leech Defense] Subject '{}' has {} 'Não entendi a Teoria' errors in 7 days. Subject will be blocked.", assunto, theory_errors);
            should_block = true;
        }
    }

    if !should_block {
        let mut stmt_cfi = conn.prepare(
            "SELECT strftime('%Y-%m-%d', hr.data_resposta) as dia, AVG(hr.cfi) as avg_cfi
             FROM historico_revisao hr
             JOIN flashcard f ON hr.flashcard_id = f.id
             WHERE hr.usuario_id = ? AND f.assunto = ?
             GROUP BY dia
             ORDER BY dia DESC
             LIMIT 3"
        ).map_err(|e| e.to_string())?;

        let cfi_trends = stmt_cfi.query_map(params![usuario_id, assunto], |row| {
            Ok(row.get::<_, f64>(1)?)
        }).map_err(|e| e.to_string())?.collect::<Result<Vec<f64>>>().unwrap_or_default();

        if cfi_trends.len() == 3 && cfi_trends[0] > cfi_trends[1] && cfi_trends[1] > cfi_trends[2] {
            println!("[Leech Defense] Subject '{}' has strictly rising CFI average ({:.2} > {:.2} > {:.2}). Subject will be blocked.", 
                     assunto, cfi_trends[0], cfi_trends[1], cfi_trends[2]);
            should_block = true;
        }
    }

    if should_block {
        let now_str = now_str();
        conn.execute(
            "INSERT INTO bloqueio_assunto (usuario_id, assunto, data_bloqueio, feynman_confirmado) 
             VALUES (?, ?, ?, 0)",
            params![usuario_id, assunto, now_str],
        ).map_err(|e| e.to_string())?;

        let bury_time = (Utc::now().naive_utc() + Duration::hours(48)).format("%Y-%m-%d %H:%M:%S.%f").to_string();
        conn.execute(
            "UPDATE progresso_card 
             SET proxima_revisao = ? 
             WHERE usuario_id = ? 
               AND flashcard_id IN (SELECT id FROM flashcard WHERE assunto = ?)",
            params![bury_time, usuario_id, assunto],
        ).map_err(|e| e.to_string())?;
        
        println!("[Leech Defense] All cards in subject '{}' buried for 48 hours.", assunto);
    }

    Ok(())
}

pub fn db_get_baralho(
    _user_id: i64,
    concurso_id: i64,
    materia_id: Option<i64>,
    assunto: &str,
    page: i64,
) -> Result<Value, String> {
    let conn = get_conn().map_err(|e| e.to_string())?;
    let per_page = 20;
    let offset = (page - 1) * per_page;

    let mut query = "SELECT f.id, f.materia_id, m.nome as materia_nome, f.pergunta, f.resposta, f.assunto, f.pdf_path, f.pdf_page 
                     FROM flashcard f
                     JOIN materia m ON f.materia_id = m.id
                     WHERE m.concurso_id = ?".to_string();
                     
    let mut params_vec: Vec<rusqlite::types::Value> = vec![rusqlite::types::Value::Integer(concurso_id)];

    if let Some(m_id) = materia_id {
        query.push_str(" AND f.materia_id = ?");
        params_vec.push(rusqlite::types::Value::Integer(m_id));
    }

    if !assunto.is_empty() {
        query.push_str(" AND f.assunto LIKE ?");
        params_vec.push(rusqlite::types::Value::Text(format!("%{}%", assunto)));
    }

    // Get count
    let count_query = format!("SELECT COUNT(*) FROM ({})", query);
    
    // Perform Count Query
    let count_params: Vec<&dyn rusqlite::ToSql> = params_vec.iter().map(|v| v as &dyn rusqlite::ToSql).collect();
    let total: i64 = conn.query_row(&count_query, &*count_params, |row| row.get(0)).map_err(|e| e.to_string())?;

    // Perform Paginated Select
    query.push_str(" LIMIT ? OFFSET ?");
    let mut select_params_vec = params_vec.clone();
    select_params_vec.push(rusqlite::types::Value::Integer(per_page));
    select_params_vec.push(rusqlite::types::Value::Integer(offset));
    
    let select_params: Vec<&dyn rusqlite::ToSql> = select_params_vec.iter().map(|v| v as &dyn rusqlite::ToSql).collect();
    let mut stmt = conn.prepare(&query).map_err(|e| e.to_string())?;
    
    let flashcards = stmt.query_map(&*select_params, |row| {
        Ok(json!({
            "id": row.get::<_, i64>(0)?,
            "materia_id": row.get::<_, i64>(1)?,
            "materia_nome": row.get::<_, String>(2)?,
            "pergunta": row.get::<_, String>(3)?,
            "resposta": row.get::<_, String>(4)?,
            "assunto": row.get::<_, Option<String>>(5)?.unwrap_or_default(),
            "pdf_path": row.get::<_, Option<String>>(6)?.unwrap_or_default(),
            "pdf_page": row.get::<_, Option<i64>>(7)?.unwrap_or(1)
        }))
    }).map_err(|e| e.to_string())?.collect::<Result<Vec<Value>>>().map_err(|e| e.to_string())?;

    let total_pages = (total + per_page - 1) / per_page;

    // Distinct assuntos
    let mut stmt_assuntos = conn.prepare(
        "SELECT DISTINCT f.assunto FROM flashcard f
         JOIN materia m ON f.materia_id = m.id
         WHERE m.concurso_id = ? AND f.assunto IS NOT NULL AND f.assunto != ''
         ORDER BY f.assunto"
    ).map_err(|e| e.to_string())?;
    
    let distinct_assuntos = stmt_assuntos.query_map([concurso_id], |row| row.get::<_, String>(0)).map_err(|e| e.to_string())?
        .collect::<Result<Vec<String>>>().map_err(|e| e.to_string())?;

    // Materias list for filters
    let mut stmt_mats = conn.prepare("SELECT id, nome FROM materia WHERE concurso_id = ?").map_err(|e| e.to_string())?;
    let materias = stmt_mats.query_map([concurso_id], |row| {
        Ok(json!({
            "id": row.get::<_, i64>(0)?,
            "nome": row.get::<_, String>(1)?
        }))
    }).map_err(|e| e.to_string())?.collect::<Result<Vec<Value>>>().map_err(|e| e.to_string())?;

    Ok(json!({
        "flashcards": flashcards,
        "total": total,
        "page": page,
        "total_pages": total_pages,
        "assuntos": distinct_assuntos,
        "materias": materias
    }))
}

pub fn db_get_stats(user_id: i64, concurso_id: i64, date_from: Option<&str>, date_to: Option<&str>) -> Result<Value, String> {
    let conn = get_conn().map_err(|e| e.to_string())?;

    // Build date filter clause and params for historico_revisao queries
    let has_date_filter = date_from.is_some() || date_to.is_some();
    let date_from_val = date_from.unwrap_or("1970-01-01 00:00:00");
    let date_to_val = date_to.unwrap_or("2999-12-31 23:59:59");

    // Total flashcards
    let total_cards: i64 = conn.query_row(
        "SELECT COUNT(*) FROM flashcard f
         JOIN materia m ON f.materia_id = m.id
         WHERE m.concurso_id = ?",
        [concurso_id],
        |row| row.get(0)
    ).unwrap_or(0);

    // States breakdown (always shows current state, not filtered by period)
    let mut stmt_states = conn.prepare(
        "SELECT pc.estado, pc.intervalo FROM progresso_card pc
         JOIN flashcard f ON pc.flashcard_id = f.id
         JOIN materia m ON f.materia_id = m.id
         WHERE pc.usuario_id = ? AND m.concurso_id = ?"
    ).map_err(|e| e.to_string())?;

    let mut unseen_count = total_cards;
    let mut learning_count = 0;
    let mut young_count = 0;
    let mut mature_count = 0;

    let mut rows_states = stmt_states.query(params![user_id, concurso_id]).map_err(|e| e.to_string())?;
    while let Some(row) = rows_states.next().map_err(|e| e.to_string())? {
        unseen_count -= 1;
        let estado: String = row.get(0).map_err(|e| e.to_string())?;
        let intervalo: i64 = row.get(1).map_err(|e| e.to_string())?;
        if estado == "aprendizado" {
            learning_count += 1;
        } else if estado == "revisao" {
            if intervalo >= 21 {
                mature_count += 1;
            } else {
                young_count += 1;
            }
        } else {
            unseen_count += 1; // Fallback
        }
    }
    
    if unseen_count < 0 {
        unseen_count = 0;
    }

    // Revision History — filtered by date range
    let mut stmt_history = conn.prepare(
        "SELECT hr.nota_selecionada, hr.tempo_resposta_segundos, hr.data_resposta FROM historico_revisao hr
         JOIN flashcard f ON hr.flashcard_id = f.id
         JOIN materia m ON f.materia_id = m.id
         WHERE hr.usuario_id = ? AND m.concurso_id = ? AND hr.data_resposta >= ? AND hr.data_resposta <= ?"
    ).map_err(|e| e.to_string())?;

    let mut total_reviews = 0;
    let mut total_time_seconds = 0.0;
    let mut successful_reviews = 0;
    let mut errei_cnt = 0;
    let mut dificil_cnt = 0;
    let mut acertei_cnt = 0;
    let mut facil_cnt = 0;
    let mut hourly_counts = vec![0; 24];

    let mut rows_history = stmt_history.query(params![user_id, concurso_id, date_from_val, date_to_val]).map_err(|e| e.to_string())?;
    while let Some(row) = rows_history.next().map_err(|e| e.to_string())? {
        total_reviews += 1;
        let nota: i64 = row.get(0).map_err(|e| e.to_string())?;
        let tempo: f64 = row.get(1).map_err(|e| e.to_string())?;
        let date_str: String = row.get(2).map_err(|e| e.to_string())?;

        total_time_seconds += tempo;
        if nota >= 6 {
            successful_reviews += 1;
        }

        if nota <= 2 {
            errei_cnt += 1;
        } else if nota <= 5 {
            dificil_cnt += 1;
        } else if nota <= 8 {
            acertei_cnt += 1;
        } else {
            facil_cnt += 1;
        }

        if let Some(dt) = parse_datetime(&date_str) {
            // Local timezone is UTC-3, adjust hour
            let hour_local = (dt.time().hour() as i64 + 21) % 24; // (hour - 3 + 24) % 24
            hourly_counts[hour_local as usize] += 1;
        }
    }

    let avg_time = if total_reviews > 0 { total_time_seconds / total_reviews as f64 } else { 0.0 };
    let total_time_minutes = (total_time_seconds / 60.0 * 10.0).round() / 10.0;
    let retention_rate = if total_reviews > 0 { (successful_reviews as f64 / total_reviews as f64) * 100.0 } else { 0.0 };

    let errei_pct = if total_reviews > 0 { (errei_cnt as f64 / total_reviews as f64) * 100.0 } else { 0.0 };
    let dificil_pct = if total_reviews > 0 { (dificil_cnt as f64 / total_reviews as f64) * 100.0 } else { 0.0 };
    let acertei_pct = if total_reviews > 0 { (acertei_cnt as f64 / total_reviews as f64) * 100.0 } else { 0.0 };
    let facil_pct = if total_reviews > 0 { (facil_cnt as f64 / total_reviews as f64) * 100.0 } else { 0.0 };

    let max_hour_count = *hourly_counts.iter().max().unwrap_or(&0);

    // Subject breakdown — filtered by date range
    let mut stmt_mats = conn.prepare("SELECT id, nome FROM materia WHERE concurso_id = ?").map_err(|e| e.to_string())?;
    let materias = stmt_mats.query_map([concurso_id], |row| {
        Ok((row.get::<_, i64>(0)?, row.get::<_, String>(1)?))
    }).map_err(|e| e.to_string())?.collect::<Result<Vec<(i64, String)>>>().map_err(|e| e.to_string())?;

    let mut materia_stats = Vec::new();
    for (m_id, m_nome) in materias {
        let m_total: i64 = conn.query_row("SELECT COUNT(*) FROM flashcard WHERE materia_id = ?", [m_id], |row| row.get(0)).unwrap_or(0);
        
        let mut m_reviews = 0;
        let mut m_success = 0;
        let mut m_sum_tempo = 0.0;
        
        let mut stmt_m_hist = conn.prepare(
            "SELECT hr.nota_selecionada, hr.tempo_resposta_segundos FROM historico_revisao hr
             JOIN flashcard f ON hr.flashcard_id = f.id
             WHERE hr.usuario_id = ? AND f.materia_id = ? AND hr.data_resposta >= ? AND hr.data_resposta <= ?"
        ).map_err(|e| e.to_string())?;
        
        let mut rows_m_hist = stmt_m_hist.query(params![user_id, m_id, date_from_val, date_to_val]).map_err(|e| e.to_string())?;
        while let Some(row) = rows_m_hist.next().map_err(|e| e.to_string())? {
            m_reviews += 1;
            let nota: i64 = row.get(0).map_err(|e| e.to_string())?;
            let tempo: f64 = row.get(1).map_err(|e| e.to_string())?;
            m_sum_tempo += tempo;
            if nota >= 6 {
                m_success += 1;
            }
        }

        let m_retention = if m_reviews > 0 { (m_success as f64 / m_reviews as f64) * 100.0 } else { 0.0 };
        let m_avg_time = if m_reviews > 0 { m_sum_tempo / m_reviews as f64 } else { 0.0 };

        let m_seen: i64 = conn.query_row(
            "SELECT COUNT(*) FROM progresso_card pc
             JOIN flashcard f ON pc.flashcard_id = f.id
             WHERE pc.usuario_id = ? AND f.materia_id = ?",
            params![user_id, m_id],
            |row| row.get(0)
        ).unwrap_or(0);

        let m_unseen = m_total - m_seen;
        let seen_pct = if m_total > 0 { (m_seen as f64 / m_total as f64) * 100.0 } else { 0.0 };

        materia_stats.append(&mut vec![json!({
            "name": m_nome,
            "total": m_total,
            "reviews": m_reviews,
            "retention": (m_retention * 10.0).round() / 10.0,
            "avg_time": (m_avg_time * 100.0).round() / 100.0,
            "seen_pct": (seen_pct * 10.0).round() / 10.0,
            "unseen": m_unseen
        })]);
    }

    // Breakdown by topics/assuntos — filtered by date range
    let assunto_query = if has_date_filter {
        "SELECT 
            f.assunto, 
            m.nome as materia_nome, 
            COUNT(f.id) as total_cards,
            COALESCE((SELECT COUNT(*) FROM historico_revisao hr2 JOIN flashcard f2 ON hr2.flashcard_id = f2.id WHERE f2.assunto = f.assunto AND hr2.usuario_id = ? AND hr2.data_resposta >= ? AND hr2.data_resposta <= ?), 0) as total_reviews,
            COALESCE((SELECT CAST(SUM(CASE WHEN hr3.nota_selecionada < 6 THEN 1 ELSE 0 END) AS REAL) / MAX(COUNT(*), 1) FROM historico_revisao hr3 JOIN flashcard f3 ON hr3.flashcard_id = f3.id WHERE f3.assunto = f.assunto AND hr3.usuario_id = ? AND hr3.data_resposta >= ? AND hr3.data_resposta <= ?), 0.0) as taxa_erro,
            COALESCE(ma.modificador_ia, 1.0) as modificador_ia
         FROM flashcard f
         JOIN materia m ON f.materia_id = m.id
         LEFT JOIN metricas_assunto ma ON ma.assunto = f.assunto AND ma.usuario_id = ?
         WHERE m.concurso_id = ? AND f.assunto IS NOT NULL AND f.assunto != ''
         GROUP BY f.assunto, m.nome"
    } else {
        ""
    };

    struct AssuntoMetric {
        name: String,
        materia_nome: String,
        total_cards: i64,
        total_reviews: i64,
        taxa_erro: f64,
        modificador_ia: f64,
    }

    let mut assunto_stats = Vec::new();

    if has_date_filter {
        // Use date-filtered subqueries for assunto stats
        let mut stmt_assuntos = conn.prepare(assunto_query).map_err(|e| e.to_string())?;
        let rows_assuntos = stmt_assuntos.query_map(
            params![user_id, date_from_val, date_to_val, user_id, date_from_val, date_to_val, user_id, concurso_id],
            |row| {
                Ok(AssuntoMetric {
                    name: row.get(0)?,
                    materia_nome: row.get(1)?,
                    total_cards: row.get(2)?,
                    total_reviews: row.get(3)?,
                    taxa_erro: row.get(4)?,
                    modificador_ia: row.get(5)?,
                })
            }
        ).map_err(|e| e.to_string())?;

        for a in rows_assuntos {
            let a = a.map_err(|e| e.to_string())?;
            let retention = if a.total_reviews > 0 { Some((1.0 - a.taxa_erro) * 100.0) } else { None };
            assunto_stats.push(json!({
                "name": a.name,
                "materia_nome": a.materia_nome,
                "total_cards": a.total_cards,
                "total_reviews": a.total_reviews,
                "retention_rate": retention.map(|r| (r * 10.0).round() / 10.0),
                "modificador_ia": (a.modificador_ia * 100.0).round() / 100.0
            }));
        }
    } else {
        // Original query using metricas_assunto (all-time, pre-computed)
        let mut stmt_assuntos = conn.prepare(
            "SELECT 
                f.assunto, 
                m.nome as materia_nome, 
                COUNT(f.id) as total_cards,
                COALESCE(ma.total_revisoes, 0) as total_reviews,
                COALESCE(ma.taxa_erro, 0.0) as taxa_erro,
                COALESCE(ma.modificador_ia, 1.0) as modificador_ia
             FROM flashcard f
             JOIN materia m ON f.materia_id = m.id
             LEFT JOIN metricas_assunto ma ON ma.assunto = f.assunto AND ma.usuario_id = ?
             WHERE m.concurso_id = ? AND f.assunto IS NOT NULL AND f.assunto != ''
             GROUP BY f.assunto, m.nome"
        ).map_err(|e| e.to_string())?;

        let rows_assuntos = stmt_assuntos.query_map(params![user_id, concurso_id], |row| {
            Ok(AssuntoMetric {
                name: row.get(0)?,
                materia_nome: row.get(1)?,
                total_cards: row.get(2)?,
                total_reviews: row.get(3)?,
                taxa_erro: row.get(4)?,
                modificador_ia: row.get(5)?,
            })
        }).map_err(|e| e.to_string())?;

        for a in rows_assuntos {
            let a = a.map_err(|e| e.to_string())?;
            let retention = if a.total_reviews > 0 { Some((1.0 - a.taxa_erro) * 100.0) } else { None };
            assunto_stats.push(json!({
                "name": a.name,
                "materia_nome": a.materia_nome,
                "total_cards": a.total_cards,
                "total_reviews": a.total_reviews,
                "retention_rate": retention.map(|r| (r * 10.0).round() / 10.0),
                "modificador_ia": (a.modificador_ia * 100.0).round() / 100.0
            }));
        }
    }

    assunto_stats.sort_by(|a, b| {
        let m_a = a["modificador_ia"].as_f64().unwrap_or(1.0);
        let m_b = b["modificador_ia"].as_f64().unwrap_or(1.0);
        m_b.partial_cmp(&m_a).unwrap_or(std::cmp::Ordering::Equal)
    });

    // Daily evolution data — filtered by date range
    let mut daily_evolution = Vec::new();
    let mut stmt_daily = conn.prepare(
        "SELECT DATE(hr.data_resposta) as review_date, 
                COUNT(*) as total,
                SUM(CASE WHEN hr.nota_selecionada >= 6 THEN 1 ELSE 0 END) as acertos,
                SUM(CASE WHEN hr.nota_selecionada < 6 THEN 1 ELSE 0 END) as erros
         FROM historico_revisao hr
         JOIN flashcard f ON hr.flashcard_id = f.id
         JOIN materia m ON f.materia_id = m.id
         WHERE hr.usuario_id = ? AND m.concurso_id = ? AND hr.data_resposta >= ? AND hr.data_resposta <= ?
         GROUP BY DATE(hr.data_resposta)
         ORDER BY review_date ASC"
    ).map_err(|e| e.to_string())?;

    let mut rows_daily = stmt_daily.query(params![user_id, concurso_id, date_from_val, date_to_val]).map_err(|e| e.to_string())?;
    while let Some(row) = rows_daily.next().map_err(|e| e.to_string())? {
        let date: String = row.get(0).map_err(|e| e.to_string())?;
        let total: i64 = row.get(1).map_err(|e| e.to_string())?;
        let acertos: i64 = row.get(2).map_err(|e| e.to_string())?;
        let erros: i64 = row.get(3).map_err(|e| e.to_string())?;
        daily_evolution.push(json!({
            "date": date,
            "total": total,
            "acertos": acertos,
            "erros": erros
        }));
    }

    Ok(json!({
        "total_cards": total_cards,
        "unseen_count": unseen_count,
        "learning_count": learning_count,
        "young_count": young_count,
        "mature_count": mature_count,
        "total_reviews": total_reviews,
        "total_time_minutes": total_time_minutes,
        "avg_time": (avg_time * 100.0).round() / 100.0,
        "retention_rate": (retention_rate * 10.0).round() / 10.0,
        "errei_cnt": errei_cnt,
        "dificil_cnt": dificil_cnt,
        "acertei_cnt": acertei_cnt,
        "facil_cnt": facil_cnt,
        "errei_pct": (errei_pct * 10.0).round() / 10.0,
        "dificil_pct": (dificil_pct * 10.0).round() / 10.0,
        "acertei_pct": (acertei_pct * 10.0).round() / 10.0,
        "facil_pct": (facil_pct * 10.0).round() / 10.0,
        "hourly_counts": hourly_counts,
        "max_hour_count": max_hour_count,
        "materia_stats": materia_stats,
        "assunto_stats": assunto_stats,
        "daily_evolution": daily_evolution
    }))
}

pub fn db_get_topic_cards(concurso_id: i64, assunto: &str) -> Result<Value, String> {
    let conn = get_conn().map_err(|e| e.to_string())?;
    
    let mut stmt = conn.prepare(
        "SELECT f.id, f.pergunta, f.resposta FROM flashcard f
         JOIN materia m ON f.materia_id = m.id
         WHERE m.concurso_id = ? AND f.assunto = ?"
    ).map_err(|e| e.to_string())?;
    
    let cards = stmt.query_map(params![concurso_id, assunto], |row| {
        Ok(json!({
            "id": row.get::<_, i64>(0)?,
            "pergunta": row.get::<_, String>(1)?,
            "resposta": row.get::<_, String>(2)?
        }))
    }).map_err(|e| e.to_string())?.collect::<Result<Vec<Value>>>().map_err(|e| e.to_string())?;
    
    Ok(json!(cards))
}


pub fn db_validate_feynman_explanation(
    user_id: i64,
    assunto: &str,
    explanation: &str,
) -> Result<Value, String> {
    let base_dir = "H:\\Meu Drive\\Pedro - CDSID\\Banco do Brasil";
    let script_path = format!("{}\\scratch\\feynman_validator.py", base_dir);
    let user_str = user_id.to_string();

    let output = std::process::Command::new("python")
        .args(&[&script_path, &user_str, assunto, explanation])
        .output()
        .map_err(|e| format!("Falha ao executar validador Feynman: {}", e))?;

    if !output.status.success() {
        let err_str = String::from_utf8_lossy(&output.stderr).to_string();
        return Err(format!("Erro no validador Feynman: {}", err_str));
    }

    let stdout_str = String::from_utf8_lossy(&output.stdout).to_string();
    let json_val: Value = serde_json::from_str(&stdout_str)
        .map_err(|e| format!("Falha ao analisar resposta do validador: {}. Output: {}", e, stdout_str))?;

    Ok(json_val)
}

pub fn db_save_settings(user_id: i64, action: &str, value: &str) -> Result<(), String> {
    let conn = get_conn().map_err(|e| e.to_string())?;

    if action == "unblock_subject" {
        conn.execute(
            "UPDATE bloqueio_assunto SET feynman_confirmado = 1 WHERE usuario_id = ? AND assunto = ?",
            params![user_id, value]
        ).map_err(|e| e.to_string())?;
        return Ok(());
    }

    if action == "limite" {
        let limit: i64 = value.parse().map_err(|_| "Invalid limit number".to_string())?;
        if limit >= 1 && limit <= 500 {
            conn.execute(
                "UPDATE user SET limite_diario = ? WHERE id = ?",
                params![limit, user_id]
            ).map_err(|e| e.to_string())?;
        } else {
            return Err("Limite deve estar entre 1 e 500.".to_string());
        }
    } else if action == "tema" {
        if value == "dark" || value == "light" {
            conn.execute(
                "UPDATE user SET tema = ? WHERE id = ?",
                params![value, user_id]
            ).map_err(|e| e.to_string())?;
        }
    } else if action == "priorizar_cesgranrio" {
        let val: i64 = value.parse().map_err(|_| "Invalid boolean number".to_string())?;
        conn.execute(
            "UPDATE user SET priorizar_cesgranrio = ? WHERE id = ?",
            params![val, user_id]
        ).map_err(|e| e.to_string())?;
    } else if action == "limite_conceitos" {
        let val: i64 = value.parse().map_err(|_| "Invalid limit number".to_string())?;
        conn.execute(
            "UPDATE user SET limite_conceitos = ? WHERE id = ?",
            params![val, user_id]
        ).map_err(|e| e.to_string())?;
    } else if action == "excluir_duplicatas" {
        // Find duplicate flashcards (same clean question and answer)
        let mut stmt = conn.prepare("SELECT id, pergunta, resposta FROM flashcard").map_err(|e| e.to_string())?;
        
        let re_html = regex::Regex::new(r"<[^>]+>").unwrap();
        
        struct CleanCard {
            id: i64,
            key: (String, String),
        }
        
        let cards = stmt.query_map([], |row| {
            let id: i64 = row.get(0)?;
            let p: String = row.get(1)?;
            let r: String = row.get(2)?;
            
            let p_clean = re_html.replace_all(&p, "").trim().to_lowercase();
            let r_clean = re_html.replace_all(&r, "").trim().to_lowercase();
            Ok(CleanCard { id, key: (p_clean, r_clean) })
        }).map_err(|e| e.to_string())?.collect::<Result<Vec<CleanCard>>>().map_err(|e| e.to_string())?;

        let mut seen = HashMap::new();
        let mut to_delete = Vec::new();
        
        for c in cards {
            if seen.contains_key(&c.key) {
                to_delete.push(c.id);
            } else {
                seen.insert(c.key, c.id);
            }
        }
        
        for del_id in to_delete {
            conn.execute("DELETE FROM flashcard WHERE id = ?", [del_id]).ok();
        }
    } else if action == "limpar_malformados" {
        // Validate and delete malformed cards
        let mut stmt = conn.prepare("SELECT id, pergunta, resposta FROM flashcard").map_err(|e| e.to_string())?;
        let mut to_delete = Vec::new();
        
        let re_html = regex::Regex::new(r"<[^>]+>").unwrap();
        let re_ellipsis = regex::Regex::new(r#"(?i)^[^"]*"\s*\.\.\.\s*"\s*$"#).unwrap();

        let mut rows = stmt.query([]).map_err(|e| e.to_string())?;
        while let Some(row) = rows.next().map_err(|e| e.to_string())? {
            let id: i64 = row.get(0).map_err(|e| e.to_string())?;
            let p: String = row.get(1).map_err(|e| e.to_string())?;
            let r: String = row.get(2).map_err(|e| e.to_string())?;
            
            let p_clean = re_html.replace_all(&p, "").trim().to_string();
            let r_clean = re_html.replace_all(&r, "").trim().to_string();
            
            let mut valid = true;
            if p_clean.len() < 15 || r_clean.len() < 3 {
                valid = false;
            } else if re_ellipsis.is_match(&p_clean) {
                valid = false;
            } else if p_clean.ends_with("...\"") && p_clean.len() < 35 {
                valid = false;
            } else if p_clean.ends_with("...") && p_clean.len() < 30 {
                valid = false;
            }
            
            if !valid {
                to_delete.push(id);
            }
        }
        
        for del_id in to_delete {
            conn.execute("DELETE FROM flashcard WHERE id = ?", [del_id]).ok();
        }
    }

    Ok(())
}

pub fn db_create_concurso(user_id: i64, nome: &str, descricao: &str) -> Result<(), String> {
    let conn = get_conn().map_err(|e| e.to_string())?;
    
    // Check if exists for this user
    let exists: i64 = conn.query_row("SELECT COUNT(*) FROM concurso WHERE nome = ? AND usuario_id = ?", params![nome, user_id], |row| row.get(0))
        .map_err(|e| e.to_string())?;
    if exists > 0 {
        return Err("Já existe um concurso com este nome nos seus estudos.".to_string());
    }

    conn.execute(
        "INSERT INTO concurso (usuario_id, nome, descricao) VALUES (?, ?, ?)",
        params![user_id, nome, descricao]
    ).map_err(|e| e.to_string())?;
    
    let concurso_id = conn.last_insert_rowid();

    // Create Materia geral
    conn.execute(
        "INSERT INTO materia (concurso_id, nome) VALUES (?, 'Geral')",
        [concurso_id]
    ).map_err(|e| e.to_string())?;

    // Switch user to new concurso
    conn.execute(
        "UPDATE user SET active_concurso_id = ? WHERE id = ?",
        params![concurso_id, user_id]
    ).map_err(|e| e.to_string())?;

    Ok(())
}

pub fn db_delete_concurso(user_id: i64, concurso_id: i64) -> Result<(), String> {
    let conn = get_conn().map_err(|e| e.to_string())?;
    
    conn.execute("DELETE FROM concurso WHERE id = ? AND usuario_id = ?", params![concurso_id, user_id]).map_err(|e| e.to_string())?;
    
    // If active, fallback to first remaining concurso for this user
    let active_id: Option<i64> = conn.query_row(
        "SELECT active_concurso_id FROM user WHERE id = ?",
        [user_id],
        |row| row.get(0)
    ).ok();

    if active_id == Some(concurso_id) || active_id.is_none() {
        let remaining_id: Option<i64> = conn.query_row("SELECT id FROM concurso WHERE usuario_id = ? LIMIT 1", [user_id], |row| row.get(0)).ok();
        conn.execute("UPDATE user SET active_concurso_id = ? WHERE id = ?", params![remaining_id, user_id]).ok();
    }

    Ok(())
}

pub fn db_create_card(materia_id: i64, pergunta: &str, resposta: &str, assunto: &str, pdf_path: Option<&str>, pdf_page: Option<i64>, tipo: Option<&str>) -> Result<(), String> {
    let conn = get_conn().map_err(|e| e.to_string())?;
    let active_tipo = tipo.unwrap_or("questao");
    conn.execute(
        "INSERT INTO flashcard (materia_id, pergunta, resposta, assunto, pdf_path, pdf_page, tipo) VALUES (?, ?, ?, ?, ?, ?, ?)",
        params![materia_id, pergunta, resposta, assunto, pdf_path, pdf_page, active_tipo],
    ).map_err(|e| e.to_string())?;
    Ok(())
}

pub fn db_update_card(card_id: i64, materia_id: i64, pergunta: &str, resposta: &str, assunto: &str, pdf_path: Option<&str>, pdf_page: Option<i64>, tipo: Option<&str>) -> Result<(), String> {
    let conn = get_conn().map_err(|e| e.to_string())?;
    let active_tipo = tipo.unwrap_or("questao");
    conn.execute(
        "UPDATE flashcard SET materia_id = ?, pergunta = ?, resposta = ?, assunto = ?, pdf_path = ?, pdf_page = ?, tipo = ? WHERE id = ?",
        params![materia_id, pergunta, resposta, assunto, pdf_path, pdf_page, active_tipo, card_id],
    ).map_err(|e| e.to_string())?;
    Ok(())
}

pub fn db_delete_card(card_id: i64) -> Result<(), String> {
    let conn = get_conn().map_err(|e| e.to_string())?;
    conn.execute("DELETE FROM flashcard WHERE id = ?", [card_id]).map_err(|e| e.to_string())?;
    Ok(())
}

pub fn db_get_materias(concurso_id: i64) -> Result<Value, String> {
    let conn = get_conn().map_err(|e| e.to_string())?;
    let mut stmt = conn.prepare("SELECT id, nome FROM materia WHERE concurso_id = ?").map_err(|e| e.to_string())?;
    let materias = stmt.query_map([concurso_id], |row| {
        Ok(json!({
            "id": row.get::<_, i64>(0)?,
            "nome": row.get::<_, String>(1)?
        }))
    }).map_err(|e| e.to_string())?.collect::<Result<Vec<Value>>>().map_err(|e| e.to_string())?;
    Ok(json!(materias))
}

pub fn db_import_txt(user_id: i64, filename: &str, content: &str) -> Result<i64, String> {
    let conn = get_conn().map_err(|e| e.to_string())?;

    // Get active concurso
    let active_concurso_id: i64 = conn.query_row(
        "SELECT active_concurso_id FROM user WHERE id = ?",
        [user_id],
        |row| row.get(0)
    ).map_err(|e| e.to_string())?;

    let default_materia_id = classificar_materia(&conn, filename, &content[..std::cmp::min(content.len(), 2000)], active_concurso_id)
        .unwrap_or_else(|_| {
            conn.query_row("SELECT id FROM materia WHERE concurso_id = ? LIMIT 1", [active_concurso_id], |row| row.get(0)).unwrap_or(0)
        });

    if default_materia_id == 0 {
        return Err("Nenhuma matéria cadastrada neste concurso para realizar importação.".to_string());
    }

    let re_materia = regex::Regex::new(r"(?i)<b>Mat\u00e9ria:</b>\s*([^<|]+)").unwrap();
    let re_materia_bb = regex::Regex::new(r"(?i)<b>Mat\u00e9ria BB:</b>\s*([^<|]+)").unwrap();
    let re_html = regex::Regex::new(r"<[^>]+>").unwrap();
    let re_ellipsis = regex::Regex::new(r#"(?i)^[^"]*"\s*\.\.\.\s*"\s*$"#).unwrap();

    let lines = content.split('\n');
    let mut imported = 0;

    for line in lines {
        if line.trim().is_empty() {
            continue;
        }
        let parts: Vec<&str> = line.split('\t').collect();
        if parts.len() >= 2 {
            let front = parts[0].trim();
            let back = parts[1].trim();

            // Validate card
            let p_clean = re_html.replace_all(front, "").trim().to_string();
            let r_clean = re_html.replace_all(back, "").trim().to_string();

            if p_clean.len() < 15 || r_clean.len() < 3 {
                continue;
            }
            if re_ellipsis.is_match(&p_clean) {
                continue;
            }
            if p_clean.ends_with("...\"") && p_clean.len() < 35 {
                continue;
            }
            if p_clean.ends_with("...") && p_clean.len() < 30 {
                continue;
            }

            let mut materia_id = default_materia_id;
            let mut materia_name_opt = None;

            if let Some(caps) = re_materia.captures(front) {
                materia_name_opt = Some(caps.get(1).unwrap().as_str().trim().to_string());
            } else if let Some(caps) = re_materia_bb.captures(front) {
                materia_name_opt = Some(caps.get(1).unwrap().as_str().trim().to_string());
            }

            if let Some(materia_name) = materia_name_opt {
                let m_obj: Option<i64> = conn.query_row(
                    "SELECT id FROM materia WHERE concurso_id = ? AND nome LIKE ?",
                    params![active_concurso_id, format!("%{}%", materia_name)],
                    |row| row.get(0)
                ).ok();
                if let Some(mid) = m_obj {
                    materia_id = mid;
                }
            }

            let materia_nome: String = conn.query_row(
                "SELECT nome FROM materia WHERE id = ?",
                [materia_id],
                |row| row.get(0)
            ).unwrap_or_else(|_| "Geral".to_string());

            let assunto = determinar_assunto(front, back, filename, &materia_nome);
            let (clean_back, pdf_path, pdf_page) = extract_pdf_from_html(back);

            let p_lower = front.to_lowercase();
            let r_lower = clean_back.to_lowercase();
            
            let re_opt = regex::Regex::new(r"\b[a-e]\)").unwrap();
            let has_options = re_opt.is_match(&p_lower) 
                || p_lower.contains("<b>a)</b>") 
                || p_lower.contains("<b>b)</b>") 
                || p_lower.contains("a)") 
                || p_lower.contains("b)");
                
            let has_gabarito = r_lower.contains("gabarito") || p_lower.contains("gabarito");
            let has_true_false = p_lower.contains("(certo/errado)") || r_lower.contains("certo") || r_lower.contains("errado");
            
            let tipo = if has_options || has_gabarito || has_true_false {
                "questao"
            } else {
                "conceito"
            };

            conn.execute(
                "INSERT INTO flashcard (materia_id, pergunta, resposta, assunto, pdf_path, pdf_page, tipo) VALUES (?, ?, ?, ?, ?, ?, ?)",
                params![materia_id, front, clean_back, assunto, pdf_path, pdf_page, tipo]
            ).map_err(|e| e.to_string())?;

            imported += 1;
        }
    }

    Ok(imported)
}

pub fn db_import_pdf(
    user_id: i64,
    filename: &str,
    full_text: &str,
    banca_alvo: &str,
) -> Result<i64, String> {
    let conn = get_conn().map_err(|e| e.to_string())?;

    // Get active concurso
    let active_concurso_id: i64 = conn.query_row(
        "SELECT active_concurso_id FROM user WHERE id = ?",
        [user_id],
        |row| row.get(0)
    ).map_err(|e| e.to_string())?;

    let target_materia_id = classificar_materia(&conn, filename, &full_text[..std::cmp::min(full_text.len(), 5000)], active_concurso_id)
        .unwrap_or_else(|_| {
            conn.query_row("SELECT id FROM materia WHERE concurso_id = ? LIMIT 1", [active_concurso_id], |row| row.get(0)).unwrap_or(0)
        });

    if target_materia_id == 0 {
        return Err("Nenhuma matéria cadastrada neste concurso para realizar importação.".to_string());
    }

    let target_materia_nome: String = conn.query_row(
        "SELECT nome FROM materia WHERE id = ?",
        [target_materia_id],
        |row| row.get(0)
    ).unwrap_or_else(|_| "Geral".to_string());

    // Regex Question & Commentary Extractor
    let pattern = r"(?s)(\d+)\.\s+\(([^)]+)\)\s*(.*?)\s*(?:Coment\u00e1rio|Coment\u00e1rios|Comentarios):\s*(.*?)(?=\n\d+\.\s+\([^)]+\)|\Z)";
    let re = regex::Regex::new(pattern).unwrap();

    let mut generated_cards = Vec::new();
    
    let re_html = regex::Regex::new(r"<[^>]+>").unwrap();
    let re_ellipsis = regex::Regex::new(r#"(?i)^[^"]*"\s*\.\.\.\s*"\s*$"#).unwrap();

    for cap in re.captures_iter(full_text) {
        let metadata = cap.get(2).unwrap().as_str().trim();
        let question = cap.get(3).unwrap().as_str().trim();
        let commentary = cap.get(4).unwrap().as_str().trim();

        if !banca_alvo.is_empty() && !banca_alvo.eq_ignore_ascii_case("todas") {
            if !metadata.to_lowercase().contains(&banca_alvo.to_lowercase()) {
                continue;
            }
        }

        let front = format!("<b>Origem:</b> Importado via PDF | <b>Banca/Ano:</b> {}<br><br>{}", metadata, question);
        let back = commentary.to_string();
        generated_cards.push((front, back));
    }

    // Fallback: Definition Heuristic Extractor removed to prevent low-quality "Disserte" cards.

    let mut saved = 0;
    // limit fallback to max 50 cards per import just like app.py
    for (front, back) in generated_cards.into_iter().take(50) {
        let p_clean = re_html.replace_all(&front, "").trim().to_string();
        let r_clean = re_html.replace_all(&back, "").trim().to_string();

        if p_clean.len() < 15 || r_clean.len() < 3 {
            continue;
        }
        if re_ellipsis.is_match(&p_clean) {
            continue;
        }
        if p_clean.ends_with("...\"") && p_clean.len() < 35 {
            continue;
        }
        if p_clean.ends_with("...") && p_clean.len() < 30 {
            continue;
        }

        let assunto = determinar_assunto(&front, &back, filename, &target_materia_nome);
        let base_path = "H:\\Meu Drive\\Pedro - CDSID\\Banco do Brasil";
        let resolved_pdf_path = find_pdf_relative_path(base_path, filename).unwrap_or_else(|| filename.to_string());

        let p_lower = front.to_lowercase();
        let r_lower = back.to_lowercase();
        
        let re_opt = regex::Regex::new(r"\b[a-e]\)").unwrap();
        let has_options = re_opt.is_match(&p_lower) 
            || p_lower.contains("<b>a)</b>") 
            || p_lower.contains("<b>b)</b>") 
            || p_lower.contains("a)") 
            || p_lower.contains("b)");
            
        let has_gabarito = r_lower.contains("gabarito") || p_lower.contains("gabarito");
        let has_true_false = p_lower.contains("(certo/errado)") || r_lower.contains("certo") || r_lower.contains("errado");
        
        let tipo = if has_options || has_gabarito || has_true_false {
            "questao"
        } else {
            "conceito"
        };

        conn.execute(
            "INSERT INTO flashcard (materia_id, pergunta, resposta, assunto, pdf_path, pdf_page, tipo) VALUES (?, ?, ?, ?, ?, ?, ?)",
            params![target_materia_id, front, back, assunto, resolved_pdf_path, 1, tipo]
        ).map_err(|e| e.to_string())?;

        saved += 1;
    }

    Ok(saved)
}

pub fn classificar_materia(
    conn: &rusqlite::Connection,
    filename: &str,
    file_content_sample: &str,
    active_concurso_id: i64,
) -> Result<i64> {
    let mut stmt = conn.prepare("SELECT id, nome FROM materia WHERE concurso_id = ?")?;
    let materias = stmt.query_map([active_concurso_id], |row| {
        Ok((row.get::<_, i64>(0)?, row.get::<_, String>(1)?))
    })?.collect::<Result<Vec<(i64, String)>>>()?;
    
    if materias.is_empty() {
        return Err(rusqlite::Error::QueryReturnedNoRows);
    }
    
    let filename_lower = filename.to_lowercase();
    let content_lower = file_content_sample.to_lowercase();
    
    let keywords_mapping = [
        ("portugues", vec!["portugues", "ortografia", "preposicao", "conjuncao", "morfologia", "pronome", "verbal", "verbos", "sintaxe", "oracao", "periodo", "pontuacao", "concordancia", "regencia", "compreensao", "redacao", "resumo"]),
        ("matematica", vec!["matemática financeira", "juros simples", "juros compostos", "amortização", "tabela price", "tabela sac", "fluxo de caixa", "desconto simples", "desconto composto", "taxa nominal", "taxa efetiva", "taxa proporcional", "taxa equivalente", "rendas uniformes", "anuidade"]),
        ("informatica", vec!["informatica", "computadores", "internet", "intranet", "navegador", "buscador", "correio eletronico", "email", "antimalware", "firewall", "virus", "worm", "word", "excel", "powerpoint", "redes sociais", "ead", "sistemas de apoio", "decisao", "mineracao", "banco de dados", "dados"]),
        ("vendas", vec!["vendas", "negociacao", "marketing", "mix", "swot", "cliente", "atendimento", "consumidor", "cdc", "ouvidoria", "nps", "esg", "sustentabilidade", "qualidade", "organizacional", "servicos", "pcd"]),
        ("bancarios", vec!["cmn", "bacen", "sfn", "copom", "selic", "politica monetaria", "cambio", "produtos bancarios", "capitalizacao", "previdencia", "consórcio", "seguros", "garantias", "leniencia", "anticorrupcao", "lac", "lavagem de dinheiro", "coaf", "sigilo bancario", "lgpd", "etica", "autorregulacao", "prsac", "sarb"]),
        ("atendimento", vec!["atendimento", "cliente", "bancario", "ouvidoria", "cdc", "consumidor"]),
        ("tecnologia", vec!["tecnologia", "ti", "informacao", "desenvolvimento", "programacao", "banco de dados", "seguranca"]),
        ("atualidades", vec!["atualidades", "mercado financeiro", "shadow banking", "bancos", "era digital", "sistemas de pagamentos", "pagamento", "pix", "open finance", "fintechs", "moedas digitais", "blockchain", "criptoativos", "criptomoedas"]),
    ];
    
    let mut best_materia_id = materias[0].0;
    let mut highest_score = 0;
    
    for (materia_id, nome) in &materias {
        let mut score = 0;
        let mat_name_norm = nome.to_lowercase();
        
        if filename_lower.contains(&mat_name_norm) {
            score += 150; // Boosted filename matching score for higher accuracy
        }
        if content_lower.contains(&mat_name_norm) {
            score += 20;
        }
        
        let mut matched_key = None;
        if mat_name_norm.contains("portug") {
            matched_key = Some("portugues");
        } else if mat_name_norm.contains("matemat") {
            matched_key = Some("matematica");
        } else if mat_name_norm.contains("inform") {
            matched_key = Some("informatica");
        } else if mat_name_norm.contains("venda") || mat_name_norm.contains("negoc") {
            matched_key = Some("vendas");
        } else if mat_name_norm.contains("bancari") {
            matched_key = Some("bancarios");
        } else if mat_name_norm.contains("atend") {
            matched_key = Some("atendimento");
        } else if mat_name_norm.contains("tecnolog") || mat_name_norm.contains("ti") {
            matched_key = Some("tecnologia");
        } else if mat_name_norm.contains("atualidade") {
            matched_key = Some("atualidades");
        }
        
        if let Some(key) = matched_key {
            if let Some(kw_list) = keywords_mapping.iter().find(|(k, _)| k == &key).map(|(_, list)| list) {
                for kw in kw_list {
                    if filename_lower.contains(kw) {
                        score += 30;
                    }
                    let sample_limit = std::cmp::min(content_lower.len(), 2000);
                    if content_lower[..sample_limit].contains(kw) {
                        score += 2;
                    }
                }
            }
        }
        
        if score > highest_score {
            highest_score = score;
            best_materia_id = *materia_id;
        }
    }
    
    Ok(best_materia_id)
}

pub fn determinar_assunto(
    pergunta: &str,
    resposta: &str,
    filename: &str,
    materia_nome: &str,
) -> String {
    let re_cap = regex::Regex::new(r"(?i)Cap[íi]tulo-Assunto[^>]*>\s*([^<|]+)").unwrap();
    if let Some(caps) = re_cap.captures(pergunta) {
        let res = caps.get(1).unwrap().as_str().trim();
        let re_pipe = regex::Regex::new(r"\s*\|\s*$").unwrap();
        return re_pipe.replace(res, "").to_string();
    }
    
    let re_orig = regex::Regex::new(r"(?i)Origem:</b>\s*([^<|]+)").unwrap();
    let mut orig = String::new();
    if let Some(caps) = re_orig.captures(pergunta) {
        orig = caps.get(1).unwrap().as_str().trim().to_string();
    } else if !filename.is_empty() {
        orig = filename.to_string();
    }
    
    if !orig.is_empty() {
        let re_pdf = regex::Regex::new(r"(?i)\.pdf.*$").unwrap();
        orig = re_pdf.replace(&orig, "").to_string();
        let re_txt = regex::Regex::new(r"(?i)\.txt.*$").unwrap();
        orig = re_txt.replace(&orig, "").to_string();
        let re_suffix = regex::Regex::new(r"(?i)\s*\((Conceito|Fato Relevante|Revisão|Lista|Conceito Relevante)\).*$").unwrap();
        orig = re_suffix.replace(&orig, "").to_string();
        let re_aula = regex::Regex::new(r"(?i)^Aula\s+\d+(\.\d+)?\s*-\s*").unwrap();
        orig = re_aula.replace(&orig, "").to_string();
        let re_aula2 = regex::Regex::new(r"(?i)^Aula\s+\d+(\.\d+)?\s*").unwrap();
        orig = re_aula2.replace(&orig, "").to_string();
        let re_prefix = regex::Regex::new(r"^\d+_[A-Za-z]+_").unwrap();
        orig = re_prefix.replace(&orig, "").to_string();
        orig = orig.trim().replace('_', " ");
        
        let orig_lower = orig.to_lowercase();
        if orig.is_empty() || vec!["00", "01", "02", "03", "04", "05", "06", "07", "08", "09", "10"].contains(&orig_lower.as_str()) {
            let combined = format!("{} {}", pergunta.to_lowercase(), resposta.to_lowercase());
            if combined.contains("defesa") || combined.contains("consumidor") || combined.contains("cdc") {
                return "Código de Defesa do Consumidor".to_string();
            }
            if combined.contains("deficiência") || combined.contains("pcd") {
                return "Estatuto da Pessoa com Deficiência".to_string();
            }
            return format!("Geral - {}", materia_nome);
        }
        
        if orig_lower == "lac" {
            return "Lei Anticorrupção".to_string();
        }
        if orig_lower == "lgpd" {
            return "LGPD".to_string();
        }
        
        let mut c = orig.chars();
        match c.next() {
            None => String::new(),
            Some(f) => f.to_uppercase().collect::<String>() + c.as_str(),
        }
    } else {
        "Geral".to_string()
    }
}

pub fn db_get_materia_weights(user_id: i64, concurso_id: i64) -> Result<Value, String> {
    let conn = get_conn().map_err(|e| e.to_string())?;
    
    let materias_list = conn.prepare("SELECT id, nome FROM materia WHERE concurso_id = ?").map_err(|e| e.to_string())?
        .query_map([concurso_id], |row| Ok((row.get::<_, i64>(0)?, row.get::<_, String>(1)?))).map_err(|e| e.to_string())?
        .collect::<Result<Vec<(i64, String)>, rusqlite::Error>>().map_err(|e| e.to_string())?;
        
    let weights_count: i64 = conn.query_row(
        "SELECT COUNT(*) FROM pesos_materia_diarios WHERE usuario_id = ? AND materia_id IN (
            SELECT id FROM materia WHERE concurso_id = ?
         )",
        params![user_id, concurso_id],
        |row| row.get(0)
    ).unwrap_or(0);

    if weights_count == 0 && !materias_list.is_empty() {
        let default_weight = 1.0 / (materias_list.len() as f64);
        for (mat_id, _) in &materias_list {
            let _ = conn.execute(
                "INSERT OR IGNORE INTO pesos_materia_diarios (usuario_id, materia_id, peso) VALUES (?, ?, ?)",
                params![user_id, mat_id, default_weight],
            );
        }
    }

    let mut stmt = conn.prepare(
        "SELECT m.id, m.nome, COALESCE(p.peso, 0.0)
         FROM materia m
         LEFT JOIN pesos_materia_diarios p ON m.id = p.materia_id AND p.usuario_id = ?
         WHERE m.concurso_id = ?"
    ).map_err(|e| e.to_string())?;
    
    let weights = stmt.query_map(params![user_id, concurso_id], |row| {
        Ok(json!({
            "materia_id": row.get::<_, i64>(0)?,
            "materia_nome": row.get::<_, String>(1)?,
            "peso": row.get::<_, f64>(2)?
        }))
    }).map_err(|e| e.to_string())?.collect::<Result<Vec<Value>>>().map_err(|e| e.to_string())?;
    
    Ok(json!(weights))
}

pub fn db_save_materia_weights(user_id: i64, weights: Value) -> Result<(), String> {
    let mut conn = get_conn().map_err(|e| e.to_string())?;
    let tx = conn.transaction().map_err(|e| e.to_string())?;
    
    if let Some(arr) = weights.as_array() {
        for item in arr {
            let materia_id = item["materia_id"].as_i64().ok_or("materia_id inválido")?;
            let peso = item["peso"].as_f64().ok_or("peso inválido")?;
            tx.execute(
                "INSERT INTO pesos_materia_diarios (usuario_id, materia_id, peso)
                 VALUES (?, ?, ?)
                 ON CONFLICT(usuario_id, materia_id) DO UPDATE SET peso = EXCLUDED.peso",
                params![user_id, materia_id, peso],
            ).map_err(|e| e.to_string())?;
        }
    } else {
        return Err("Pesos inválidos".to_string());
    }
    
    tx.commit().map_err(|e| e.to_string())?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_login_error() {
        let res = db_login("pedrogouveia001", "wrong_password");
        assert!(res.is_err());
        assert_eq!(res.unwrap_err(), "Credenciais inválidas.");
    }

    #[test]
    fn test_password_hashing() {
        let password = "my_secure_password";
        let hash = hash_password(password);
        assert!(check_password(&hash, password));
        assert!(!check_password(&hash, "wrong_password"));
    }
}

