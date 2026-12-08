"""Nucleo puro do RAG Cerebrum (SQLite FTS5 + PDF Opener + Tutor Antigravity ACP) sem dependencia de Qt/Anki."""

from __future__ import annotations

import atexit
import html
import json
import os
import queue
import re
import shutil
import sqlite3
import subprocess
import threading
import time
from pathlib import Path
from typing import Any, Callable

_ADDON_DIR = Path(__file__).resolve().parent
DEFAULT_AGY_MODEL = "gemini-4-hydrogen-low"
AGY_EXECUTABLE: Path | None = None
DB_PATH: Path | None = None
ALLOWED_ROOTS: tuple[Path, ...] = ()

BROWSER_CANDIDATES = (
    Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
)

AGY_MODEL_CHOICES = (
    ("gemini-4-hydrogen-low", "Hydrogen Low (Rápido)"),
    ("gemini-4-hydrogen-medium", "Hydrogen Medium"),
    ("gemini-4-neon-low", "Neon Low (Profundo)"),
    ("gemini-4-carbon-low", "Carbon Low"),
)


def _read_json_file(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {}
    try:
        loaded = json.loads(path.read_text(encoding="utf-8"))
        return loaded if isinstance(loaded, dict) else {}
    except Exception:
        return {}


def _load_default_config() -> dict[str, Any]:
    cfg: dict[str, Any] = {
        "db_path": "",
        "allowed_pdf_roots": [],
        "agy_executable": "",
        "default_model": "gemini-4-hydrogen-low",
    }
    cfg.update(_read_json_file(_ADDON_DIR / "config.json"))
    cfg.update(_read_json_file(_ADDON_DIR / "config.local.json"))
    return cfg


def configure_runtime(cfg: dict[str, Any] | None = None) -> None:
    """Carrega configuracao local por prioridade: env vars > config passada/local > config.json > defaults."""
    global DB_PATH, ALLOWED_ROOTS, AGY_EXECUTABLE, DEFAULT_AGY_MODEL

    merged = _load_default_config()
    if isinstance(cfg, dict):
        for k, v in cfg.items():
            if v is not None:
                merged[k] = v

    raw_db = os.environ.get("CEREBRUM_RAG_DB", "").strip() or str(merged.get("db_path") or "").strip()
    DB_PATH = Path(raw_db).expanduser() if raw_db else None

    env_roots = os.environ.get("CEREBRUM_PDF_ROOTS", "").strip()
    if env_roots:
        raw_roots = [r.strip() for r in env_roots.split(os.pathsep) if r.strip()]
    else:
        cfg_roots = merged.get("allowed_pdf_roots") or []
        raw_roots = [str(r).strip() for r in cfg_roots if str(r).strip()]

    resolved_roots: list[Path] = []
    for item in raw_roots:
        try:
            resolved_roots.append(Path(item).expanduser().resolve())
        except OSError:
            continue
    ALLOWED_ROOTS = tuple(resolved_roots)

    raw_agy = os.environ.get("CEREBRUM_AGY_BIN", "").strip() or str(merged.get("agy_executable") or "").strip()
    AGY_EXECUTABLE = Path(raw_agy).expanduser() if raw_agy else None

    raw_model = os.environ.get("CEREBRUM_AGY_MODEL", "").strip() or str(merged.get("default_model") or "").strip()
    DEFAULT_AGY_MODEL = raw_model or "gemini-4-hydrogen-low"


configure_runtime()

STOPWORDS = {
    "para", "com", "por", "uma", "das", "dos", "que", "nao", "não", "mais", "como", "sobre",
    "entre", "pelo", "pela", "seus", "suas", "essa", "esse", "isso", "esta", "este", "sao",
    "são", "sera", "será", "pode", "seja", "qual", "quais", "item", "itens", "assinale",
    "alternativa", "correta", "incorreta", "julgue", "texto", "acima", "abaixo", "seguinte",
    "seguintes", "questao", "questão", "cada", "todos", "todas", "outro", "outra", "outros",
    "outras", "muito", "muita", "tambem", "também", "apenas", "ainda", "onde", "quando",
    "porque", "atraves", "através", "alem", "além", "caso", "forma", "meio", "parte", "modo",
    "segundo", "conforme", "acerca", "respeito", "relacao", "relação", "acordo", "letra",
    "gabarito", "certo", "errado", "marque", "opção", "opcao", "verdadeiro", "falso",
    "explique", "explicar", "passo", "base", "nos", "trechos", "trecho", "material",
    "principais", "principal", "pontos", "ponto", "revisao", "revisão", "diga", "fale",
    "resuma", "resumo", "mostre", "indique", "pdf", "pdfs", "pagina", "página", "deste",
    "desta", "dessa", "desse", "considere", "possuir", "afetam", "comente", "justifique",
    "detalhe", "atual", "quaisquer", "alguma", "algum", "disso", "neste", "nesta",
}

SHORT_TECH_TOKENS = {
    "pix", "ted", "doc", "cmn", "bcb", "sfh", "fgts", "bnb", "cdc", "lgpd", "sac", "vpl",
    "tir", "crm", "sql", "cdi", "cvm", "sfn", "spb", "fne", "sarb", "bacen", "copom",
    "selic", "price", "susep", "prev", "irpf", "iof", "cdb", "rdb", "lci", "lca", "lc",
    "ccb", "deb", "ipo", "etf", "iso", "http", "https", "dns", "tcp", "udp", "vpn", "tls",
    "ssl", "xss", "csrf", "rls", "api", "rest", "json", "xml", "ia", "llm", "rag",
    "cpa", "cpr", "cpa10", "cpa20", "cea", "pld", "ftp", "esg", "is", "fif", "fii",
    "fidc", "fip", "bdr", "coe", "cri", "cra", "ltn", "ntn", "lft", "igp", "ipca",
    "tr", "fgc", "coaf", "anbima", "drex",
}

DECK_DISCIPLINA_MAP: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("01 estrutura e din", ("CPA - Estrutura e Dinâmica do SFN", "CPA - Edital e Programa", "Conhecimentos Bancários")),
    ("02 produtos do mercado", ("CPA - Produtos do Mercado Financeiro", "CPA - Edital e Programa", "Conhecimentos Bancários")),
    ("03 relacionamento com o cliente", ("CPA - Relacionamento com o Cliente", "CPA - Edital e Programa", "Ética e Compliance")),
    ("04 inovação", ("CPA - Inovação e Desenvolvimento de Mercado", "CPA - Edital e Programa", "Atualidades do Mercado Financeiro")),
    ("04 inovacao", ("CPA - Inovação e Desenvolvimento de Mercado", "CPA - Edital e Programa", "Atualidades do Mercado Financeiro")),
    ("01 conhecimentos banc", ("Conhecimentos Bancários", "Atualidades do Mercado Financeiro")),
    ("02 vendas", ("Vendas e Negociação", "Atendimento Bancário")),
    ("03 informática", ("Informática e TI",)),
    ("03 informatica", ("Informática e TI",)),
    ("04 língua portuguesa", ("Língua Portuguesa", "Redação Discursiva")),
    ("04 lingua portuguesa", ("Língua Portuguesa", "Redação Discursiva")),
    ("05 ética", ("Ética e Compliance", "Atendimento Bancário")),
    ("05 etica", ("Ética e Compliance", "Atendimento Bancário")),
    ("06 atualidades", ("Atualidades do Mercado Financeiro", "Conhecimentos Bancários")),
    ("07 matemática financeira", ("Matemática Financeira", "Matemática e Raciocínio Lógico")),
    ("07 matematica financeira", ("Matemática Financeira", "Matemática e Raciocínio Lógico")),
    ("08 conhecimentos específicos bnb", ("Conhecimentos Específicos BNB", "Vade Mecum BNB", "Conhecimentos Bancários")),
    ("08 conhecimentos especificos bnb", ("Conhecimentos Específicos BNB", "Vade Mecum BNB", "Conhecimentos Bancários")),
    ("09 matemática", ("Matemática e Raciocínio Lógico",)),
    ("09 matematica", ("Matemática e Raciocínio Lógico",)),
    ("10 língua inglesa", ("Língua Inglesa",)),
    ("10 lingua inglesa", ("Língua Inglesa",)),
    ("11 probabilidade", ("Probabilidade e Estatística",)),
    ("12 comportamentos digitais", ("Comportamentos Digitais", "Vendas e Negociação")),
)

