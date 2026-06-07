#![allow(non_snake_case)]
mod db;
mod sync;

use serde_json::{json, Value};

#[tauri::command]
fn login(username: String, password: String) -> Result<Value, String> {
    db::db_login(&username, &password)
}

#[tauri::command]
fn register(username: String, email: String, password: String) -> Result<Value, String> {
    db::db_register(&username, &email, &password)
}

#[tauri::command]
fn get_dashboard(userId: i64) -> Result<Value, String> {
    db::db_get_dashboard(userId)
}

#[tauri::command]
fn switch_concurso(userId: i64, concursoId: i64) -> Result<(), String> {
    db::db_switch_concurso(userId, concursoId)
}

#[tauri::command]
fn get_next_card(userId: i64, concursoId: i64, cardType: Option<String>) -> Result<Value, String> {
    db::db_get_next_card(userId, concursoId, cardType.as_deref())
}

#[tauri::command]
fn submit_review(userId: i64, cardId: i64, score: i64, responseTime: f64, tipoErro: Option<String>) -> Result<Value, String> {
    db::db_submit_review(userId, cardId, score, responseTime, tipoErro)
}

#[tauri::command]
fn get_baralho(userId: i64, concursoId: i64, materiaId: Option<i64>, assunto: String, page: i64) -> Result<Value, String> {
    db::db_get_baralho(userId, concursoId, materiaId, &assunto, page)
}

#[tauri::command]
fn get_stats(userId: i64, concursoId: i64, dateFrom: Option<String>, dateTo: Option<String>) -> Result<Value, String> {
    db::db_get_stats(userId, concursoId, dateFrom.as_deref(), dateTo.as_deref())
}

#[tauri::command]
fn get_topic_cards(concursoId: i64, assunto: String) -> Result<Value, String> {
    db::db_get_topic_cards(concursoId, &assunto)
}

#[tauri::command]
fn create_card(materiaId: i64, pergunta: String, resposta: String, assunto: String, pdfPath: Option<String>, pdfPage: Option<i64>, tipo: Option<String>) -> Result<(), String> {
    let path_ref = pdfPath.as_deref().filter(|s| !s.trim().is_empty());
    db::db_create_card(materiaId, &pergunta, &resposta, &assunto, path_ref, pdfPage, tipo.as_deref())
}

#[tauri::command]
fn update_card(cardId: i64, materiaId: i64, pergunta: String, resposta: String, assunto: String, pdfPath: Option<String>, pdfPage: Option<i64>, tipo: Option<String>) -> Result<(), String> {
    let path_ref = pdfPath.as_deref().filter(|s| !s.trim().is_empty());
    db::db_update_card(cardId, materiaId, &pergunta, &resposta, &assunto, path_ref, pdfPage, tipo.as_deref())
}

#[tauri::command]
fn delete_card(cardId: i64) -> Result<(), String> {
    db::db_delete_card(cardId)
}

#[tauri::command]
fn get_materias(concursoId: i64) -> Result<Value, String> {
    db::db_get_materias(concursoId)
}

#[tauri::command]
fn get_materia_weights(userId: i64, concursoId: i64) -> Result<Value, String> {
    db::db_get_materia_weights(userId, concursoId)
}

#[tauri::command]
fn save_materia_weights(userId: i64, weights: Value) -> Result<(), String> {
    db::db_save_materia_weights(userId, weights)
}

#[tauri::command]
fn save_settings(userId: i64, action: String, value: String) -> Result<(), String> {
    db::db_save_settings(userId, &action, &value)
}

#[tauri::command]
fn add_extra_limit(userId: i64, extraLimit: i64) -> Result<(), String> {
    db::db_add_extra_limit(userId, extraLimit)
}

#[tauri::command]
fn create_concurso(userId: i64, nome: String, descricao: String) -> Result<(), String> {
    db::db_create_concurso(userId, &nome, &descricao)
}

#[tauri::command]
fn delete_concurso(userId: i64, concursoId: i64) -> Result<(), String> {
    db::db_delete_concurso(userId, concursoId)
}

#[tauri::command]
fn import_txt(userId: i64, filename: String, content: String) -> Result<i64, String> {
    db::db_import_txt(userId, &filename, &content)
}

#[tauri::command]
fn import_pdf(userId: i64, filename: String, textContent: String, bancaAlvo: String) -> Result<i64, String> {
    db::db_import_pdf(userId, &filename, &textContent, &bancaAlvo)
}

