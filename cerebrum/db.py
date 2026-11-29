"""Camada SQLite do Cerebrum-IA (compatível com o schema existente + FSRS oficial + RAG FTS5)."""

from __future__ import annotations

import hashlib
import os
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from cerebrum.fsrs_engine import preview_intervals, review_card_fsrs

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = PROJECT_ROOT / "src-tauri" / "spaced_repetition.db"


def get_db_path() -> Path:
    env_path = os.environ.get("CEREBRUM_DB_PATH")
    if env_path:
        return Path(env_path)
    return DEFAULT_DB_PATH


def get_conn() -> sqlite3.Connection:
    db_path = get_db_path()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), timeout=10.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    return conn


def _now_str() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")


def _today_start_str() -> str:
    return datetime.now().strftime("%Y-%m-%d 00:00:00")


def _hash_password(password: str) -> str:
    return hashlib.sha256(f"cerebrum_local::{password}".encode("utf-8")).hexdigest()


def init_db() -> None:
    with get_conn() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS user (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username VARCHAR(80) UNIQUE NOT NULL,
                email VARCHAR(120) UNIQUE NOT NULL,
                password_hash VARCHAR(128) NOT NULL,
                active_concurso_id INTEGER,
                limite_diario INTEGER DEFAULT 30,
                tema VARCHAR(10) DEFAULT 'dark',
                limite_conceitos INTEGER DEFAULT 20
            );

            CREATE TABLE IF NOT EXISTS concurso (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nome VARCHAR(120) NOT NULL,
                descricao TEXT DEFAULT ''
            );

            CREATE TABLE IF NOT EXISTS materia (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                concurso_id INTEGER NOT NULL,
                nome VARCHAR(120) NOT NULL,
                peso REAL DEFAULT 1.0,
                FOREIGN KEY(concurso_id) REFERENCES concurso(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS flashcard (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                materia_id INTEGER NOT NULL,
                pergunta TEXT NOT NULL,
                resposta TEXT NOT NULL,
                assunto VARCHAR(200) DEFAULT '',
                pdf_path TEXT,
                pdf_page INTEGER,
                tipo VARCHAR(30) DEFAULT 'questao',
                banca VARCHAR(80) DEFAULT '',
                content_hash VARCHAR(64),
                FOREIGN KEY(materia_id) REFERENCES materia(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS progresso_card (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                usuario_id INTEGER NOT NULL,
                flashcard_id INTEGER NOT NULL,
                intervalo INTEGER DEFAULT 0,
                e_factor REAL DEFAULT 2.5,
                repeticoes INTEGER DEFAULT 0,
                proxima_revisao DATETIME DEFAULT CURRENT_TIMESTAMP,
                estado VARCHAR(20) DEFAULT 'novo',
                stability REAL DEFAULT 0.0,
                difficulty REAL DEFAULT 0.0,
                retencao_alvo REAL DEFAULT 0.90,
                fsrs_state_json TEXT,
                FOREIGN KEY(usuario_id) REFERENCES user(id) ON DELETE CASCADE,
                FOREIGN KEY(flashcard_id) REFERENCES flashcard(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS historico_revisao (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                usuario_id INTEGER NOT NULL,
                flashcard_id INTEGER NOT NULL,
                nota_selecionada INTEGER NOT NULL,
                data_resposta DATETIME DEFAULT CURRENT_TIMESTAMP,
                tempo_resposta_segundos REAL NOT NULL,
                tipo_erro VARCHAR(100),
                FOREIGN KEY(usuario_id) REFERENCES user(id) ON DELETE CASCADE,
                FOREIGN KEY(flashcard_id) REFERENCES flashcard(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS pesos_materia_diarios (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                usuario_id INTEGER NOT NULL,
                materia_id INTEGER NOT NULL,
                peso REAL DEFAULT 1.0,
                FOREIGN KEY(usuario_id) REFERENCES user(id) ON DELETE CASCADE,
                FOREIGN KEY(materia_id) REFERENCES materia(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS caderno_erros (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                usuario_id INTEGER NOT NULL,
                flashcard_id INTEGER,
                materia VARCHAR(120) DEFAULT '',
                assunto VARCHAR(200) DEFAULT '',
                resumo_erro TEXT NOT NULL,
                ponto_chave TEXT DEFAULT '',
                pdf_path TEXT,
                pdf_page INTEGER,
                ocorrencias INTEGER DEFAULT 1,
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(usuario_id) REFERENCES user(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS rag_documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                file_path TEXT UNIQUE NOT NULL,
                filename TEXT NOT NULL,
                cursinho VARCHAR(40) DEFAULT '',
                concurso_tag VARCHAR(80) DEFAULT '',
                disciplina VARCHAR(120) DEFAULT '',
                videoaula_url TEXT DEFAULT '',
                data_pdf VARCHAR(32) DEFAULT '',
                total_pages INTEGER DEFAULT 0,
                indexed_at DATETIME DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS rag_chunks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                document_id INTEGER NOT NULL,
                page INTEGER NOT NULL,
                chunk_index INTEGER NOT NULL,
                disciplina VARCHAR(120) DEFAULT '',
                assunto VARCHAR(200) DEFAULT '',
                concurso_tag VARCHAR(80) DEFAULT '',
                cursinho VARCHAR(40) DEFAULT '',
                content TEXT NOT NULL,
                FOREIGN KEY(document_id) REFERENCES rag_documents(id) ON DELETE CASCADE
            );

            CREATE VIRTUAL TABLE IF NOT EXISTS rag_chunks_fts USING fts5(
                content,
                disciplina,
                assunto,
                concurso_tag,
                content='rag_chunks',
                content_rowid='id',
                tokenize='unicode61 remove_diacritics 2'
            );

            CREATE TRIGGER IF NOT EXISTS rag_chunks_ai AFTER INSERT ON rag_chunks BEGIN
                INSERT INTO rag_chunks_fts(rowid, content, disciplina, assunto, concurso_tag)
                VALUES (new.id, new.content, new.disciplina, new.assunto, new.concurso_tag);
            END;

            CREATE TRIGGER IF NOT EXISTS rag_chunks_ad AFTER DELETE ON rag_chunks BEGIN
                INSERT INTO rag_chunks_fts(rag_chunks_fts, rowid, content, disciplina, assunto, concurso_tag)
                VALUES ('delete', old.id, old.content, old.disciplina, old.assunto, old.concurso_tag);
            END;
            """
        )

        # Migrações seguras em bancos legados
        migrations = [
            "ALTER TABLE user ADD COLUMN limite_extra_hoje INTEGER DEFAULT 0",
            "ALTER TABLE user ADD COLUMN data_limite_extra_reset VARCHAR(20) DEFAULT ''",
            "ALTER TABLE user ADD COLUMN retencao_alvo REAL DEFAULT 0.90",
            "ALTER TABLE user ADD COLUMN limite_conceitos INTEGER DEFAULT 20",
            "ALTER TABLE user ADD COLUMN tema VARCHAR(10) DEFAULT 'dark'",
            "ALTER TABLE materia ADD COLUMN peso REAL DEFAULT 1.0",
            "ALTER TABLE flashcard ADD COLUMN tipo VARCHAR(30) DEFAULT 'questao'",
            "ALTER TABLE flashcard ADD COLUMN pdf_path TEXT",
            "ALTER TABLE flashcard ADD COLUMN pdf_page INTEGER",
            "ALTER TABLE flashcard ADD COLUMN banca VARCHAR(80) DEFAULT ''",
            "ALTER TABLE flashcard ADD COLUMN content_hash VARCHAR(64)",
            "ALTER TABLE progresso_card ADD COLUMN stability REAL DEFAULT 0.0",
            "ALTER TABLE progresso_card ADD COLUMN difficulty REAL DEFAULT 0.0",
            "ALTER TABLE progresso_card ADD COLUMN retencao_alvo REAL DEFAULT 0.90",
            "ALTER TABLE progresso_card ADD COLUMN fsrs_state_json TEXT",
            "ALTER TABLE historico_revisao ADD COLUMN tipo_erro VARCHAR(100)",
            "ALTER TABLE rag_documents ADD COLUMN file_mtime REAL DEFAULT 0",
        ]
        for stmt in migrations:
            try:
                conn.execute(stmt)
            except sqlite3.OperationalError:
                pass


# ---------------------------------------------------------------------------
# Auth & User
# ---------------------------------------------------------------------------

def _user_row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
    keys = row.keys()
    return {
        "id": row["id"],
        "username": row["username"],
        "email": row["email"],
        "active_concurso_id": row["active_concurso_id"],
        "limite_diario": (row["limite_diario"] if "limite_diario" in keys and row["limite_diario"] else 30),
        "limite_conceitos": (row["limite_conceitos"] if "limite_conceitos" in keys and row["limite_conceitos"] else 20),
        "tema": (row["tema"] if "tema" in keys and row["tema"] else "dark"),
        "retencao_alvo": (row["retencao_alvo"] if "retencao_alvo" in keys and row["retencao_alvo"] else 0.90),
    }


def db_get_or_create_local_user() -> dict[str, Any]:
    """Retorna o usuário local único (sem login), criando-o na primeira execução."""
    with get_conn() as conn:
        user = conn.execute("SELECT * FROM user ORDER BY id LIMIT 1").fetchone()
        if user:
            if not user["active_concurso_id"]:
                row_c = conn.execute("SELECT id FROM concurso ORDER BY id LIMIT 1").fetchone()
                if row_c:
                    conn.execute("UPDATE user SET active_concurso_id = ? WHERE id = ?", (row_c["id"], user["id"]))
                    user = conn.execute("SELECT * FROM user WHERE id = ?", (user["id"],)).fetchone()
            return _user_row_to_dict(user)
    return db_register("local", "local@cerebrum.ia", "local")


def db_list_rag_docs() -> list[dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT d.id, d.filename, d.file_path, d.cursinho, d.concurso_tag, d.disciplina,
                   d.total_pages, d.indexed_at, COUNT(c.id) AS chunks
            FROM rag_documents d
            LEFT JOIN rag_chunks c ON c.document_id = d.id
            GROUP BY d.id
            ORDER BY d.indexed_at DESC
            """
        ).fetchall()
        return [dict(r) for r in rows]


def db_upsert_caderno_erro(
    user_id: int,
    resumo_erro: str,
    ponto_chave: str,
    materia: str = "",
    assunto: str = "",
    flashcard_id: int | None = None,
    pdf_path: str | None = None,
    pdf_page: int | None = None,
) -> int:
    now_s = _now_str()
    resumo_clean = re.sub(r"\s+", " ", resumo_erro).strip()[:160]
    chave_clean = re.sub(r"\s+", " ", ponto_chave).strip()[:240]
    with get_conn() as conn:
        existing = None
        if flashcard_id:
            existing = conn.execute(
                "SELECT id, ocorrencias FROM caderno_erros WHERE usuario_id = ? AND flashcard_id = ?",
                (user_id, flashcard_id),
            ).fetchone()
        if existing:
            conn.execute(
                """
                UPDATE caderno_erros
                SET ponto_chave = ?, pdf_path = COALESCE(?, pdf_path), pdf_page = COALESCE(?, pdf_page),
                    ocorrencias = ?, updated_at = ?
                WHERE id = ?
                """,
                (chave_clean, pdf_path, pdf_page, int(existing["ocorrencias"]) + 1, now_s, existing["id"]),
            )
            return int(existing["id"])
        cur = conn.execute(
            """
            INSERT INTO caderno_erros
                (usuario_id, flashcard_id, materia, assunto, resumo_erro, ponto_chave, pdf_path, pdf_page, ocorrencias, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1, ?)
            """,
            (user_id, flashcard_id, materia, assunto, resumo_clean, chave_clean, pdf_path, pdf_page, now_s),
        )
        return int(cur.lastrowid)


def db_get_caderno_erros(user_id: int, materia: str = "") -> list[dict[str, Any]]:
    with get_conn() as conn:
        if materia.strip():
            rows = conn.execute(
                """
                SELECT * FROM caderno_erros
                WHERE usuario_id = ? AND materia = ?
                ORDER BY ocorrencias DESC, updated_at DESC
                """,
                (user_id, materia.strip()),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT * FROM caderno_erros
                WHERE usuario_id = ?
                ORDER BY ocorrencias DESC, updated_at DESC
                """,
                (user_id,),
            ).fetchall()
        return [dict(r) for r in rows]


def db_delete_caderno_erro(entry_id: int) -> None:
    with get_conn() as conn:
        conn.execute("DELETE FROM caderno_erros WHERE id = ?", (entry_id,))


def db_find_pdf_for_topic(materia: str, assunto: str) -> dict[str, Any] | None:
    """Localiza o PDF indexado no RAG mais compatível com a disciplina e o assunto."""
    with get_conn() as conn:
        # 1) Match exato ou parcial pelo nome do assunto
        row = conn.execute(
            """
            SELECT file_path, filename, disciplina, cursinho, total_pages
            FROM rag_documents
            WHERE filename LIKE ? OR file_path LIKE ?
            ORDER BY CASE WHEN disciplina LIKE ? THEN 0 ELSE 1 END, id ASC
            LIMIT 1
            """,
            (f"%{assunto}%", f"%{assunto}%", f"%{materia}%"),
        ).fetchone()
        if row:
            return dict(row)
        # 2) Fallback por disciplina
        row2 = conn.execute(
            """
            SELECT file_path, filename, disciplina, cursinho, total_pages
            FROM rag_documents
            WHERE disciplina LIKE ?
            ORDER BY filename ASC
            LIMIT 1
            """,
            (f"%{materia}%",),
        ).fetchone()
        return dict(row2) if row2 else None


def db_get_edital_coverage(user_id: int, concurso_id: int) -> dict[str, Any]:
    """Retorna cobertura completa do edital por disciplina e assunto (estudo 100% por questões)."""
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT m.id AS materia_id,
                   m.nome AS materia,
                   COALESCE(NULLIF(f.assunto, ''), m.nome) AS assunto,
                   COUNT(DISTINCT f.id) AS total_questoes,
                   COUNT(DISTINCT p.flashcard_id) AS iniciadas,
                   COUNT(hr.id) AS total_respostas,
                   SUM(CASE WHEN hr.nota_selecionada >= 6 THEN 1 ELSE 0 END) AS acertos
            FROM flashcard f
            JOIN materia m ON m.id = f.materia_id
            LEFT JOIN progresso_card p ON p.flashcard_id = f.id AND p.usuario_id = ?
            LEFT JOIN historico_revisao hr ON hr.flashcard_id = f.id AND hr.usuario_id = ?
            WHERE m.concurso_id = ?
            GROUP BY m.id, m.nome, COALESCE(NULLIF(f.assunto, ''), m.nome)
            ORDER BY m.nome ASC, assunto ASC
            """,
            (user_id, user_id, concurso_id),
        ).fetchall()

    assuntos = []
    iniciados = 0
    dominados = 0
    criticos = 0
    for r in rows:
        tot_resp = int(r["total_respostas"] or 0)
        acertos = int(r["acertos"] or 0)
        taxa = round((acertos / tot_resp) * 100, 1) if tot_resp else None
        if int(r["iniciadas"] or 0) == 0:
            status = "nao_iniciado"
        elif taxa is not None and taxa >= 80.0:
            status = "dominado"
            dominados += 1
            iniciados += 1
        elif taxa is not None and taxa < 60.0:
            status = "critico"
            criticos += 1
            iniciados += 1
        else:
            status = "em_evolucao"
            iniciados += 1

        assuntos.append(
            {
                "materia_id": r["materia_id"],
                "materia": r["materia"],
                "assunto": r["assunto"],
                "total_questoes": int(r["total_questoes"]),
                "iniciadas": int(r["iniciadas"] or 0),
                "total_respostas": tot_resp,
                "acertos": acertos,
                "erros": tot_resp - acertos,
                "taxa_acerto": taxa,
                "status": status,
            }
        )

    total_assuntos = len(assuntos)
    return {
        "total_assuntos": total_assuntos,
        "iniciados": iniciados,
        "nao_iniciados": total_assuntos - iniciados,
        "dominados": dominados,
        "criticos": criticos,
        "cobertura_pct": round((iniciados / total_assuntos) * 100, 1) if total_assuntos else 0.0,
        "assuntos": assuntos,
    }


def db_register(username: str, email: str, password: str) -> dict[str, Any]:
    with get_conn() as conn:
        pw_hash = _hash_password(password)
        cur = conn.execute(
            "INSERT INTO user (username, email, password_hash) VALUES (?, ?, ?)",
            (username.strip(), email.strip(), pw_hash),
        )
        user_id = cur.lastrowid
        # Garante um concurso inicial unificado para Bancários (Caixa + BB + BNB)
        row_c = conn.execute("SELECT id FROM concurso ORDER BY id LIMIT 1").fetchone()
        if row_c is None:
            cur_c = conn.execute(
                "INSERT INTO concurso (nome, descricao) VALUES (?, ?)",
                ("Bancários (Caixa + BB + BNB)", "Estudo unificado para Agente Comercial Caixa, BB e BNB"),
            )
            concurso_id = cur_c.lastrowid
            for mat in (
                "Conhecimentos Bancários",
                "Língua Portuguesa",
                "Matemática Financeira",
                "Informática",
                "Vendas e Negociação",
                "Atualidades do Mercado Financeiro",
            ):
                conn.execute("INSERT INTO materia (concurso_id, nome, peso) VALUES (?, ?, 1.0)", (concurso_id, mat))
        else:
            concurso_id = row_c["id"]
        conn.execute("UPDATE user SET active_concurso_id = ? WHERE id = ?", (concurso_id, user_id))
        user = conn.execute("SELECT * FROM user WHERE id = ?", (user_id,)).fetchone()
        return _user_row_to_dict(user)


def db_login(username: str, password: str) -> dict[str, Any]:
    with get_conn() as conn:
        user = conn.execute(
            "SELECT * FROM user WHERE username = ? OR email = ?",
            (username.strip(), username.strip()),
        ).fetchone()
        if user is None:
            raise ValueError("Usuário não encontrado.")
        # Aceita hash sha256 novo ou login local simplificado se for banco legado com scrypt
        stored = user["password_hash"] or ""
        if stored.startswith("$scrypt$") or stored == _hash_password(password):
            return _user_row_to_dict(user)
        raise ValueError("Senha inválida.")


# ---------------------------------------------------------------------------
# Concursos & Matérias
# ---------------------------------------------------------------------------

def db_create_concurso(user_id: int, nome: str, descricao: str) -> None:
    with get_conn() as conn:
        cur = conn.execute("INSERT INTO concurso (nome, descricao) VALUES (?, ?)", (nome.strip(), descricao.strip()))
        conn.execute("UPDATE user SET active_concurso_id = ? WHERE id = ?", (cur.lastrowid, user_id))


def db_delete_concurso(user_id: int, concurso_id: int) -> None:
    with get_conn() as conn:
        conn.execute("DELETE FROM concurso WHERE id = ?", (concurso_id,))
        row = conn.execute("SELECT id FROM concurso ORDER BY id LIMIT 1").fetchone()
        conn.execute(
            "UPDATE user SET active_concurso_id = ? WHERE id = ?",
            (row["id"] if row else None, user_id),
        )


def db_switch_concurso(user_id: int, concurso_id: int) -> None:
    with get_conn() as conn:
        conn.execute("UPDATE user SET active_concurso_id = ? WHERE id = ?", (concurso_id, user_id))


def db_get_materias(concurso_id: int) -> list[dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT id, nome, COALESCE(peso, 1.0) AS peso FROM materia WHERE concurso_id = ? ORDER BY nome",
            (concurso_id,),
        ).fetchall()
        return [dict(r) for r in rows]


def db_get_materia_weights(user_id: int, concurso_id: int) -> list[dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT m.id, m.nome, COALESCE(p.peso, m.peso, 1.0) AS peso
            FROM materia m
            LEFT JOIN pesos_materia_diarios p ON p.materia_id = m.id AND p.usuario_id = ?
            WHERE m.concurso_id = ?
            ORDER BY m.nome
            """,
            (user_id, concurso_id),
        ).fetchall()
        return [dict(r) for r in rows]


def db_save_materia_weights(user_id: int, weights: dict[str, float] | list[dict[str, Any]]) -> None:
    with get_conn() as conn:
        items = weights.items() if isinstance(weights, dict) else [(w["materia_id"], w["peso"]) for w in weights]
        for mat_id, peso in items:
            conn.execute(
                "DELETE FROM pesos_materia_diarios WHERE usuario_id = ? AND materia_id = ?",
                (user_id, int(mat_id)),
            )
            conn.execute(
                "INSERT INTO pesos_materia_diarios (usuario_id, materia_id, peso) VALUES (?, ?, ?)",
                (user_id, int(mat_id), float(peso)),
            )


# ---------------------------------------------------------------------------
# Dashboard, Fila FSRS e Revisão
# ---------------------------------------------------------------------------

def db_get_dashboard(user_id: int) -> dict[str, Any]:
    with get_conn() as conn:
        user = conn.execute("SELECT * FROM user WHERE id = ?", (user_id,)).fetchone()
        if not user:
            raise ValueError("Usuário não encontrado.")
        concursos = [dict(r) for r in conn.execute("SELECT id, nome, descricao FROM concurso ORDER BY id").fetchall()]
        concurso_id = user["active_concurso_id"] or (concursos[0]["id"] if concursos else None)

        today_start = _today_start_str()
        now_s = _now_str()
        revisoes_hoje = 0
        pendentes = 0
        total_cards = 0
        materias_resumo: list[dict[str, Any]] = []

        if concurso_id:
            revisoes_hoje = conn.execute(
                """
                SELECT COUNT(*) FROM historico_revisao hr
                JOIN flashcard f ON f.id = hr.flashcard_id
                JOIN materia m ON m.id = f.materia_id
                WHERE hr.usuario_id = ? AND hr.data_resposta >= ? AND m.concurso_id = ?
                """,
                (user_id, today_start, concurso_id),
            ).fetchone()[0]

            total_cards = conn.execute(
                """
                SELECT COUNT(*) FROM flashcard f
                JOIN materia m ON m.id = f.materia_id
                WHERE m.concurso_id = ?
                """,
                (concurso_id,),
            ).fetchone()[0]

            pendentes = conn.execute(
                """
                SELECT COUNT(*) FROM progresso_card p
                JOIN flashcard f ON f.id = p.flashcard_id
                JOIN materia m ON m.id = f.materia_id
                WHERE p.usuario_id = ? AND m.concurso_id = ? AND p.proxima_revisao <= ?
                """,
                (user_id, concurso_id, now_s),
            ).fetchone()[0]

            rows = conn.execute(
                """
                SELECT m.id, m.nome,
                       COUNT(f.id) AS total_cards,
                       SUM(CASE WHEN p.proxima_revisao <= ? THEN 1 ELSE 0 END) AS devidos
                FROM materia m
                LEFT JOIN flashcard f ON f.materia_id = m.id
                LEFT JOIN progresso_card p ON p.flashcard_id = f.id AND p.usuario_id = ?
                WHERE m.concurso_id = ?
                GROUP BY m.id, m.nome
                ORDER BY m.nome
                """,
                (now_s, user_id, concurso_id),
            ).fetchall()
            materias_resumo = [dict(r) for r in rows]

        return {
            "user": _user_row_to_dict(user),
            "concursos": concursos,
            "active_concurso_id": concurso_id,
            "revisoes_hoje": revisoes_hoje,
            "limite_diario": (user["limite_diario"] or 30) + (user["limite_extra_hoje"] or 0),
            "pendentes": pendentes,
            "total_cards": total_cards,
            "materias": materias_resumo,
        }


def db_get_next_card(
    user_id: int,
    concurso_id: int,
    card_type: str | None = None,
    materia_id: int | None = None,
    assunto: str | None = None,
) -> dict[str, Any]:
    with get_conn() as conn:
        user = conn.execute("SELECT * FROM user WHERE id = ?", (user_id,)).fetchone()
        if not user:
            raise ValueError("Usuário não encontrado.")

        active_type = "conceito" if card_type == "conceito" else "questao"
        limite_base = (user["limite_conceitos"] or 20) if active_type == "conceito" else (user["limite_diario"] or 30)
        limite_total = limite_base + (0 if active_type == "conceito" else (user["limite_extra_hoje"] or 0))
        retencao_alvo = float(user["retencao_alvo"] or 0.90)

        today_start = _today_start_str()
        revisoes_hoje = conn.execute(
            """
            SELECT COUNT(*) FROM historico_revisao hr
            JOIN flashcard f ON f.id = hr.flashcard_id
            JOIN materia m ON m.id = f.materia_id
            WHERE hr.usuario_id = ? AND hr.data_resposta >= ? AND m.concurso_id = ?
              AND COALESCE(f.tipo, 'questao') = ?
            """,
            (user_id, today_start, concurso_id, active_type),
        ).fetchone()[0]

        if revisoes_hoje >= limite_total and not assunto:
            return {
                "limit_reached": True,
                "limite_diario": limite_total,
                "revisoes_hoje": revisoes_hoje,
                "card_type": active_type,
            }

        now_s = _now_str()
        extra_where = ""
        extra_params: list[Any] = []
        if materia_id:
            extra_where += " AND f.materia_id = ?"
            extra_params.append(materia_id)
        if assunto:
            extra_where += " AND f.assunto = ?"
            extra_params.append(assunto)

        # 1) Prioridade máxima: cards vencidos (FSRS due <= agora)
        due_row = conn.execute(
            f"""
            SELECT f.id, f.materia_id, m.nome AS materia_nome, f.pergunta, f.resposta,
                   COALESCE(f.assunto, '') AS assunto, f.pdf_path, f.pdf_page,
                   COALESCE(f.tipo, 'questao') AS tipo,
                   p.fsrs_state_json, p.repeticoes, p.intervalo, p.stability, p.difficulty, p.estado
            FROM progresso_card p
            JOIN flashcard f ON f.id = p.flashcard_id
            JOIN materia m ON m.id = f.materia_id
            WHERE p.usuario_id = ? AND m.concurso_id = ?
              AND COALESCE(f.tipo, 'questao') = ?
              AND p.proxima_revisao <= ?{extra_where}
            ORDER BY p.proxima_revisao ASC
            LIMIT 1
            """,
            [user_id, concurso_id, active_type, now_s, *extra_params],
        ).fetchone()

        # 2) Se não houver vencidos: intercala matérias e prioriza assuntos menos vistos (cobertura do edital)
        if due_row is None:
            due_row = conn.execute(
                f"""
                SELECT f.id, f.materia_id, m.nome AS materia_nome, f.pergunta, f.resposta,
                       COALESCE(f.assunto, '') AS assunto, f.pdf_path, f.pdf_page,
                       COALESCE(f.tipo, 'questao') AS tipo,
                       NULL AS fsrs_state_json, 0 AS repeticoes, 0 AS intervalo,
                       0.0 AS stability, 0.0 AS difficulty, 'novo' AS estado
                FROM flashcard f
                JOIN materia m ON m.id = f.materia_id
                LEFT JOIN pesos_materia_diarios pm ON pm.materia_id = m.id AND pm.usuario_id = ?
                LEFT JOIN (
                    SELECT f2.materia_id AS mid, COUNT(*) AS rev_hoje
                    FROM historico_revisao hr2
                    JOIN flashcard f2 ON f2.id = hr2.flashcard_id
                    WHERE hr2.usuario_id = ? AND hr2.data_resposta >= ?
                    GROUP BY f2.materia_id
                ) h ON h.mid = m.id
                LEFT JOIN (
                    SELECT f3.materia_id AS mid, COALESCE(f3.assunto, '') AS ass, COUNT(*) AS vistos_assunto
                    FROM progresso_card p3
                    JOIN flashcard f3 ON f3.id = p3.flashcard_id
                    WHERE p3.usuario_id = ?
                    GROUP BY f3.materia_id, COALESCE(f3.assunto, '')
                ) a ON a.mid = f.materia_id AND a.ass = COALESCE(f.assunto, '')
                WHERE m.concurso_id = ?
                  AND COALESCE(f.tipo, 'questao') = ?
                  AND f.id NOT IN (SELECT flashcard_id FROM progresso_card WHERE usuario_id = ?){extra_where}
                ORDER BY (CAST(COALESCE(h.rev_hoje, 0) AS REAL) / MAX(0.1, COALESCE(pm.peso, m.peso, 1.0))) ASC,
                         COALESCE(a.vistos_assunto, 0) ASC,
                         f.id ASC
                LIMIT 1
                """,
                [user_id, user_id, today_start, user_id, concurso_id, active_type, user_id, *extra_params],
            ).fetchone()

        if due_row is None:
            return {"no_cards": True, "revisoes_hoje": revisoes_hoje, "limite_diario": limite_total}

        previews = preview_intervals(due_row["fsrs_state_json"], desired_retention=retencao_alvo)
        return {
            "id": due_row["id"],
            "materia_id": due_row["materia_id"],
            "materia_nome": due_row["materia_nome"],
            "pergunta": due_row["pergunta"],
            "resposta": due_row["resposta"],
            "assunto": due_row["assunto"],
            "pdf_path": due_row["pdf_path"],
            "pdf_page": due_row["pdf_page"],
            "tipo": due_row["tipo"],
            "estado": due_row["estado"],
            "revisoes_hoje": revisoes_hoje,
            "limite_diario": limite_total,
            "interval_previews": previews,
        }


def db_submit_review(
    user_id: int,
    card_id: int,
    score: int,
    tempo_resposta: float,
    tipo_erro: str | None = None,
) -> dict[str, Any]:
    with get_conn() as conn:
        user = conn.execute("SELECT COALESCE(retencao_alvo, 0.90) AS r FROM user WHERE id = ?", (user_id,)).fetchone()
        retencao_alvo = float(user["r"]) if user else 0.90

        now_s = _now_str()
        conn.execute(
            """
            INSERT INTO historico_revisao
                (usuario_id, flashcard_id, nota_selecionada, data_resposta, tempo_resposta_segundos, tipo_erro)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (user_id, card_id, score, now_s, tempo_resposta, tipo_erro),
        )

        prog = conn.execute(
            """
            SELECT id, repeticoes, fsrs_state_json
            FROM progresso_card
            WHERE usuario_id = ? AND flashcard_id = ?
            ORDER BY id DESC LIMIT 1
            """,
            (user_id, card_id),
        ).fetchone()

        reps_prev = int(prog["repeticoes"]) if prog else 0
        fsrs_state_prev = prog["fsrs_state_json"] if prog else None

        res = review_card_fsrs(fsrs_state_prev, score=score, desired_retention=retencao_alvo)
        novas_rep = 0 if res["rating"] == "Again" else reps_prev + 1

        if prog:
            conn.execute(
                """
                UPDATE progresso_card
                SET repeticoes = ?, intervalo = ?, stability = ?, difficulty = ?,
                    proxima_revisao = ?, estado = ?, retencao_alvo = ?, fsrs_state_json = ?
                WHERE id = ?
                """,
                (
                    novas_rep,
                    res["intervalo"],
                    res["stability"],
                    res["difficulty"],
                    res["due_str"],
                    res["estado"],
                    retencao_alvo,
                    res["fsrs_state_json"],
                    prog["id"],
                ),
            )
        else:
            conn.execute(
                """
                INSERT INTO progresso_card
                    (usuario_id, flashcard_id, repeticoes, intervalo, stability, difficulty,
                     proxima_revisao, estado, retencao_alvo, fsrs_state_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    user_id,
                    card_id,
                    novas_rep,
                    res["intervalo"],
                    res["stability"],
                    res["difficulty"],
                    res["due_str"],
                    res["estado"],
                    retencao_alvo,
                    res["fsrs_state_json"],
                ),
            )

        return {
            "success": True,
            "rating": res["rating"],
            "novo_intervalo": res["intervalo"],
            "novo_stability": res["stability"],
            "novo_difficulty": res["difficulty"],
            "proxima_revisao": res["due"].strftime("%Y-%m-%d %H:%M:%S"),
        }


# ---------------------------------------------------------------------------
# Baralho, CRUD de Cards, Estatísticas, Settings e Importação
# ---------------------------------------------------------------------------

def db_get_baralho(
    user_id: int,
    concurso_id: int,
    materia_id: int | None = None,
    assunto: str = "",
    page: int = 1,
    page_size: int = 25,
) -> dict[str, Any]:
    with get_conn() as conn:
        where = ["m.concurso_id = ?"]
        params: list[Any] = [concurso_id]
        if materia_id:
            where.append("f.materia_id = ?")
            params.append(materia_id)
        if assunto.strip():
            where.append("(f.assunto LIKE ? OR f.pergunta LIKE ?)")
            like = f"%{assunto.strip()}%"
            params.extend([like, like])

        where_sql = " AND ".join(where)
        total = conn.execute(
            f"SELECT COUNT(*) FROM flashcard f JOIN materia m ON m.id = f.materia_id WHERE {where_sql}",
            params,
        ).fetchone()[0]

        offset = max(0, (page - 1) * page_size)
        rows = conn.execute(
            f"""
            SELECT f.id, f.materia_id, m.nome AS materia_nome, f.pergunta, f.resposta,
                   f.assunto, f.pdf_path, f.pdf_page, COALESCE(f.tipo, 'questao') AS tipo,
                   COALESCE(p.estado, 'novo') AS estado, p.proxima_revisao
            FROM flashcard f
            JOIN materia m ON m.id = f.materia_id
            LEFT JOIN progresso_card p ON p.flashcard_id = f.id AND p.usuario_id = ?
            WHERE {where_sql}
            ORDER BY f.id DESC
            LIMIT ? OFFSET ?
            """,
            [user_id, *params, page_size, offset],
        ).fetchall()

        return {"cards": [dict(r) for r in rows], "total": total, "page": page, "page_size": page_size}


def db_get_stats(
    user_id: int,
    concurso_id: int,
    date_from: str | None = None,
    date_to: str | None = None,
) -> dict[str, Any]:
    with get_conn() as conn:
        where = ["hr.usuario_id = ?", "m.concurso_id = ?"]
        params: list[Any] = [user_id, concurso_id]
        if date_from:
            where.append("hr.data_resposta >= ?")
            params.append(date_from)
        if date_to:
            where.append("hr.data_resposta <= ?")
            params.append(date_to)
        wsql = " AND ".join(where)

        tot = conn.execute(
            f"""
            SELECT COUNT(*) AS total,
                   SUM(CASE WHEN hr.nota_selecionada >= 6 THEN 1 ELSE 0 END) AS acertos,
                   AVG(hr.tempo_resposta_segundos) AS tempo_medio
            FROM historico_revisao hr
            JOIN flashcard f ON f.id = hr.flashcard_id
            JOIN materia m ON m.id = f.materia_id
            WHERE {wsql}
            """,
            params,
        ).fetchone()

        por_assunto = conn.execute(
            f"""
            SELECT COALESCE(NULLIF(f.assunto, ''), m.nome) AS assunto,
                   m.nome AS materia,
                   COUNT(*) AS total,
                   SUM(CASE WHEN hr.nota_selecionada >= 6 THEN 1 ELSE 0 END) AS acertos
            FROM historico_revisao hr
            JOIN flashcard f ON f.id = hr.flashcard_id
            JOIN materia m ON m.id = f.materia_id
            WHERE {wsql}
            GROUP BY assunto, m.nome
            ORDER BY (CAST(acertos AS REAL) / COUNT(*)) ASC, total DESC
            LIMIT 20
            """,
            params,
        ).fetchall()

        total_rev = tot["total"] or 0
        acertos = tot["acertos"] or 0
        return {
            "total_revisoes": total_rev,
            "taxa_acerto": round((acertos / total_rev) * 100, 1) if total_rev else 0.0,
            "tempo_medio": round(float(tot["tempo_medio"] or 0.0), 1),
            "assuntos_fracos": [
                {
                    "assunto": r["assunto"],
                    "materia": r["materia"],
                    "total": r["total"],
                    "acertos": r["acertos"],
                    "erros": r["total"] - r["acertos"],
                    "taxa_acerto": round((r["acertos"] / r["total"]) * 100, 1),
                }
                for r in por_assunto
            ],
        }


def db_create_card(
    materia_id: int,
    pergunta: str,
    resposta: str,
    assunto: str,
    pdf_path: str | None = None,
    pdf_page: int | None = None,
    tipo: str | None = None,
    banca: str = "",
) -> int:
    norm = re.sub(r"\s+", " ", pergunta.strip().lower())
    content_hash = hashlib.sha256(norm.encode("utf-8")).hexdigest()
    with get_conn() as conn:
        existing = conn.execute(
            "SELECT id FROM flashcard WHERE materia_id = ? AND content_hash = ?",
            (materia_id, content_hash),
        ).fetchone()
        if existing:
            return int(existing["id"])
        cur = conn.execute(
            """
            INSERT INTO flashcard (materia_id, pergunta, resposta, assunto, pdf_path, pdf_page, tipo, banca, content_hash)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (materia_id, pergunta.strip(), resposta.strip(), assunto.strip(), pdf_path, pdf_page, tipo or "questao", banca, content_hash),
        )
        return int(cur.lastrowid)


def db_update_card(
    card_id: int,
    materia_id: int,
    pergunta: str,
    resposta: str,
    assunto: str,
    pdf_path: str | None = None,
    pdf_page: int | None = None,
    tipo: str | None = None,
) -> None:
    with get_conn() as conn:
        conn.execute(
            """
            UPDATE flashcard
            SET materia_id = ?, pergunta = ?, resposta = ?, assunto = ?, pdf_path = ?, pdf_page = ?, tipo = ?
            WHERE id = ?
            """,
            (materia_id, pergunta.strip(), resposta.strip(), assunto.strip(), pdf_path, pdf_page, tipo or "questao", card_id),
        )


def db_delete_card(card_id: int) -> None:
    with get_conn() as conn:
        conn.execute("DELETE FROM flashcard WHERE id = ?", (card_id,))


def db_save_settings(user_id: int, action: str, value: str) -> None:
    with get_conn() as conn:
        if action == "limite_diario":
            conn.execute("UPDATE user SET limite_diario = ? WHERE id = ?", (max(1, int(value)), user_id))
        elif action == "limite_conceitos":
            conn.execute("UPDATE user SET limite_conceitos = ? WHERE id = ?", (max(1, int(value)), user_id))
        elif action == "tema":
            conn.execute("UPDATE user SET tema = ? WHERE id = ?", (value, user_id))
        elif action == "retencao_alvo":
            val = max(0.70, min(0.97, float(value)))
            conn.execute("UPDATE user SET retencao_alvo = ? WHERE id = ?", (val, user_id))


def db_add_extra_limit(user_id: int, extra_limit: int) -> None:
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    with get_conn() as conn:
        row = conn.execute(
            "SELECT COALESCE(limite_extra_hoje, 0) AS cur, COALESCE(data_limite_extra_reset, '') AS dt FROM user WHERE id = ?",
            (user_id,),
        ).fetchone()
        new_extra = (row["cur"] + extra_limit) if row and row["dt"] == today else extra_limit
        conn.execute(
            "UPDATE user SET limite_extra_hoje = ?, data_limite_extra_reset = ? WHERE id = ?",
            (new_extra, today, user_id),
        )


def db_import_txt(user_id: int, filename: str, content: str) -> int:
    """Importa cards no formato 'Pergunta | Resposta' ou blocos separados por linha em branco."""
    with get_conn() as conn:
        user = conn.execute("SELECT active_concurso_id FROM user WHERE id = ?", (user_id,)).fetchone()
        if not user or not user["active_concurso_id"]:
            raise ValueError("Nenhum concurso ativo selecionado.")
        mat = conn.execute(
            "SELECT id FROM materia WHERE concurso_id = ? ORDER BY id LIMIT 1",
            (user["active_concurso_id"],),
        ).fetchone()
        if not mat:
            cur = conn.execute("INSERT INTO materia (concurso_id, nome) VALUES (?, 'Geral')", (user["active_concurso_id"],))
            materia_id = int(cur.lastrowid)
        else:
            materia_id = int(mat["id"])

    count = 0
    for line in content.splitlines():
        if "|" in line:
            p, r = line.split("|", 1)
            if p.strip() and r.strip():
                db_create_card(materia_id, p.strip(), r.strip(), assunto=Path(filename).stem)
                count += 1
    return count