_INJECTED_START_RE = re.compile(r'<div\b[^>]*class="[^"]*\bcerebrum-(?:pdf-ref|tutor-note)\b[^"]*"[^>]*>', re.I)
_DIV_TOKEN_RE = re.compile(r"<(/?)div\b[^>]*>", re.I)
_PATCH_BLOCK_RE = re.compile(r"```anki_card_patch\s*([\s\S]*?)```", re.I)
_IMG_TAG_RE = re.compile(r"<img\b[^>]*>", re.I)


def infer_disciplinas_from_deck(deck_name: str) -> tuple[str, ...]:
    low = (deck_name or "").lower()
    for prefix, discs in DECK_DISCIPLINA_MAP:
        if prefix in low:
            return discs
    return ()


def extract_injected_blocks(raw: str) -> tuple[str, list[str]]:
    """Separa blocos .cerebrum-tutor-note / .cerebrum-pdf-ref preservando HTML aninhado."""
    text = raw or ""
    blocks: list[str] = []
    out: list[str] = []
    pos = 0
    while True:
        m = _INJECTED_START_RE.search(text, pos)
        if not m:
            out.append(text[pos:])
            break
        out.append(text[pos : m.start()])
        depth = 0
        end_pos = len(text)
        for tok in _DIV_TOKEN_RE.finditer(text, m.start()):
            if tok.group(1):
                depth -= 1
                if depth == 0:
                    end_pos = tok.end()
                    break
            else:
                depth += 1
        blocks.append(text[m.start() : end_pos])
        pos = end_pos
    return "".join(out), blocks