#[tauri::command]
fn open_pdf(filename: String, page: i64) -> Result<(), String> {
    let base_path = "H:\\Meu Drive\\Pedro - CDSID\\Banco do Brasil";
    let absolute_path = format!("{}\\{}", base_path, filename);
    let absolute_path = absolute_path.replace("/", "\\");
    let file_url = format!("file:///{}#page={}", absolute_path.replace("\\", "/"), page);
    
    std::process::Command::new("cmd")
        .args(&["/c", "start", "", &file_url])
        .spawn()
        .map_err(|e| format!("Failed to open PDF: {}", e))?;
        
    Ok(())
}

#[tauri::command]
fn validate_feynman_explanation(userId: i64, assunto: String, explanation: String) -> Result<Value, String> {
    db::db_validate_feynman_explanation(userId, &assunto, &explanation)
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    // Se estiver rodando na nuvem (Render/Linux) ou se receber a flag --server
    let is_server_only = std::env::var("DATABASE_SYNC_URL").is_ok() 
        || std::env::args().any(|arg| arg == "--server");

    if is_server_only {
        println!("[Server Mode] Iniciando em modo exclusivo de servidor...");
        
        match db::get_conn() {
            Ok(conn) => {
                if let Err(e) = db::init_db(&conn) {
                    println!("[Server Mode] Erro ao iniciar banco de dados: {}", e);
                }
            }
            Err(e) => {
                println!("[Server Mode] Falha ao abrir conexão de banco: {}", e);
            }
        }

        if let Err(e) = download_db_from_cloud() {
            println!("[Server Mode] Erro no download inicial: {}", e);
        }

        run_http_server_blocking();
        return;
    }

    // Start background HTTP server for mobile access
    start_http_server();

    tauri::Builder::default()
        .setup(|app| {
            // 1. Set desktop indicator
            std::env::set_var("CEREBRUM_DESKTOP", "1");

            // 2. Perform database startup synchronization (pull updates from Google Drive if newer)
            println!("[Tauri] Performing startup database synchronization...");
            if let Err(e) = sync::sync_down() {
                println!("[Sync] Startup sync down failed: {}", e);
            }

            // 3. Initialize local SQLite Database and run schema migrations/seeding
            println!("[Tauri] Initializing local database schema...");
            match db::get_conn() {
                Ok(conn) => {
                    if let Err(e) = db::init_db(&conn) {
                        println!("[DB] Database schema initialization failed: {}", e);
                    } else {
                        println!("[DB] Database successfully initialized and migrated.");
                    }
                }
                Err(e) => {
                    println!("[DB] Failed to open database connection: {}", e);
                }
            }

            // Load logger plugin for debug builds
            if cfg!(debug_assertions) {
                app.handle().plugin(
                    tauri_plugin_log::Builder::default()
                        .level(log::LevelFilter::Info)
                        .build(),
                )?;
            }
            app.handle().plugin(tauri_plugin_shell::init())?;

            Ok(())
        })
        .on_window_event(|_window, event| {
            if let tauri::WindowEvent::CloseRequested { .. } = event {
                println!("[Tauri] Close requested. Performing shutdown database synchronization...");
                if let Err(e) = sync::sync_up() {
                    println!("[Sync] Shutdown sync up failed: {}", e);
                } else {
                    println!("[Sync] Shutdown sync up completed successfully.");
                }
            }
        })
        .invoke_handler(tauri::generate_handler![
            login,
            register,
            get_dashboard,
            switch_concurso,
            get_next_card,
            submit_review,
            get_baralho,
            get_stats,
            get_topic_cards,
            create_card,
            update_card,
            delete_card,
            get_materias,
            get_materia_weights,
            save_materia_weights,
            save_settings,
            create_concurso,
            delete_concurso,
            import_txt,
            import_pdf,
            open_pdf,
            add_extra_limit,
            validate_feynman_explanation
        ])
        .run(tauri::generate_context!())
        .expect("error while running tauri application");
}