def strip_injected_blocks(raw: str) -> str:
    cleaned, _ = extract_injected_blocks(raw)
    return cleaned


def extract_images_to_placeholders(html_text: str) -> tuple[str, dict[str, str]]:
    """Substitui <img> por [[IMG_N]] para edicao segura pela IA sem corromper midia."""
    img_map: dict[str, str] = {}
    counter = [0]

    def _repl(m: re.Match[str]) -> str:
        counter[0] += 1
        key = f"[[IMG_{counter[0]}]]"
        img_map[key] = m.group(0)
        return key

    replaced = _IMG_TAG_RE.sub(_repl, html_text or "")
    return replaced, img_map


def restore_image_placeholders(html_text: str, img_map: dict[str, str]) -> tuple[str, int]:
    """Restaura [[IMG_N]] pelos <img> originais; anexa no final qualquer imagem omitida."""
    out = html_text or ""
    restored = 0
    missing: list[str] = []
    for key, tag in img_map.items():
        if key in out:
            out = out.replace(key, tag)
            restored += 1
        else:
            missing.append(tag)
            restored += 1
    if missing:
        out = out.rstrip() + '<div style="margin-top:10px;">' + "".join(missing) + "</div>"
    return out, restored


def sanitize_card_html(html_text: str) -> str:
    """Remove scripts/eventos perigosos e normaliza $$...$$ / $...$ para MathJax \\[...\\] / \\(...\\)."""
    cleaned = html_text or ""
    cleaned = re.sub(
        r"<\s*(script|style|iframe|object|embed|form)\b[^>]*>[\s\S]*?<\s*/\s*\1\s*>",
        "",
        cleaned,
        flags=re.I,
    )
    cleaned = re.sub(r"<\s*(?:script|style|iframe|object|embed|form)\b[^>]*/?>", "", cleaned, flags=re.I)
    cleaned = re.sub(r"""\s+on[a-z]+\s*=\s*(?:"[^"]*"|'[^']*'|[^\s>]+)""", "", cleaned, flags=re.I)
    cleaned = re.sub(r"""(?:href|src)\s*=\s*(["'])\s*javascript:[^"']*\1""", 'href="#"', cleaned, flags=re.I)
    cleaned = re.sub(r"\$\$([\s\S]+?)\$\$", lambda m: f"\\[{m.group(1).strip()}\\]", cleaned)

    def _inline_mj(m: re.Match[str]) -> str:
        inner = m.group(1).strip()
        has_math = any(c in inner for c in ("\\", "^", "_", "=", "{", "}", "+", "<", ">", "/"))
        if not has_math and (re.match(r"^\d", inner) or len(inner.split()) >= 4):
            return m.group(0)
        return f"\\({inner}\\)"

    cleaned = re.sub(r"(?<![A-Za-z0-9\\$R])\$(?!\s)([^$\n]+?)(?<!\s)\$(?!\d)", _inline_mj, cleaned)
    return cleaned.strip()


def parse_card_patch(answer_text: str) -> tuple[str, dict[str, Any] | None]:
    """Extrai bloco ```anki_card_patch ... ``` (JSON) e remove-o do texto visivel."""
    raw = answer_text or ""
    m = _PATCH_BLOCK_RE.search(raw)
    if not m:
        return raw.strip(), None
    visible = (raw[: m.start()] + raw[m.end() :]).strip()
    payload_str = m.group(1).strip()
    try:
        parsed = json.loads(payload_str)
    except Exception:
        return visible or raw.strip(), None
    if not isinstance(parsed, dict):
        return visible or raw.strip(), None
    front_h = parsed.get("front_html")
    back_h = parsed.get("back_html")
    if front_h is not None and not isinstance(front_h, str):
        front_h = None
    if back_h is not None and not isinstance(back_h, str):
        back_h = None
    if not (front_h and front_h.strip()) and not (back_h and back_h.strip()):
        return visible or raw.strip(), None
    return visible, {
        "summary": str(parsed.get("summary") or "Ajustar formatação da questão e resposta."),
        "front_html": front_h.strip() if front_h and front_h.strip() else None,
        "back_html": back_h.strip() if back_h and back_h.strip() else None,
    }


def strip_html(raw: str) -> str:
    txt = re.sub(r"<img[^>]*>", " ", raw or "")
    txt = re.sub(r"<[^>]+>", " ", txt)
    txt = html.unescape(txt)
    return re.sub(r"\s+", " ", txt).strip()


def extract_query_tokens(query: str, max_tokens: int = 14) -> list[str]:
    cleaned = re.sub(r"^\[[^\]]{5,140}\]\s*", "", query or "").strip()
    words = re.findall(r"[A-Za-zÀ-ÿ0-9]{3,}", cleaned)
    seen: set[str] = set()
    primary: list[str] = []
    secondary: list[str] = []
    for w in words:
        wl = w.lower()
        if wl in STOPWORDS or wl in seen or wl.isdigit():
            continue
        seen.add(wl)
        if len(wl) >= 5 or wl in SHORT_TECH_TOKENS:
            primary.append(wl)
        else:
            secondary.append(wl)
    return (primary + secondary)[:max_tokens]


def _run_fts_query(
    conn: sqlite3.Connection,
    fts_query: str,
    scope: str,
    disciplinas: tuple[str, ...] | None,
    exclude_disciplinas: tuple[str, ...],
    fetch_limit: int,
) -> list[tuple[Any, ...]]:
    where = ["rag_chunks_fts MATCH ?"]
    params: list[Any] = [fts_query]

    if scope == "bancarios":
        where.append("d.concurso_tag IN ('BB', 'BNB', 'CAIXA', 'CAIXA,BNB')")
    elif scope == "cpa":
        where.append("d.concurso_tag = 'CPA'")
    elif scope == "ti":
        where.append("d.concurso_tag NOT IN ('BB', 'BNB', 'CAIXA', 'CAIXA,BNB', 'CPA')")

    if disciplinas:
        placeholders = ",".join("?" for _ in disciplinas)
        where.append(f"d.disciplina IN ({placeholders})")
        params.extend(disciplinas)
    elif exclude_disciplinas:
        placeholders = ",".join("?" for _ in exclude_disciplinas)
        where.append(f"d.disciplina NOT IN ({placeholders})")
        params.extend(exclude_disciplinas)

    sql = f"""
        SELECT d.id AS doc_id, c.page, c.disciplina, d.filename, d.file_path, d.cursinho, c.content,
               bm25(rag_chunks_fts) AS rank
        FROM rag_chunks_fts
        JOIN rag_chunks c ON c.id = rag_chunks_fts.rowid
        JOIN rag_documents d ON d.id = c.document_id
        WHERE {' AND '.join(where)}
        ORDER BY rank ASC
        LIMIT ?
    """
    return conn.execute(sql, [*params, fetch_limit]).fetchall()


def search_rag_chunks(
    query: str,
    scope: str = "bancarios",
    db_path: Path | None = None,
    limit: int = 5,
    deck_name: str = "",
) -> list[dict[str, Any]]:
    """Busca lexical BM25 read-only no RAG FTS5 do Cerebrum-IA, com prioridade por disciplina do baralho."""
    resolved_db = Path(db_path) if db_path is not None else DB_PATH
    if resolved_db is None:
        raise FileNotFoundError("Banco RAG não configurado. Defina 'db_path' em config.json ou CEREBRUM_RAG_DB.")
    if not resolved_db.exists():
        raise FileNotFoundError(f"Banco RAG nao encontrado: {resolved_db}")

    tokens = extract_query_tokens(query, max_tokens=14)
    if not tokens:
        return []

    fts_query = " OR ".join(f'"{t}"' for t in tokens)
    discs = infer_disciplinas_from_deck(deck_name) if scope in ("bancarios", "cpa") else ()
    exclude_fallback = () if "Redação Discursiva" in discs else ("Redação Discursiva",)

    conn = sqlite3.connect(f"file:{resolved_db}?mode=ro", uri=True, timeout=2.5)
    try:
        rows: list[tuple[Any, ...]] = []
        if discs:
            rows = _run_fts_query(conn, fts_query, scope, discs, (), limit * 4)
        if len(rows) < limit:
            fallback_rows = _run_fts_query(conn, fts_query, scope, None, exclude_fallback, limit * 4)
            rows.extend(fallback_rows)
        if scope == "cpa" and len(rows) < limit:
            cpa_bank_discs = (
                "Conhecimentos Bancários",
                "Atualidades do Mercado Financeiro",
                "Ética e Compliance",
                "Matemática Financeira",
            )
            rows.extend(_run_fts_query(conn, fts_query, "bancarios", cpa_bank_discs, (), limit * 4))
    finally:
        conn.close()

    results: list[dict[str, Any]] = []
    seen_pages: set[tuple[int, int]] = set()
    for doc_id, page, disciplina, filename, file_path, cursinho, content, rank in rows:
        key = (int(doc_id), int(page))
        if key in seen_pages:
            continue
        seen_pages.add(key)
        p_obj = Path(file_path)
        clean_content = re.sub(r"\s+", " ", content or "").strip()
        results.append(
            {
                "doc_id": int(doc_id),
                "page": int(page),
                "disciplina": disciplina or "",
                "filename": filename,
                "file_path": file_path,
                "course_folder": p_obj.parent.name,
                "cursinho": cursinho or "",
                "snippet": clean_content[:320],
                "content": clean_content[:1200],
                "rank": float(rank),
            }
        )
        if len(results) >= limit:
            break
    return results