fn download_db_from_cloud() -> Result<(), String> {
    let url = match std::env::var("DATABASE_SYNC_URL") {
        Ok(val) => val,
        Err(_) => {
            println!("[Cloud Sync] DATABASE_SYNC_URL não configurada. Pulando download.");
            return Ok(());
        }
    };
    let token = match std::env::var("DATABASE_SYNC_TOKEN") {
        Ok(val) => val,
        Err(_) => {
            println!("[Cloud Sync] DATABASE_SYNC_TOKEN não configurada. Pulando download.");
            return Ok(());
        }
    };
        
    let local_path = sync::get_local_db_path();
    
    println!("[Cloud Sync] Baixando banco de dados do Supabase Storage...");
    let response = ureq::get(&url)
        .set("Authorization", &format!("Bearer {}", token))
        .set("apikey", &token)
        .call();
        
    match response {
        Ok(res) => {
            if res.status() == 200 {
                let mut reader = res.into_reader();
                let mut buffer = Vec::new();
                reader.read_to_end(&mut buffer).map_err(|e| e.to_string())?;
                
                if let Some(parent) = local_path.parent() {
                    std::fs::create_dir_all(parent).ok();
                }
                
                std::fs::write(&local_path, buffer).map_err(|e| e.to_string())?;
                println!("[Cloud Sync] Banco de dados baixado e salvo com sucesso.");
                Ok(())
            } else {
                Err(format!("Erro HTTP: {}", res.status()))
            }
        }
        Err(ureq::Error::Status(404, _)) => {
            println!("[Cloud Sync] Nenhum banco encontrado na nuvem (404). Iniciando com banco local.");
            Ok(())
        }
        Err(e) => Err(format!("Requisição HTTP falhou: {}", e))
    }
}

fn upload_db_to_cloud() -> Result<(), String> {
    let url = match std::env::var("DATABASE_SYNC_URL") {
        Ok(val) => val,
        Err(_) => return Ok(()),
    };
    let token = match std::env::var("DATABASE_SYNC_TOKEN") {
        Ok(val) => val,
        Err(_) => return Ok(()),
    };
        
    let local_path = sync::get_local_db_path();
    if !local_path.exists() {
        return Err("Arquivo de banco local não encontrado".to_string());
    }
    
    let file_bytes = std::fs::read(&local_path).map_err(|e| e.to_string())?;
    
    println!("[Cloud Sync] Enviando banco de dados para o Supabase Storage...");
    let response = ureq::post(&url)
        .set("Authorization", &format!("Bearer {}", token))
        .set("apikey", &token)
        .set("x-upsert", "true")
        .set("Content-Type", "application/octet-stream")
        .send_bytes(&file_bytes);
        
    match response {
        Ok(res) => {
            if res.status() == 200 {
                println!("[Cloud Sync] Banco de dados atualizado na nuvem com sucesso.");
                Ok(())
            } else {
                Err(format!("Erro ao subir banco: {}", res.status()))
            }
        }
        Err(e) => Err(format!("Requisição de upload falhou: {}", e))
    }
}

fn trigger_async_upload() {
    std::thread::spawn(|| {
        if let Err(e) = upload_db_to_cloud() {
            println!("[Cloud Sync] Erro no upload em segundo plano: {}", e);
        }
    });
}