def is_allowed_pdf(pdf_path: Path) -> bool:
    if not ALLOWED_ROOTS:
        return False
    try:
        resolved = pdf_path.resolve()
    except OSError:
        return False
    if resolved.suffix.lower() != ".pdf" or not resolved.is_file():
        return False
    return any(resolved.is_relative_to(root) for root in ALLOWED_ROOTS)


def open_pdf_at_page(pdf_path: str | Path, page: int = 1) -> None:
    resolved = Path(pdf_path).resolve()
    if not is_allowed_pdf(resolved):
        raise ValueError(f"PDF nao encontrado ou fora das pastas permitidas: {resolved}")
    page_num = max(1, int(page))
    url = resolved.as_uri() + f"#page={page_num}"
    for exe in BROWSER_CANDIDATES:
        if exe.is_file():
            subprocess.Popen([str(exe), url], close_fds=True)
            return
    os.startfile(str(resolved))


def find_agy_executable() -> Path | None:
    """Localiza o binario do Antigravity CLI (config/env -> PATH -> LOCALAPPDATA)."""
    if AGY_EXECUTABLE is not None and AGY_EXECUTABLE.is_file():
        return AGY_EXECUTABLE
    for name in ("agy", "agy.EXE"):
        found = shutil.which(name)
        if found:
            p = Path(found)
            if p.is_file():
                return p
    local_app = os.environ.get("LOCALAPPDATA", "")
    if local_app:
        candidate = Path(local_app) / "agy" / "bin" / "agy.EXE"
        if candidate.is_file():
            return candidate
    return None