fn run_http_server_blocking() {
    let port = std::env::var("PORT").unwrap_or_else(|_| "8080".to_string());
    let addr = format!("0.0.0.0:{}", port);
    let server = match tiny_http::Server::http(&addr) {
        Ok(s) => s,
        Err(e) => {
            println!("[HTTP Server] Failed to start server on {}: {}", addr, e);
            return;
        }
    };
    println!("[HTTP Server] Server listening on http://{}", addr);

    for mut request in server.incoming_requests() {
        let method = request.method().clone();
        let url = request.url().to_string();

        if url == "/api/invoke" && method == tiny_http::Method::Post {
            let mut content = String::new();
            if let Err(e) = request.as_reader().read_to_string(&mut content) {
                let response = tiny_http::Response::from_string(format!("Error reading body: {}", e))
                    .with_status_code(500);
                let _ = request.respond(response);
                continue;
            }

            let parsed: Value = match serde_json::from_str(&content) {
                Ok(val) => val,
                Err(e) => {
                    let response = tiny_http::Response::from_string(format!("Invalid JSON: {}", e))
                        .with_status_code(400);
                    let _ = request.respond(response);
                    continue;
                }
            };

            let cmd = parsed["cmd"].as_str().unwrap_or("");
            let args = parsed["args"].clone();

            let result = handle_http_invoke(cmd, args);

            let response_json = match result {
                Ok(val) => json!({ "result": val }),
                Err(err) => json!({ "error": err }),
            };

            let response_str = response_json.to_string();
            let response = tiny_http::Response::from_string(response_str)
                .with_header(tiny_http::Header::from_bytes(&b"Content-Type"[..], &b"application/json; charset=utf-8"[..]).unwrap())
                .with_header(tiny_http::Header::from_bytes(&b"Access-Control-Allow-Origin"[..], &b"*"[..]).unwrap());
            let _ = request.respond(response);
        } else if method == tiny_http::Method::Get {
            let file_path = if url == "/" || url.is_empty() {
                "/index.html".to_string()
            } else {
                url.clone()
            };

            let clean_file_path = file_path.split('?').next().unwrap_or(&file_path);

            let exe_path = std::env::current_exe().unwrap_or_default();
            let exe_dir = exe_path.parent().unwrap_or(std::path::Path::new(""));
            let dist_dir = exe_dir.join("Cerebrum_IA").join("dist");
            
            let target_path = dist_dir.join(clean_file_path.trim_start_matches('/'));

            if target_path.exists() && target_path.is_file() {
                if let Ok(content) = std::fs::read(&target_path) {
                    let mime = match target_path.extension().and_then(|s| s.to_str()) {
                        Some("html") => "text/html; charset=utf-8",
                        Some("css") => "text/css; charset=utf-8",
                        Some("js") => "application/javascript; charset=utf-8",
                        Some("png") => "image/png",
                        Some("jpg") | Some("jpeg") => "image/jpeg",
                        Some("gif") => "image/gif",
                        Some("svg") => "image/svg+xml",
                        Some("ico") => "image/x-icon",
                        _ => "application/octet-stream",
                    };

                    let response = tiny_http::Response::from_data(content)
                        .with_header(tiny_http::Header::from_bytes(&b"Content-Type"[..], mime.as_bytes()).unwrap())
                        .with_header(tiny_http::Header::from_bytes(&b"Access-Control-Allow-Origin"[..], &b"*"[..]).unwrap());
                    let _ = request.respond(response);
                } else {
                    let response = tiny_http::Response::from_string("Error reading file")
                        .with_status_code(500);
                    let _ = request.respond(response);
                }
            } else {
                let response = tiny_http::Response::from_string("File Not Found")
                    .with_status_code(404);
                let _ = request.respond(response);
            }
        } else if method == tiny_http::Method::Options {
            let response = tiny_http::Response::empty(200)
                .with_header(tiny_http::Header::from_bytes(&b"Access-Control-Allow-Origin"[..], &b"*"[..]).unwrap())
                .with_header(tiny_http::Header::from_bytes(&b"Access-Control-Allow-Methods"[..], &b"POST, GET, OPTIONS"[..]).unwrap())
                .with_header(tiny_http::Header::from_bytes(&b"Access-Control-Allow-Headers"[..], &b"Content-Type"[..]).unwrap());
            let _ = request.respond(response);
        } else {
            let response = tiny_http::Response::from_string("Method Not Allowed")
                .with_status_code(405);
            let _ = request.respond(response);
        }
    }
}

fn start_http_server() {
    // Tenta fazer o download do banco de dados na nuvem se configurado
    if let Err(e) = download_db_from_cloud() {
        println!("[HTTP Server] Erro ao baixar banco de dados da nuvem: {}", e);
    }

    std::thread::spawn(move || {
        run_http_server_blocking();
    });
}