class AntigravityAcpClient:
    """Cliente persistente ACP stdio JSON-RPC para o Antigravity CLI."""

    MAX_SESSION_TURNS = 12

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.proc: subprocess.Popen[str] | None = None
        self.session_id: str | None = None
        self.current_model: str | None = None
        self.turn_count: int = 0
        self._req_id: int = 0
        self._line_queue: queue.Queue[str | None] | None = None
        self._reader_thread: threading.Thread | None = None
        self._cwd = str(Path(__file__).resolve().parent)

    def _reader_loop(self, pipe: Any, out_queue: queue.Queue[str | None]) -> None:
        try:
            for line in iter(pipe.readline, ""):
                out_queue.put(line)
        except Exception:
            pass
        finally:
            out_queue.put(None)

    def _next_id(self) -> int:
        self._req_id += 1
        return self._req_id

    def _write_json_locked(self, payload: dict[str, Any]) -> None:
        if not self.proc or not self.proc.stdin:
            raise RuntimeError("Processo Antigravity ACP nao esta em execucao.")
        self.proc.stdin.write(json.dumps(payload, ensure_ascii=False) + "\n")
        self.proc.stdin.flush()

    def _rpc_locked(
        self,
        method: str,
        params: dict[str, Any],
        timeout: float = 90.0,
        on_chunk: Callable[[str], None] | None = None,
    ) -> tuple[dict[str, Any], str]:
        if not self.proc or self.proc.poll() is not None or not self._line_queue:
            raise RuntimeError("Antigravity ACP encerrou inesperadamente.")

        req_id = self._next_id()
        self._write_json_locked({"jsonrpc": "2.0", "id": req_id, "method": method, "params": params})

        deadline = time.monotonic() + timeout
        chunks: list[str] = []

        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError(f"Timeout ({timeout:.0f}s) aguardando resposta do Antigravity ({method}).")

            try:
                line = self._line_queue.get(timeout=remaining)
            except queue.Empty as exc:
                raise TimeoutError(f"Timeout ({timeout:.0f}s) aguardando resposta do Antigravity ({method}).") from exc

            if line is None:
                rc = self.proc.poll() if self.proc else None
                raise RuntimeError(f"Conexao ACP encerrada pelo Antigravity (exit={rc}).")

            s = line.strip()
            if not s:
                continue

            try:
                obj = json.loads(s)
            except json.JSONDecodeError:
                continue

            # Resposta para request iniciado pelo servidor (ex.: pedido de permissao inesperado)
            if "id" in obj and "method" in obj:
                try:
                    self._write_json_locked(
                        {
                            "jsonrpc": "2.0",
                            "id": obj["id"],
                            "result": {"outcome": {"outcome": "cancelled"}},
                        }
                    )
                except Exception:
                    pass
                continue

            if obj.get("id") == req_id:
                if "error" in obj and obj["error"]:
                    err_obj = obj["error"]
                    msg = err_obj.get("message") if isinstance(err_obj, dict) else str(err_obj)
                    raise RuntimeError(f"Erro Antigravity ACP ({method}): {msg}")
                return obj, "".join(chunks)

            # Notificacoes streaming de mensagem do agente
            upd = obj.get("params", {}).get("update", {})
            if isinstance(upd, dict) and upd.get("sessionUpdate") == "agent_message_chunk":
                content = upd.get("content", {})
                if isinstance(content, dict):
                    txt = content.get("text")
                    if txt:
                        chunks.append(txt)
                        if on_chunk is not None:
                            try:
                                on_chunk("".join(chunks))
                            except Exception:
                                pass

    def _new_session_locked(self) -> None:
        resp, _ = self._rpc_locked(
            "session/new",
            {"cwd": self._cwd, "mcpServers": []},
            timeout=30.0,
        )
        res = resp.get("result") or {}
        sid = res.get("sessionId")
        if not sid:
            raise RuntimeError("Antigravity ACP nao retornou sessionId.")
        self.session_id = str(sid)
        self.turn_count = 0
        models_info = res.get("models") or {}
        self.current_model = models_info.get("currentModelId")

    def _start_locked(self) -> None:
        agy_exe = find_agy_executable()
        if not agy_exe:
            raise FileNotFoundError(
                "Antigravity CLI (agy.EXE) nao encontrado no PATH nem em %LOCALAPPDATA%\\agy\\bin\\agy.EXE."
            )

        clean_env = {k: v for k, v in os.environ.items() if not k.upper().startswith("ANTIGRAVITY_")}
        cmd = [
            str(agy_exe),
            "acp",
            "--include-default-customizations=false",
            "--sandbox",
            "--disable-telemetry",
        ]
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        self.proc = subprocess.Popen(
            cmd,
            env=clean_env,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            encoding="utf-8",
            errors="replace",
            cwd=self._cwd,
            creationflags=creationflags,
        )
        self._line_queue = queue.Queue()
        self._reader_thread = threading.Thread(
            target=self._reader_loop,
            args=(self.proc.stdout, self._line_queue),
            daemon=True,
        )
        self._reader_thread.start()
        self._req_id = 0

        self._rpc_locked(
            "initialize",
            {"protocolVersion": 1, "clientCapabilities": {}},
            timeout=20.0,
        )
        self._new_session_locked()

    @staticmethod
    def _terminate_proc(proc: subprocess.Popen[str] | None) -> None:
        if proc is None:
            return
        try:
            if proc.stdin:
                proc.stdin.close()
        except Exception:
            pass
        if proc.poll() is None:
            if os.name == "nt":
                try:
                    subprocess.run(
                        ["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                        timeout=4,
                    )
                except Exception:
                    pass
            if proc.poll() is None:
                try:
                    proc.terminate()
                    proc.wait(timeout=2)
                except Exception:
                    try:
                        proc.kill()
                        proc.wait(timeout=2)
                    except Exception:
                        pass

    def _close_locked(self) -> None:
        proc = self.proc
        self.proc = None
        self.session_id = None
        self.current_model = None
        self.turn_count = 0
        self._line_queue = None
        self._reader_thread = None
        self._terminate_proc(proc)

    def _ensure_session_locked(self, model_id: str | None = None) -> None:
        if self.proc is None or self.proc.poll() is not None or not self.session_id:
            self._close_locked()
            self._start_locked()
        elif self.turn_count >= self.MAX_SESSION_TURNS:
            self._new_session_locked()

        if model_id and model_id != self.current_model:
            self._rpc_locked(
                "session/set_model",
                {"sessionId": self.session_id, "modelId": model_id},
                timeout=15.0,
            )
            self.current_model = model_id

    def ensure_ready(self, model_id: str | None = DEFAULT_AGY_MODEL) -> None:
        with self._lock:
            try:
                self._ensure_session_locked(model_id=model_id)
            except Exception:
                self._close_locked()
                raise

    def reset_session(self) -> None:
        with self._lock:
            if self.proc is not None and self.proc.poll() is None:
                try:
                    self._new_session_locked()
                    return
                except Exception:
                    pass
            self._close_locked()

    def prompt(
        self,
        text: str,
        model_id: str = DEFAULT_AGY_MODEL,
        timeout: float = 90.0,
        on_chunk: Callable[[str], None] | None = None,
    ) -> str:
        with self._lock:
            try:
                self._ensure_session_locked(model_id=model_id)
                _, full_text = self._rpc_locked(
                    "session/prompt",
                    {
                        "sessionId": self.session_id,
                        "prompt": [{"type": "text", "text": text}],
                    },
                    timeout=timeout,
                    on_chunk=on_chunk,
                )
                self.turn_count += 1
                return full_text.strip()
            except Exception:
                self._close_locked()
                raise

    def close(self) -> None:
        acquired = self._lock.acquire(timeout=0.5)
        if acquired:
            try:
                self._close_locked()
            finally:
                self._lock.release()
            return
        proc = self.proc
        self.proc = None
        self.session_id = None
        self._terminate_proc(proc)


_ACP_CLIENT = AntigravityAcpClient()
_SIMULADO_ACP_CLIENT = AntigravityAcpClient()
atexit.register(_ACP_CLIENT.close)
atexit.register(_SIMULADO_ACP_CLIENT.close)


def warmup_tutor_async(model_id: str = DEFAULT_AGY_MODEL) -> None:
    """Pre-aquece o processo Antigravity ACP em background sem bloquear a UI."""

    def _run() -> None:
        try:
            _ACP_CLIENT.ensure_ready(model_id=model_id)
        except Exception:
            pass

    threading.Thread(target=_run, daemon=True).start()


def reset_tutor_session() -> None:
    _ACP_CLIENT.reset_session()


def shutdown_tutor_client() -> None:
    _ACP_CLIENT.close()
    _SIMULADO_ACP_CLIENT.close()


def prompt_simulado_ai(
    prompt_text: str,
    model_id: str | None = None,
    timeout: float = 120.0,
    reset_before: bool = False,
) -> str:
    """Envia prompt para o cliente ACP dedicado de Simulados sem interferir no Tutor."""
    selected = (model_id or DEFAULT_AGY_MODEL).strip() or DEFAULT_AGY_MODEL
    if reset_before:
        _SIMULADO_ACP_CLIENT.reset_session()
    return _SIMULADO_ACP_CLIENT.prompt(
        prompt_text,
        model_id=selected,
        timeout=timeout,
    )


def ask_rag_tutor(
    user_question: str,
    card_front: str = "",
    card_back: str = "",
    deck_name: str = "",
    scope: str = "bancarios",
    limit: int = 5,
    db_path: Path | None = None,
    model_id: str = "",
    on_chunk: Callable[[str], None] | None = None,
    rag_query: str = "",
    fix_mode: bool = False,
) -> dict[str, Any]:
    """Recupera trechos no RAG FTS5 e consulta Antigravity ACP com suporte opcional a correcao do card."""
    q_clean = (user_question or "").strip()
    front_clean = strip_html(card_front)
    back_raw_no_inj = strip_injected_blocks(card_back)
    back_clean = strip_html(back_raw_no_inj)
    front_html_ph, front_imgs = extract_images_to_placeholders(card_front or "")
    back_html_ph, back_imgs = extract_images_to_placeholders(back_raw_no_inj)
    selected_model = (model_id or DEFAULT_AGY_MODEL).strip() or DEFAULT_AGY_MODEL

    if rag_query.strip():
        search_query = rag_query.strip()
    elif front_clean:
        q_tokens = extract_query_tokens(q_clean, max_tokens=6)
        if len(q_tokens) < 2:
            search_query = front_clean[:600]
        else:
            search_query = f"{q_clean} {front_clean[:300]}".strip()
    else:
        search_query = q_clean

    hits = search_rag_chunks(
        search_query,
        scope=scope,
        db_path=db_path,
        limit=limit,
        deck_name=deck_name,
    )

    context_blocks = []
    for idx, h in enumerate(hits, 1):
        context_blocks.append(
            f"[Fonte {idx}: {h['filename']} | Página {h['page']} | {h['course_folder']} | {h['disciplina']}]\n"
            f"{h['content']}"
        )

    card_section = ""
    if front_clean or back_clean or front_imgs or back_imgs:
        card_section = (
            "\n=== QUESTÃO / CARD EM ESTUDO ===\n"
            f"Baralho: {deck_name}\n"
            f"Frente (texto): {front_clean[:1600]}\n"
            f"Verso/Gabarito (texto): {back_clean[:900]}\n"
            f"Frente (HTML editável): {front_html_ph[:2600]}\n"
            f"Verso (HTML editável sem blocos extras): {back_html_ph[:2000]}\n"
        )

    patch_rules = (
        "- PROTOCOLO DE EDIÇÃO DO CARD (bloco opcional):\n"
        "  * SOMENTE emita um bloco ```anki_card_patch ... ``` quando o aluno pedir explicitamente para ajustar/formatar/corrigir o card/questão/resposta OU quando o modo de correção estiver ativo.\n"
        "  * Formato exato em JSON válido no final da resposta:\n"
        "    ```anki_card_patch\n"
        "    {\"summary\":\"Resumo curto do ajuste\",\"front_html\":\"...ou null...\",\"back_html\":\"...ou null...\"}\n"
        "    ```\n"
        "  * Use HTML limpo compatível com Anki. Para fórmulas, use MathJax nativo do Anki: \\\\(...\\\\) para inline e \\\\[...\\\\] para bloco (NUNCA use $ ou $$).\n"
        "  * Para alternativas A-E na frente, estruture cada alternativa como <div><div>A</div><div>texto da alternativa</div></div> em linhas separadas.\n"
        "  * PRESERVE integralmente todos os marcadores [[IMG_1]], [[IMG_2]] etc. se existirem no HTML original.\n"
        "  * NÃO altere o gabarito nem reescreva o conteúdo factual sem solicitação explícita.\n"
    )

    mode_hint = (
        "\nMODO DE CORREÇÃO ATIVO: analise a Frente e o Verso HTML atuais, corrija quebras ruins, alternativas coladas, tags HTML sujas ou fórmulas sem MathJax (\\(...\\)/\\[...\\]), explique brevemente o que será melhorado e OBRIGATORIAMENTE emita o bloco ```anki_card_patch```.\n"
        if fix_mode
        else ""
    )

    prompt_text = (
        "Você é o Tutor Antigravity do Cerebrum para concursos (bancários e TI).\n"
        "REGRAS OBRIGATÓRIAS:\n"
        "- NÃO execute comandos, NÃO leia arquivos do disco e NÃO use nenhuma ferramenta.\n"
        "- Responda apenas com base no conhecimento consolidado e nos trechos do material fornecidos abaixo.\n"
        "- Responda em PT-BR de forma clara, objetiva e didática.\n"
        "- Para fórmulas matemáticas na sua explicação em Markdown, use $...$ (inline) ou $$...$$ (bloco) ou \\(...\\)/\\[...\\], e para valores monetários escreva normalmente (ex.: R$ 100,00).\n"
        "- Se houver alternativas, explique por que a resposta correta está certa e o erro das principais distratoras.\n"
        "- Ao final (se aplicável), cite exatamente o nome do PDF e a página recomendada para revisão.\n"
        f"{patch_rules}"
        f"{mode_hint}"
        f"{card_section}\n"
        "=== TRECHOS RECUPERADOS DO RAG ===\n"
        + ("\n\n".join(context_blocks) if context_blocks else "Nenhum trecho específico encontrado no índice FTS5.")
        + f"\n\n=== PEDIDO DO ALUNO ===\n{q_clean or 'Explique esta questão e indique onde revisar no PDF.'}\n"
    )

    try:
        answer = _ACP_CLIENT.prompt(
            prompt_text,
            model_id=selected_model,
            timeout=90.0,
            on_chunk=on_chunk,
        )
        if not answer:
            return {
                "ok": False,
                "answer": "",
                "sources": hits,
                "model": selected_model,
                "error": "Antigravity retornou resposta vazia.",
                "card_patch": None,
            }

        visible_answer, raw_patch = parse_card_patch(answer)
        final_patch: dict[str, Any] | None = None
        if raw_patch is not None:
            restored_total = 0
            f_html = raw_patch.get("front_html")
            b_html = raw_patch.get("back_html")
            if f_html is not None:
                f_html = sanitize_card_html(f_html)
                f_html, n_f = restore_image_placeholders(f_html, front_imgs)
                restored_total += n_f
            if b_html is not None:
                b_html = sanitize_card_html(b_html)
                b_html, n_b = restore_image_placeholders(b_html, back_imgs)
                restored_total += n_b
            if f_html or b_html:
                final_patch = {
                    "summary": raw_patch["summary"],
                    "front_html": f_html,
                    "back_html": b_html,
                    "restored_images": restored_total,
                }

        return {
            "ok": True,
            "answer": visible_answer or answer,
            "sources": hits,
            "model": selected_model,
            "error": "",
            "card_patch": final_patch,
        }
    except Exception as exc:
        return {
            "ok": False,
            "answer": "",
            "sources": hits,
            "model": selected_model,
            "error": str(exc),
            "card_patch": None,
        }