fn handle_http_invoke(cmd: &str, args: Value) -> Result<Value, String> {
    let is_write = matches!(cmd, "submit_review" | "create_card" | "update_card" | "delete_card" | "save_settings" | "save_materia_weights" | "create_concurso" | "delete_concurso" | "import_txt" | "import_pdf" | "add_extra_limit" | "validate_feynman_explanation" | "switch_concurso");

    let result = match cmd {
        "login" => {
            let username = args["username"].as_str().ok_or("Parâmetro 'username' ausente ou inválido.")?;
            let password = args["password"].as_str().ok_or("Parâmetro 'password' ausente ou inválido.")?;
            db::db_login(username, password)
        }
        "register" => {
            let username = args["username"].as_str().ok_or("Parâmetro 'username' ausente.")?;
            let email = args["email"].as_str().ok_or("Parâmetro 'email' ausente.")?;
            let password = args["password"].as_str().ok_or("Parâmetro 'password' ausente.")?;
            db::db_register(username, email, password)
        }
        "get_dashboard" => {
            let user_id = args["userId"].as_i64().ok_or("Parâmetro 'userId' ausente.")?;
            db::db_get_dashboard(user_id)
        }
        "switch_concurso" => {
            let user_id = args["userId"].as_i64().ok_or("Parâmetro 'userId' ausente.")?;
            let concurso_id = args["concursoId"].as_i64().ok_or("Parâmetro 'concursoId' ausente.")?;
            db::db_switch_concurso(user_id, concurso_id).map(|_| json!(null))
        }
        "get_next_card" => {
            let user_id = args["userId"].as_i64().ok_or("Parâmetro 'userId' ausente.")?;
            let concurso_id = args["concursoId"].as_i64().ok_or("Parâmetro 'concursoId' ausente.")?;
            let card_type = args["cardType"].as_str();
            db::db_get_next_card(user_id, concurso_id, card_type)
        }
        "submit_review" => {
            let user_id = args["userId"].as_i64().ok_or("Parâmetro 'userId' ausente.")?;
            let card_id = args["cardId"].as_i64().ok_or("Parâmetro 'cardId' ausente.")?;
            let score = args["score"].as_i64().ok_or("Parâmetro 'score' ausente.")?;
            let response_time = args["responseTime"].as_f64().ok_or("Parâmetro 'responseTime' ausente.")?;
            let tipo_erro = args["tipoErro"].as_str().map(|s| s.to_string());
            db::db_submit_review(user_id, card_id, score, response_time, tipo_erro)
        }
        "get_baralho" => {
            let user_id = args["userId"].as_i64().ok_or("Parâmetro 'userId' ausente.")?;
            let concurso_id = args["concursoId"].as_i64().ok_or("Parâmetro 'concursoId' ausente.")?;
            let materia_id = args["materiaId"].as_i64();
            let assunto = args["assunto"].as_str().unwrap_or("");
            let page = args["page"].as_i64().unwrap_or(1);
            db::db_get_baralho(user_id, concurso_id, materia_id, assunto, page)
        }
        "get_stats" => {
            let user_id = args["userId"].as_i64().ok_or("Parâmetro 'userId' ausente.")?;
            let concurso_id = args["concursoId"].as_i64().ok_or("Parâmetro 'concursoId' ausente.")?;
            let date_from = args["dateFrom"].as_str();
            let date_to = args["dateTo"].as_str();
            db::db_get_stats(user_id, concurso_id, date_from, date_to)
        }
        "get_topic_cards" => {
            let concurso_id = args["concursoId"].as_i64().ok_or("Parâmetro 'concursoId' ausente.")?;
            let assunto = args["assunto"].as_str().unwrap_or("");
            db::db_get_topic_cards(concurso_id, assunto)
        }
        "create_card" => {
            let materia_id = args["materiaId"].as_i64().ok_or("Parâmetro 'materiaId' ausente.")?;
            let pergunta = args["pergunta"].as_str().ok_or("Parâmetro 'pergunta' ausente.")?;
            let resposta = args["resposta"].as_str().ok_or("Parâmetro 'resposta' ausente.")?;
            let assunto = args["assunto"].as_str().unwrap_or("");
            let pdf_path = args["pdfPath"].as_str().filter(|s| !s.trim().is_empty()).map(|s| s.to_string());
            let pdf_page = args["pdfPage"].as_i64();
            let tipo = args["tipo"].as_str().map(|s| s.to_string());
            db::db_create_card(materia_id, pergunta, resposta, assunto, pdf_path.as_deref(), pdf_page, tipo.as_deref()).map(|_| json!(null))
        }
        "update_card" => {
            let card_id = args["cardId"].as_i64().ok_or("Parâmetro 'cardId' ausente.")?;
            let materia_id = args["materiaId"].as_i64().ok_or("Parâmetro 'materiaId' ausente.")?;
            let pergunta = args["pergunta"].as_str().ok_or("Parâmetro 'pergunta' ausente.")?;
            let resposta = args["resposta"].as_str().ok_or("Parâmetro 'resposta' ausente.")?;
            let assunto = args["assunto"].as_str().unwrap_or("");
            let pdf_path = args["pdfPath"].as_str().filter(|s| !s.trim().is_empty()).map(|s| s.to_string());
            let pdf_page = args["pdfPage"].as_i64();
            let tipo = args["tipo"].as_str().map(|s| s.to_string());
            db::db_update_card(card_id, materia_id, pergunta, resposta, assunto, pdf_path.as_deref(), pdf_page, tipo.as_deref()).map(|_| json!(null))
        }
        "delete_card" => {
            let card_id = args["cardId"].as_i64().ok_or("Parâmetro 'cardId' ausente.")?;
            db::db_delete_card(card_id).map(|_| json!(null))
        }
        "get_materias" => {
            let concurso_id = args["concursoId"].as_i64().ok_or("Parâmetro 'concursoId' ausente.")?;
            db::db_get_materias(concurso_id)
        }
        "save_settings" => {
            let user_id = args["userId"].as_i64().ok_or("Parâmetro 'userId' ausente.")?;
            let action = args["action"].as_str().ok_or("Parâmetro 'action' ausente.")?;
            let value = args["value"].as_str().ok_or("Parâmetro 'value' ausente.")?;
            db::db_save_settings(user_id, action, value).map(|_| json!(null))
        }
        "add_extra_limit" => {
            let user_id = args["userId"].as_i64().ok_or("Parâmetro 'userId' ausente.")?;
            let extra_limit = args["extraLimit"].as_i64().ok_or("Parâmetro 'extraLimit' ausente.")?;
            db::db_add_extra_limit(user_id, extra_limit).map(|_| json!(null))
        }
        "create_concurso" => {
            let user_id = args["userId"].as_i64().ok_or("Parâmetro 'userId' ausente.")?;
            let nome = args["nome"].as_str().ok_or("Parâmetro 'nome' ausente.")?;
            let descricao = args["descricao"].as_str().ok_or("Parâmetro 'descricao' ausente.")?;
            db::db_create_concurso(user_id, nome, descricao).map(|_| json!(null))
        }
        "delete_concurso" => {
            let user_id = args["userId"].as_i64().ok_or("Parâmetro 'userId' ausente.")?;
            let concurso_id = args["concursoId"].as_i64().ok_or("Parâmetro 'concursoId' ausente.")?;
            db::db_delete_concurso(user_id, concurso_id).map(|_| json!(null))
        }
        "import_txt" => {
            let user_id = args["userId"].as_i64().ok_or("Parâmetro 'userId' ausente.")?;
            let filename = args["filename"].as_str().ok_or("Parâmetro 'filename' ausente.")?;
            let content = args["content"].as_str().ok_or("Parâmetro 'content' ausente.")?;
            db::db_import_txt(user_id, filename, content).map(|id| json!(id))
        }
        "import_pdf" => {
            let user_id = args["userId"].as_i64().ok_or("Parâmetro 'userId' ausente.")?;
            let filename = args["filename"].as_str().ok_or("Parâmetro 'filename' ausente.")?;
            let text_content = args["textContent"].as_str().ok_or("Parâmetro 'textContent' ausente.")?;
            let banca_alvo = args["bancaAlvo"].as_str().ok_or("Parâmetro 'bancaAlvo' ausente.")?;
            db::db_import_pdf(user_id, filename, text_content, banca_alvo).map(|id| json!(id))
        }
        "open_pdf" => {
            let filename = args["filename"].as_str().ok_or("Parâmetro 'filename' ausente.")?.to_string();
            let page = args["page"].as_i64().ok_or("Parâmetro 'page' ausente.")?;
            open_pdf(filename, page).map(|_| json!(null))
        }
        "validate_feynman_explanation" => {
            let user_id = args["userId"].as_i64().ok_or("Parâmetro 'userId' ausente.")?;
            let assunto = args["assunto"].as_str().ok_or("Parâmetro 'assunto' ausente.")?;
            let explanation = args["explanation"].as_str().ok_or("Parâmetro 'explanation' ausente.")?;
            db::db_validate_feynman_explanation(user_id, assunto, explanation)
        }
        "get_materia_weights" => {
            let user_id = args["userId"].as_i64().ok_or("Parâmetro 'userId' ausente.")?;
            let concurso_id = args["concursoId"].as_i64().ok_or("Parâmetro 'concursoId' ausente.")?;
            db::db_get_materia_weights(user_id, concurso_id)
        }
        "save_materia_weights" => {
            let user_id = args["userId"].as_i64().ok_or("Parâmetro 'userId' ausente.")?;
            let weights = args["weights"].clone();
            db::db_save_materia_weights(user_id, weights).map(|_| json!(null))
        }
        _ => Err(format!("Comando desconhecido: {}", cmd)),
    };

    if result.is_ok() && is_write {
        trigger_async_upload();
    }

    result
}
