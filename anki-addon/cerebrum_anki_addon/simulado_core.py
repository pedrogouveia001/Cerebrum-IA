"""Nucleo puro de Simulados com IA, correcao por banca, SQLite isolado e dashboard analitico."""

from __future__ import annotations

import html
import json
import random
import re
import sqlite3
import urllib.parse
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

from .analytics_core import extract_deck_and_discipline, extract_topic_from_tags
from .rag_core import prompt_simulado_ai, search_rag_chunks, strip_html, strip_injected_blocks
from .theme_ui import render_markdown_html

DEFAULT_SIMULADOS_DB = Path(__file__).resolve().parent / "simulados.db"

BANCAS_CONFIG: dict[str, dict[str, Any]] = {
    "Cesgranrio": {
        "style": "mc5",
        "penalty": False,
        "label": "Cesgranrio (A-E)",
        "style_prompt": (
            "Estilo Cesgranrio: enunciados claros, objetivos e contextualizados (sem pegadinhas gratuitas), "
            "5 alternativas plausiveis (A, B, C, D, E), apenas 1 correta e 4 distratoras tecnicamente coerentes."
        ),
    },
    "Cebraspe": {
        "style": "ce",
        "penalty": True,
        "label": "Cebraspe (Certo/Errado · Nota Liquida)",
        "style_prompt": (
            "Estilo Cebraspe (CESPE): cada item apresenta uma situacao-problema ou assertiva objetiva para julgamento "
            "como Certo ('C') ou Errado ('E'). Seja rigoroso com trocas sutis de competencia, prazo, excecao legal ou regra matematica."
        ),
    },
    "FGV": {
        "style": "mc5",
        "penalty": False,
        "label": "FGV (A-E · Casos Praticos)",
        "style_prompt": (
            "Estilo FGV: enunciados analiticos baseados em casos praticos ou interpretacao rigorosa de conceito/norma, "
            "5 alternativas (A, B, C, D, E) com distratores densos que exigem dominio do detalhe."
        ),
    },
    "FCC": {
        "style": "mc5",
        "penalty": False,
        "label": "FCC (A-E · Direta / Normativa)",
        "style_prompt": (
            "Estilo FCC: enunciados diretos com foco em letra de norma, definicoes precisas, calculo ou regra tecnica, "
            "5 alternativas equilibradas (A, B, C, D, E)."
        ),
    },
    "ANBIMA": {
        "style": "mc4",
        "penalty": False,
        "label": "ANBIMA (A-D · Nova CPA)",
        "style_prompt": (
            "Estilo ANBIMA (Nova CPA 2026): enunciados contextualizados em atendimento bancario/investimentos ou "
            "cenarios de arvore de decisao/dialogo (conduta do profissional ante suitability, Res. CVM 175, Res. CVM 30, "
            "PLD/Res. CVM 50, Codigo de Distribuicao ANBIMA e SFN). Use 4 alternativas equilibradas (A, B, C, D), "
            "apenas 1 correta e 3 distratoras plausiveis, sem pegadinhas artificiais."
        ),
    },
}

_PDF_HREF_RE = re.compile(r"""cerebrum_pdf\|([^|"'<>]+)\|(\d+)""", re.I)


def init_simulado_db(db_path: Path | str = DEFAULT_SIMULADOS_DB) -> sqlite3.Connection:
    """Abre conexao SQLite isolada e garante tabelas de simulados."""
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), timeout=10.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS simulados (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            deck TEXT NOT NULL,
            banca TEXT NOT NULL,
            question_style TEXT NOT NULL,
            mode TEXT NOT NULL,
            focus TEXT NOT NULL,
            model_id TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'in_progress',
            total_questions INTEGER NOT NULL DEFAULT 0,
            correct_count INTEGER NOT NULL DEFAULT 0,
            wrong_count INTEGER NOT NULL DEFAULT 0,
            blank_count INTEGER NOT NULL DEFAULT 0,
            raw_score REAL NOT NULL DEFAULT 0,
            net_score REAL NOT NULL DEFAULT 0,
            net_pct REAL NOT NULL DEFAULT 0,
            accuracy REAL NOT NULL DEFAULT 0,
            elapsed_sec INTEGER NOT NULL DEFAULT 0,
            time_limit_sec INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL,
            finished_at TEXT
        );

        CREATE TABLE IF NOT EXISTS simulado_questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            simulado_id INTEGER NOT NULL REFERENCES simulados(id) ON DELETE CASCADE,
            idx INTEGER NOT NULL,
            origin TEXT NOT NULL,
            source_card_id INTEGER,
            deck TEXT NOT NULL,
            discipline_key TEXT NOT NULL,
            discipline_label TEXT NOT NULL,
            topic_label TEXT NOT NULL,
            banca TEXT NOT NULL,
            question_style TEXT NOT NULL,
            stem TEXT NOT NULL,
            options_json TEXT NOT NULL,
            correct_option TEXT NOT NULL,
            explanation TEXT NOT NULL,
            source_pdf_path TEXT DEFAULT '',
            source_pdf_name TEXT DEFAULT '',
            source_pdf_page INTEGER DEFAULT 0,
            user_answer TEXT DEFAULT '',
            flagged INTEGER NOT NULL DEFAULT 0,
            is_correct INTEGER,
            time_spent_sec INTEGER NOT NULL DEFAULT 0,
            sent_to_anki INTEGER NOT NULL DEFAULT 0
        );

        CREATE INDEX IF NOT EXISTS idx_sim_q_sim ON simulado_questions(simulado_id, idx);
        CREATE INDEX IF NOT EXISTS idx_sim_q_disc ON simulado_questions(discipline_key);
        """
    )
    conn.commit()
    return conn


def _infer_scope(deck_name: str) -> str:
    low = (deck_name or "").lower()
    if "cpa" in low or "anbima" in low:
        return "cpa"
    if "banco do brasil" in low or "banc" in low:
        return "bancarios"
    if "ti" in low or "dados" in low or "software" in low or "redes" in low or "seguran" in low:
        return "ti"
    return "todos"


def collect_deck_catalog(col: Any) -> dict[str, Any]:
    """Extrai catalogos de baralhos raiz e disciplinas (chamado na main thread)."""
    decks_by_id: dict[int, str] = {}
    for item in col.decks.all_names_and_ids():
        did = int(item.id if hasattr(item, "id") else item["id"])
        name = str(item.name if hasattr(item, "name") else item["name"])
        decks_by_id[did] = name

    card_rows = col.db.all("SELECT c.id, c.did, c.reps, n.tags FROM cards c JOIN notes n ON n.id = c.nid")
    rev_rows = col.db.all("SELECT cid, ease FROM revlog")
    rev_by_card: dict[int, list[int]] = defaultdict(lambda: [0, 0])
    for cid_raw, ease_raw in rev_rows:
        st = rev_by_card[int(cid_raw)]
        st[0] += 1
        if int(ease_raw) >= 2:
            st[1] += 1

    deck_acc: dict[str, dict[str, Any]] = {}
    disc_acc: dict[str, dict[str, Any]] = {}

    for cid_raw, did_raw, _reps, _tags in card_rows:
        dname = decks_by_id.get(int(did_raw), "")
        if not dname or dname == "Padrão":
            continue
        root_deck, disc_key, disc_label = extract_deck_and_discipline(dname)
        dk_st = deck_acc.setdefault(root_deck, {"key": root_deck, "label": root_deck, "total_cards": 0})
        dk_st["total_cards"] += 1

        ds = disc_acc.setdefault(
            disc_key,
            {
                "key": disc_key,
                "label": disc_label,
                "deck": root_deck,
                "total_cards": 0,
                "reviews": 0,
                "correct": 0,
            },
        )
        ds["total_cards"] += 1
        r_tot, r_cor = rev_by_card.get(int(cid_raw), (0, 0))
        ds["reviews"] += r_tot
        ds["correct"] += r_cor

    decks_list = sorted(deck_acc.values(), key=lambda x: (-x["total_cards"], x["label"].lower()))
    discs_list = []
    for ds in disc_acc.values():
        revs = ds.pop("reviews")
        cor = ds.pop("correct")
        ds["reviews"] = revs
        ds["accuracy"] = round(100.0 * cor / revs, 1) if revs else None
        discs_list.append(ds)
    discs_list.sort(key=lambda x: (x["deck"].lower(), x["label"].lower()))
    return {"decks": decks_list, "disciplines": discs_list}


def extract_card_seeds(
    col: Any,
    deck_filter: str = "ALL",
    disc_keys: list[str] | None = None,
    focus: str = "geral",
    max_seeds: int = 160,
) -> list[dict[str, Any]]:
    """Extrai cards-semente serializaveis para geracao/extracao sem tocar em col em background."""
    decks_by_id: dict[int, str] = {}
    for item in col.decks.all_names_and_ids():
        did = int(item.id if hasattr(item, "id") else item["id"])
        name = str(item.name if hasattr(item, "name") else item["name"])
        decks_by_id[did] = name

    disc_set = {k for k in (disc_keys or []) if k}
    rev_rows = col.db.all("SELECT cid, ease FROM revlog")
    rev_by_card: dict[int, list[int]] = defaultdict(lambda: [0, 0])
    for cid_raw, ease_raw in rev_rows:
        st = rev_by_card[int(cid_raw)]
        st[0] += 1
        if int(ease_raw) >= 2:
            st[1] += 1

    rows = col.db.all(
        "SELECT c.id, c.did, c.queue, n.flds, n.tags "
        "FROM cards c JOIN notes n ON n.id = c.nid WHERE c.queue != -1"
    )

    by_disc: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for cid_raw, did_raw, _queue, flds_raw, tags_raw in rows:
        dname = decks_by_id.get(int(did_raw), "")
        if not dname:
            continue
        root_deck, disc_key, disc_label = extract_deck_and_discipline(dname)
        if deck_filter and deck_filter != "ALL" and root_deck != deck_filter:
            continue
        if disc_set and disc_key not in disc_set:
            continue
        fields = str(flds_raw or "").split("\x1f")
        front_html = fields[0] if len(fields) > 0 else ""
        back_html = fields[1] if len(fields) > 1 else ""
        front_txt = strip_html(front_html)
        if len(front_txt) < 18:
            continue
        back_txt = strip_html(strip_injected_blocks(back_html))
        _, topic_label = extract_topic_from_tags(str(tags_raw or ""))
        revs, cor = rev_by_card.get(int(cid_raw), (0, 0))
        acc = (100.0 * cor / revs) if revs else None
        by_disc[disc_key].append(
            {
                "card_id": int(cid_raw),
                "deck": root_deck,
                "discipline_key": disc_key,
                "discipline_label": disc_label,
                "topic_label": topic_label,
                "front_text": front_txt[:1500],
                "back_text": back_txt[:900],
                "front_html": front_html,
                "back_html": back_html,
                "reviews": revs,
                "acc": acc,
            }
        )

    out: list[dict[str, Any]] = []
    if not by_disc:
        return out
    per_disc_cap = max(8, (max_seeds // max(1, len(by_disc))) + 4)
    rng = random.Random()
    for _dk, items in by_disc.items():
        if focus == "fracos":
            # Prioriza cards com pior desempenho historico, mantendo pequena aleatoriedade
            items.sort(
                key=lambda x: (
                    x["acc"] is None,
                    x["acc"] if x["acc"] is not None else 999.0,
                    -x["reviews"],
                )
            )
            head = items[: per_disc_cap * 2]
            rng.shuffle(head)
            picked = sorted(head[:per_disc_cap], key=lambda x: (x["acc"] is None, x["acc"] or 999.0))
        else:
            rng.shuffle(items)
            picked = items[:per_disc_cap]
        out.extend(picked)
    return out[:max_seeds]


def _clean_html_to_lines(raw_html: str) -> str:
    txt = re.sub(r"</?(?:div|p|li|tr|h[1-6]|br)\b[^>]*>", "\n", raw_html or "", flags=re.I)
    txt = re.sub(r"<[^>]+>", " ", txt)
    txt = html.unescape(txt)
    txt = re.sub(r"[ \t]+", " ", txt)
    txt = re.sub(r"\n[ \t]+", "\n", txt)
    return re.sub(r"\n{3,}", "\n\n", txt).strip()


def _extract_pdf_source_from_back(back_html: str) -> tuple[str, str, int]:
    m = _PDF_HREF_RE.search(back_html or "")
    if not m:
        return "", "", 0
    raw_path = urllib.parse.unquote(m.group(1))
    page = max(1, int(m.group(2) or 1))
    return raw_path, Path(raw_path).name, page


def parse_anki_card_to_mc(front_html: str, back_html: str) -> dict[str, Any] | None:
    """Converte um card do Anki com alternativas A-E em questao estruturada (ignora cards com <img>)."""
    if "<img" in (front_html or "").lower() or "<img" in (back_html or "").lower():
        return None
    text = _clean_html_to_lines(front_html or "")
    if len(text) < 25:
        return None

    # Detecta alternativas como linhas A) ..., A. ..., ou linha isolada "A" seguida do texto
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    stem_lines: list[str] = []
    options: dict[str, str] = {}
    current_letter: str | None = None

    i = 0
    while i < len(lines):
        ln = lines[i]
        m_solo = re.match(r"^([A-E])$", ln)
        if m_solo and i + 1 < len(lines):
            letter = m_solo.group(1)
            if letter not in options:
                current_letter = letter
                options[letter] = lines[i + 1].strip()
                i += 2
                continue
        m_inline = re.match(r"^([A-E])\s*[\)\.\-:]\s+(.+)$", ln)
        if m_inline:
            letter = m_inline.group(1)
            if letter not in options:
                current_letter = letter
                options[letter] = m_inline.group(2).strip()
                i += 1
                continue
        if current_letter is None:
            stem_lines.append(ln)
        else:
            options[current_letter] = (options[current_letter] + " " + ln).strip()
        i += 1

    if not ("A" in options and "B" in options and "C" in options and "D" in options):
        return None
    stem = "\n".join(stem_lines).strip()
    if len(stem) < 12:
        return None

    pdf_path, pdf_name, pdf_page = _extract_pdf_source_from_back(back_html or "")
    back_clean = _clean_html_to_lines(strip_injected_blocks(back_html or ""))
    if not back_clean:
        return None

    m_ans = re.search(
        r"(?:gabarito|resposta|alternativa|letra)\s*[:\-]?\s*([A-E])\b|^\s*([A-E])\s*(?:[\)\.\-]|$)",
        back_clean,
        flags=re.I | re.M,
    )
    if not m_ans:
        return None
    correct = (m_ans.group(1) or m_ans.group(2) or "").upper()
    if correct not in options:
        return None

    return {
        "question_style": "mc5" if "E" in options else "mc4",
        "stem": stem,
        "options": options,
        "correct_option": correct,
        "explanation": back_clean[:1800],
        "source_pdf_path": pdf_path,
        "source_pdf_name": pdf_name,
        "source_pdf_page": pdf_page,
    }


def _extract_json_block(raw_text: str) -> Any:
    txt = (raw_text or "").strip()
    m_fence = re.search(r"```(?:json)?\s*([\s\S]*?)```", txt, flags=re.I)
    if m_fence:
        candidate = m_fence.group(1).strip()
        try:
            return json.loads(candidate)
        except Exception:
            pass
    first_brace = txt.find("{")
    last_brace = txt.rfind("}")
    if first_brace != -1 and last_brace > first_brace:
        try:
            return json.loads(txt[first_brace : last_brace + 1])
        except Exception:
            pass
    first_br = txt.find("[")
    last_br = txt.rfind("]")
    if first_br != -1 and last_br > first_br:
        try:
            return json.loads(txt[first_br : last_br + 1])
        except Exception:
            pass
    return None


def parse_generated_questions_json(raw_text: str, question_style: str) -> list[dict[str, Any]]:
    """Extrai e valida questoes JSON retornadas pela IA para mc5 (A-E) ou ce (C/E)."""
    parsed = _extract_json_block(raw_text)
    if isinstance(parsed, dict):
        items = parsed.get("questions") or parsed.get("questoes") or parsed.get("items") or []
    elif isinstance(parsed, list):
        items = parsed
    else:
        return []
    if not isinstance(items, list):
        return []

    out: list[dict[str, Any]] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        stem = str(item.get("stem") or item.get("enunciado") or "").strip()
        explanation = str(item.get("explanation") or item.get("justificativa") or item.get("comentario") or "").strip()
        topic = str(item.get("topic") or item.get("assunto") or "").strip()
        raw_ans = str(item.get("correct_option") or item.get("gabarito") or "").strip().upper()
        if not stem or not explanation:
            continue

        if question_style == "ce":
            if raw_ans in ("CERTO", "C", "TRUE", "V"):
                correct = "C"
            elif raw_ans in ("ERRADO", "E", "FALSE", "F"):
                correct = "E"
            else:
                continue
            options = {"C": "Certo", "E": "Errado"}
        else:
            expected_keys = ("A", "B", "C", "D") if question_style == "mc4" else ("A", "B", "C", "D", "E")
            raw_opts = item.get("options") or item.get("alternativas") or {}
            if not isinstance(raw_opts, dict):
                continue
            norm_opts: dict[str, str] = {}
            for k in expected_keys:
                val = raw_opts.get(k) or raw_opts.get(k.lower())
                if val is not None and str(val).strip():
                    norm_opts[k] = str(val).strip()
            if not all(k in norm_opts for k in expected_keys):
                continue
            if raw_ans not in norm_opts:
                continue
            correct = raw_ans
            options = norm_opts

        out.append(
            {
                "topic": topic,
                "stem": stem,
                "options": options,
                "correct_option": correct,
                "explanation": explanation,
            }
        )
    return out


def _allocate_counts(disc_keys: list[str], total: int) -> dict[str, int]:
    counts = {k: 0 for k in disc_keys}
    for i in range(total):
        counts[disc_keys[i % len(disc_keys)]] += 1
    return {k: v for k, v in counts.items() if v > 0}


def _default_ai_call(prompt: str, model_id: str, reset_before: bool) -> str:
    return prompt_simulado_ai(prompt, model_id=model_id, timeout=120.0, reset_before=reset_before)


def _build_batch_prompt(
    banca: str,
    question_style: str,
    discipline_label: str,
    deck_name: str,
    batch_n: int,
    seeds: list[dict[str, Any]],
    rag_hits: list[dict[str, Any]],
    existing_stems: list[str],
    retry_strict: bool = False,
) -> str:
    cfg = BANCAS_CONFIG.get(banca, BANCAS_CONFIG["Cesgranrio"])
    seed_lines = []
    for idx, s in enumerate(seeds[:6], 1):
        seed_lines.append(
            f"[Card {idx} | Assunto: {s.get('topic_label') or 'Geral'}]\n"
            f"Frente: {s['front_text'][:450]}\n"
            f"Gabarito/Verso: {s['back_text'][:250]}"
        )
    rag_lines = []
    for idx, h in enumerate(rag_hits[:3], 1):
        rag_lines.append(
            f"[PDF {idx}: {h['filename']} | p.{h['page']}]\n{h['content'][:650]}"
        )
    avoid = ""
    if existing_stems:
        avoid = "\nEVITE repetir ideias ja usadas nestes enunciados:\n- " + "\n- ".join(existing_stems[-6:])

    if question_style == "ce":
        schema_example = (
            '{"questions":[{"topic":"Nome curto do assunto","stem":"Texto do item para julgar...",'
            '"options":{"C":"Certo","E":"Errado"},"correct_option":"C","explanation":"Justificativa objetiva com $formulas$ se necessario."}]}'
        )
    elif question_style == "mc4":
        schema_example = (
            '{"questions":[{"topic":"Nome curto do assunto","stem":"Enunciado contextualizado ou cenario de arvore de decisao...",'
            '"options":{"A":"...","B":"...","C":"...","D":"..."},'
            '"correct_option":"B","explanation":"Porque B esta certa e porque A, C, D estao erradas."}]}'
        )
    else:
        schema_example = (
            '{"questions":[{"topic":"Nome curto do assunto","stem":"Enunciado completo...",'
            '"options":{"A":"...","B":"...","C":"...","D":"...","E":"..."},'
            '"correct_option":"B","explanation":"Porque B esta certa e porque A, C, D, E estao erradas."}]}'
        )

    anbima_extra = (
        "- Para ANBIMA (Nova CPA), inclua pelo menos 1 cenario pratico estilo arvore de decisao/dialogo "
        "quando gerar lote de 3+ questoes.\n"
        if banca == "ANBIMA"
        else ""
    )

    strict_note = (
        "\nATENCAO: Na tentativa anterior o JSON veio invalido. Responda EXCLUSIVAMENTE com JSON valido."
        if retry_strict
        else ""
    )

    return (
        f"Voce e uma banca elaboradora especialista em concursos ({banca}) criando um simulado inedito.\n"
        f"Disciplina: {discipline_label} (Baralho: {deck_name}).\n"
        f"Gere EXATAMENTE {batch_n} questoes ineditas.\n"
        f"{cfg['style_prompt']}\n"
        "REGRAS OBRIGATORIAS:\n"
        f"{anbima_extra}"
        "- NAO execute comandos, NAO leia arquivos nem use ferramentas.\n"
        "- Ancore os conceitos nos CARDS-SEMENTE e nos TRECHOS DOS PDFs abaixo; nao invente normas revogadas.\n"
        "- Escreva em PT-BR claro. Se usar formulas matematicas, use $...$ (inline) ou $$...$$ (bloco); para dinheiro use R$ 100,00.\n"
        "- Confira contas e gabarito antes de escrever o JSON.\n"
        "- Responda APENAS com um JSON valido exatamente neste formato:\n"
        f"{schema_example}\n"
        f"{strict_note}{avoid}\n\n"
        "=== CARDS-SEMENTE DO ALUNO ===\n"
        + ("\n\n".join(seed_lines) if seed_lines else "(Sem cards-semente especificos; use os PDFs e a disciplina)")
        + "\n\n=== TRECHOS DE APOIO DOS PDFs ===\n"
        + ("\n\n".join(rag_lines) if rag_lines else "(Sem trechos extras no indice)")
    )


def create_simulado(
    db_path: Path | str,
    title: str,
    deck: str,
    banca: str,
    question_style: str,
    mode: str,
    focus: str,
    model_id: str,
    questions: list[dict[str, Any]],
    time_limit_sec: int = 0,
) -> int:
    """Persiste um novo simulado e suas questoes no simulados.db."""
    now = datetime.now().isoformat(timespec="seconds")
    conn = init_simulado_db(db_path)
    try:
        cur = conn.execute(
            """
            INSERT INTO simulados (
                title, deck, banca, question_style, mode, focus, model_id,
                status, total_questions, blank_count, time_limit_sec, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, 'in_progress', ?, ?, ?, ?)
            """,
            (
                title,
                deck,
                banca,
                question_style,
                mode,
                focus,
                model_id,
                len(questions),
                len(questions),
                int(time_limit_sec or 0),
                now,
            ),
        )
        sim_id = int(cur.lastrowid)
        for idx, q in enumerate(questions, 1):
            conn.execute(
                """
                INSERT INTO simulado_questions (
                    simulado_id, idx, origin, source_card_id, deck,
                    discipline_key, discipline_label, topic_label, banca,
                    question_style, stem, options_json, correct_option, explanation,
                    source_pdf_path, source_pdf_name, source_pdf_page
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    sim_id,
                    idx,
                    q.get("origin", "ia"),
                    q.get("source_card_id"),
                    q.get("deck", deck),
                    q.get("discipline_key", ""),
                    q.get("discipline_label", ""),
                    q.get("topic_label", "Geral"),
                    banca,
                    q.get("question_style", question_style),
                    q["stem"],
                    json.dumps(q["options"], ensure_ascii=False),
                    q["correct_option"],
                    q["explanation"],
                    q.get("source_pdf_path", ""),
                    q.get("source_pdf_name", ""),
                    int(q.get("source_pdf_page") or 0),
                ),
            )
        conn.commit()
        return sim_id
    finally:
        conn.close()


def generate_simulado_questions(
    seeds: list[dict[str, Any]],
    banca: str,
    total_questions: int,
    mode: str = "ia",
    focus: str = "geral",
    model_id: str = "",
    rag_db_path: Path | None = None,
    on_progress: Callable[[int, int, str], None] | None = None,
    cancel_event: Any = None,
    ai_fn: Callable[[str, str, bool], str] | None = None,
) -> list[dict[str, Any]]:
    """Gera/monta a lista de questoes por lotes respeitando banca, modo e cancelamento."""
    banca_cfg = BANCAS_CONFIG.get(banca, BANCAS_CONFIG["Cesgranrio"])
    q_style = banca_cfg["style"]
    caller = ai_fn or _default_ai_call

    total_n = max(1, min(70, int(total_questions)))
    seeds_by_disc: dict[str, list[dict[str, Any]]] = defaultdict(list)
    disc_meta: dict[str, tuple[str, str]] = {}
    for s in seeds:
        dk = s["discipline_key"]
        seeds_by_disc[dk].append(s)
        disc_meta[dk] = (s["deck"], s["discipline_label"])

    disc_keys = list(seeds_by_disc.keys())
    if not disc_keys:
        raise ValueError("Nenhuma questão ou semente encontrada para as disciplinas selecionadas.")

    alloc = _allocate_counts(disc_keys, total_n)
    generated: list[dict[str, Any]] = []
    used_card_ids: set[int] = set()
    first_ai_call = True

    def report(msg: str) -> None:
        if on_progress:
            on_progress(len(generated), total_n, msg)

    def cancelled() -> bool:
        return bool(cancel_event is not None and cancel_event.is_set())

    for dk, target_cnt in alloc.items():
        if cancelled():
            raise RuntimeError("Geração cancelada pelo usuário.")
        d_deck, d_label = disc_meta[dk]
        d_seeds = seeds_by_disc[dk]

        # Decide split Anki vs IA dentro da disciplina
        anki_target = 0
        if mode == "anki":
            anki_target = target_cnt
        elif mode == "misto":
            anki_target = target_cnt // 2

        anki_added = 0
        if anki_target > 0 and q_style in ("mc5", "mc4"):
            for s in d_seeds:
                if anki_added >= anki_target:
                    break
                if s["card_id"] in used_card_ids:
                    continue
                parsed = parse_anki_card_to_mc(s.get("front_html", ""), s.get("back_html", ""))
                if not parsed or parsed.get("question_style") != q_style:
                    continue
                used_card_ids.add(s["card_id"])
                generated.append(
                    {
                        "origin": "anki",
                        "source_card_id": s["card_id"],
                        "deck": d_deck,
                        "discipline_key": dk,
                        "discipline_label": d_label,
                        "topic_label": s.get("topic_label") or "Geral",
                        "question_style": q_style,
                        "stem": parsed["stem"],
                        "options": parsed["options"],
                        "correct_option": parsed["correct_option"],
                        "explanation": parsed["explanation"],
                        "source_pdf_path": parsed["source_pdf_path"],
                        "source_pdf_name": parsed["source_pdf_name"],
                        "source_pdf_page": parsed["source_pdf_page"],
                    }
                )
                anki_added += 1
                report(f"Selecionada questão do Anki ({d_label})")

        ai_needed = target_cnt - anki_added
        if mode == "anki" and ai_needed > 0:
            # Se nao houver alternativas parseaveis suficientes no Anki, completa com IA apenas se mode != anki
            report(f"Aviso: {d_label} possui {anki_added}/{target_cnt} cards múltipla-escolha sem imagem")
            continue

        existing_stems: list[str] = []
        offset = 0
        while ai_needed > 0:
            if cancelled():
                raise RuntimeError("Geração cancelada pelo usuário.")
            batch_n = min(5, ai_needed)
            batch_seeds = d_seeds[offset : offset + 6] or d_seeds[:6]
            offset = (offset + 4) % max(1, len(d_seeds))

            rag_query_txt = f"{d_label} " + " ".join(s["front_text"][:160] for s in batch_seeds[:2])
            try:
                rag_hits = search_rag_chunks(
                    rag_query_txt,
                    scope=_infer_scope(d_deck),
                    db_path=rag_db_path,
                    limit=3,
                    deck_name=dk,
                )
            except Exception:
                rag_hits = []

            report(f"Gerando {batch_n} questão(ões) de {d_label} ({banca})...")
            prompt = _build_batch_prompt(
                banca=banca,
                question_style=q_style,
                discipline_label=d_label,
                deck_name=d_deck,
                batch_n=batch_n,
                seeds=batch_seeds,
                rag_hits=rag_hits,
                existing_stems=existing_stems,
            )
            raw_reply = caller(prompt, model_id, first_ai_call)
            first_ai_call = False
            parsed_batch = parse_generated_questions_json(raw_reply, q_style)

            if not parsed_batch:
                report(f"Reajustando JSON de {d_label}...")
                retry_prompt = _build_batch_prompt(
                    banca=banca,
                    question_style=q_style,
                    discipline_label=d_label,
                    deck_name=d_deck,
                    batch_n=batch_n,
                    seeds=batch_seeds,
                    rag_hits=rag_hits,
                    existing_stems=existing_stems,
                    retry_strict=True,
                )
                raw_reply = caller(retry_prompt, model_id, False)
                parsed_batch = parse_generated_questions_json(raw_reply, q_style)

            if not parsed_batch:
                raise RuntimeError(f"Não foi possível gerar questões válidas para {d_label}.")

            top_hit = rag_hits[0] if rag_hits else None
            seed_topic = (batch_seeds[0].get("topic_label") if batch_seeds else "") or "Geral"
            for item in parsed_batch[:batch_n]:
                existing_stems.append(item["stem"][:110])
                generated.append(
                    {
                        "origin": "ia",
                        "source_card_id": batch_seeds[0]["card_id"] if batch_seeds else None,
                        "deck": d_deck,
                        "discipline_key": dk,
                        "discipline_label": d_label,
                        "topic_label": item["topic"] or seed_topic,
                        "question_style": q_style,
                        "stem": item["stem"],
                        "options": item["options"],
                        "correct_option": item["correct_option"],
                        "explanation": item["explanation"],
                        "source_pdf_path": top_hit["file_path"] if top_hit else "",
                        "source_pdf_name": top_hit["filename"] if top_hit else "",
                        "source_pdf_page": int(top_hit["page"]) if top_hit else 0,
                    }
                )
                ai_needed -= 1
            report(f"Concluído lote de {d_label} ({len(generated)}/{total_n})")

    if not generated:
        raise RuntimeError("Nenhuma questão pôde ser montada com os filtros escolhidos.")
    return generated


def get_simulado(db_path: Path | str, simulado_id: int) -> dict[str, Any] | None:
    conn = init_simulado_db(db_path)
    try:
        srow = conn.execute("SELECT * FROM simulados WHERE id = ?", (int(simulado_id),)).fetchone()
        if srow is None:
            return None
        sim = dict(srow)
        qrows = conn.execute(
            "SELECT * FROM simulado_questions WHERE simulado_id = ? ORDER BY idx ASC",
            (int(simulado_id),),
        ).fetchall()
        questions = []
        for qr in qrows:
            qd = dict(qr)
            try:
                qd["options"] = json.loads(qd.pop("options_json") or "{}")
            except Exception:
                qd["options"] = {}
            qd["flagged"] = bool(qd.get("flagged"))
            qd["sent_to_anki"] = bool(qd.get("sent_to_anki"))
            questions.append(qd)
        sim["questions"] = questions
        return sim
    finally:
        conn.close()


def save_question_answer(
    db_path: Path | str,
    question_id: int,
    user_answer: str,
    time_spent_sec: int | None = None,
) -> None:
    ans = (user_answer or "").strip().upper()
    conn = init_simulado_db(db_path)
    try:
        if time_spent_sec is not None:
            conn.execute(
                "UPDATE simulado_questions SET user_answer = ?, time_spent_sec = ? WHERE id = ?",
                (ans, max(0, int(time_spent_sec)), int(question_id)),
            )
        else:
            conn.execute(
                "UPDATE simulado_questions SET user_answer = ? WHERE id = ?",
                (ans, int(question_id)),
            )
        conn.commit()
    finally:
        conn.close()


def toggle_question_flag(db_path: Path | str, question_id: int, flagged: bool) -> None:
    conn = init_simulado_db(db_path)
    try:
        conn.execute(
            "UPDATE simulado_questions SET flagged = ? WHERE id = ?",
            (1 if flagged else 0, int(question_id)),
        )
        conn.commit()
    finally:
        conn.close()


def finish_simulado(db_path: Path | str, simulado_id: int, elapsed_sec: int) -> dict[str, Any] | None:
    now = datetime.now().isoformat(timespec="seconds")
    conn = init_simulado_db(db_path)
    try:
        srow = conn.execute("SELECT * FROM simulados WHERE id = ?", (int(simulado_id),)).fetchone()
        if srow is None:
            return None
        banca = str(srow["banca"])
        has_penalty = bool(BANCAS_CONFIG.get(banca, {}).get("penalty", False))
        qrows = conn.execute(
            "SELECT id, user_answer, correct_option FROM simulado_questions WHERE simulado_id = ?",
            (int(simulado_id),),
        ).fetchall()

        total = len(qrows)
        correct = 0
        wrong = 0
        blank = 0
        for qr in qrows:
            ans = str(qr["user_answer"] or "").strip().upper()
            cor = str(qr["correct_option"] or "").strip().upper()
            if not ans:
                blank += 1
                is_ok = None
            elif ans == cor:
                correct += 1
                is_ok = 1
            else:
                wrong += 1
                is_ok = 0
            conn.execute("UPDATE simulado_questions SET is_correct = ? WHERE id = ?", (is_ok, int(qr["id"])))

        raw_score = float(correct)
        net_score = float(correct - wrong) if has_penalty else float(correct)
        net_pct = round(100.0 * net_score / total, 1) if total else 0.0
        acc = round(100.0 * correct / total, 1) if total else 0.0

        conn.execute(
            """
            UPDATE simulados SET
                status = 'completed',
                total_questions = ?,
                correct_count = ?,
                wrong_count = ?,
                blank_count = ?,
                raw_score = ?,
                net_score = ?,
                net_pct = ?,
                accuracy = ?,
                elapsed_sec = ?,
                finished_at = ?
            WHERE id = ?
            """,
            (
                total,
                correct,
                wrong,
                blank,
                raw_score,
                net_score,
                net_pct,
                acc,
                max(0, int(elapsed_sec or 0)),
                now,
                int(simulado_id),
            ),
        )
        conn.commit()
    finally:
        conn.close()
    return get_simulado(db_path, simulado_id)


def delete_simulado(db_path: Path | str, simulado_id: int) -> None:
    conn = init_simulado_db(db_path)
    try:
        conn.execute("DELETE FROM simulados WHERE id = ?", (int(simulado_id),))
        conn.commit()
    finally:
        conn.close()


def mark_question_sent_to_anki(db_path: Path | str, question_id: int) -> None:
    conn = init_simulado_db(db_path)
    try:
        conn.execute("UPDATE simulado_questions SET sent_to_anki = 1 WHERE id = ?", (int(question_id),))
        conn.commit()
    finally:
        conn.close()


def build_anki_card_fields_from_question(q: dict[str, Any]) -> tuple[str, str, list[str]]:
    """Formata Frente, Verso (MathJax + PDF) e tags padrao Cerebrum.IA para envio ao Anki."""
    stem_html = render_markdown_html(str(q.get("stem") or ""), dark=False)
    opts = q.get("options") or {}
    opt_rows = []
    for k in ("A", "B", "C", "D", "E") if q.get("question_style") != "ce" else ("C", "E"):
        if k in opts and k not in {r[0] for r in opt_rows}:
            opt_rows.append((k, str(opts[k])))

    opts_html = "".join(
        f'<div><div>{html.escape(k)}</div><div>{render_markdown_html(v, dark=False)}</div></div>'
        for k, v in opt_rows
    )
    front_html = f"<div>{stem_html}</div>{opts_html}"

    correct = str(q.get("correct_option") or "").upper()
    cor_label = "Certo (C)" if (q.get("question_style") == "ce" and correct == "C") else (
        "Errado (E)" if (q.get("question_style") == "ce" and correct == "E") else correct
    )
    expl_html = render_markdown_html(str(q.get("explanation") or ""), dark=False)
    pdf_html = ""
    pdf_path = str(q.get("source_pdf_path") or "").strip()
    pdf_name = str(q.get("source_pdf_name") or "").strip()
    pdf_page = int(q.get("source_pdf_page") or 0)
    if pdf_path and pdf_name and pdf_page > 0:
        enc = urllib.parse.quote(pdf_path, safe="")
        pdf_html = (
            '<div class="cerebrum-pdf-ref" style="margin-top:10px;padding:8px 12px;'
            'border-radius:8px;font-size:12px;">'
            f'Fonte RAG: <a href="#" onclick="pycmd(\'cerebrum_pdf|{enc}|{pdf_page}\');return false;">'
            f"{html.escape(pdf_name)} (p. {pdf_page})</a></div>"
        )
    back_html = f"<div><b>Gabarito: {html.escape(cor_label)}</b></div><div style=\"margin-top:8px;\">{expl_html}</div>{pdf_html}"

    topic_slug = re.sub(r"[^a-z0-9]+", "_", str(q.get("topic_label") or "simulado").lower()).strip("_") or "simulado"
    banca_slug = re.sub(r"[^a-z0-9]+", "_", str(q.get("banca") or "").lower()).strip("_") or "ia"
    tags = ["simulado_ia", f"banca::{banca_slug}", f"tema::{topic_slug}"]
    return front_html, back_html, tags


def compute_simulado_dashboard(
    db_path: Path | str = DEFAULT_SIMULADOS_DB,
    banca_filter: str = "ALL",
    disc_filter: str = "ALL",
) -> dict[str, Any]:
    """Calcula KPIs, evolucao, breakdown por banca/disciplina, pontos fracos e historico."""
    conn = init_simulado_db(db_path)
    try:
        sims = [dict(r) for r in conn.execute("SELECT * FROM simulados ORDER BY created_at ASC, id ASC").fetchall()]
        qs = [dict(r) for r in conn.execute("SELECT * FROM simulado_questions ORDER BY simulado_id ASC, idx ASC").fetchall()]
    finally:
        conn.close()

    available_bancas = sorted({s["banca"] for s in sims if s.get("banca")})
    disc_lookup: dict[str, str] = {}
    qs_by_sim: dict[int, list[dict[str, Any]]] = defaultdict(list)
    for q in qs:
        qs_by_sim[int(q["simulado_id"])].append(q)
        if q.get("discipline_key"):
            disc_lookup[q["discipline_key"]] = q.get("discipline_label") or q["discipline_key"]

    available_disciplines = sorted(
        [{"key": k, "label": v} for k, v in disc_lookup.items()],
        key=lambda x: x["label"].lower(),
    )

    filtered_sims: list[dict[str, Any]] = []
    for s in sims:
        if banca_filter != "ALL" and s["banca"] != banca_filter:
            continue
        s_qs = qs_by_sim.get(int(s["id"]), [])
        if disc_filter != "ALL":
            s_qs = [q for q in s_qs if q["discipline_key"] == disc_filter]
            if not s_qs:
                continue
        filtered_sims.append((s, s_qs))  # type: ignore[arg-type]

    completed_timeline: list[dict[str, Any]] = []
    history_rows: list[dict[str, Any]] = []
    banca_agg: dict[str, dict[str, Any]] = {}
    disc_agg: dict[str, dict[str, Any]] = {}
    topic_agg: dict[tuple[str, str], dict[str, Any]] = {}

    total_q_done = 0
    total_correct = 0
    total_wrong = 0
    total_blank = 0
    total_elapsed = 0
    net_pct_list: list[float] = []
    acc_list: list[float] = []

    for s, s_qs in filtered_sims:  # type: ignore[misc]
        tot = len(s_qs)
        has_penalty = bool(BANCAS_CONFIG.get(s["banca"], {}).get("penalty", False))
        cor = sum(1 for q in s_qs if q.get("is_correct") == 1)
        wrg = sum(1 for q in s_qs if q.get("is_correct") == 0)
        blk = tot - cor - wrg
        acc = round(100.0 * cor / tot, 1) if tot else 0.0
        net_s = float(cor - wrg) if has_penalty else float(cor)
        net_pct = round(100.0 * net_s / tot, 1) if tot else 0.0

        # Tempo proporcional caso filtrado por disciplina
        full_n = max(1, int(s.get("total_questions") or tot))
        sim_elapsed = int(s.get("elapsed_sec") or 0)
        q_elapsed = sum(int(q.get("time_spent_sec") or 0) for q in s_qs)
        eff_elapsed = q_elapsed if (disc_filter != "ALL" and q_elapsed > 0) else (
            int(round(sim_elapsed * (tot / full_n))) if disc_filter != "ALL" else sim_elapsed
        )

        hist_item = {
            "id": int(s["id"]),
            "title": s["title"],
            "deck": s["deck"],
            "banca": s["banca"],
            "mode": s["mode"],
            "status": s["status"],
            "total_questions": tot,
            "correct": cor,
            "wrong": wrg,
            "blank": blk,
            "accuracy": acc,
            "net_score": net_s,
            "net_pct": net_pct,
            "elapsed_sec": eff_elapsed,
            "created_at": s["created_at"],
            "finished_at": s.get("finished_at") or "",
        }
        history_rows.append(hist_item)

        if s["status"] == "completed" and tot > 0:
            completed_timeline.append(hist_item)
            total_q_done += tot
            total_correct += cor
            total_wrong += wrg
            total_blank += blk
            total_elapsed += eff_elapsed
            acc_list.append(acc)
            net_pct_list.append(net_pct)

            ba = banca_agg.setdefault(
                s["banca"],
                {"banca": s["banca"], "simulados": 0, "questions": 0, "correct": 0, "wrong": 0, "net_pct_sum": 0.0},
            )
            ba["simulados"] += 1
            ba["questions"] += tot
            ba["correct"] += cor
            ba["wrong"] += wrg
            ba["net_pct_sum"] += net_pct

            for q in s_qs:
                dk = q["discipline_key"]
                dl = q["discipline_label"] or dk
                da = disc_agg.setdefault(
                    dk,
                    {"key": dk, "label": dl, "questions": 0, "correct": 0, "wrong": 0, "blank": 0, "time_sec": 0},
                )
                da["questions"] += 1
                if q.get("is_correct") == 1:
                    da["correct"] += 1
                elif q.get("is_correct") == 0:
                    da["wrong"] += 1
                else:
                    da["blank"] += 1
                da["time_sec"] += int(q.get("time_spent_sec") or 0)

                tp_lbl = q.get("topic_label") or "Geral"
                ta = topic_agg.setdefault(
                    (dk, tp_lbl),
                    {"discipline_key": dk, "discipline": dl, "topic": tp_lbl, "questions": 0, "correct": 0, "wrong": 0},
                )
                ta["questions"] += 1
                if q.get("is_correct") == 1:
                    ta["correct"] += 1
                elif q.get("is_correct") == 0:
                    ta["wrong"] += 1

    completed_cnt = len(completed_timeline)
    avg_acc = round(100.0 * total_correct / total_q_done, 1) if total_q_done else None
    avg_net_pct = round(sum(net_pct_list) / len(net_pct_list), 1) if net_pct_list else None
    avg_time_q = round(total_elapsed / total_q_done, 1) if (total_q_done and total_elapsed > 0) else None
    best_acc = round(max(acc_list), 1) if acc_list else None

    delta_last_pp: float | None = None
    if len(completed_timeline) >= 2:
        prev_avg = sum(x["accuracy"] for x in completed_timeline[:-1]) / (len(completed_timeline) - 1)
        delta_last_pp = round(completed_timeline[-1]["accuracy"] - prev_avg, 1)

    by_banca = []
    for b in banca_agg.values():
        b_acc = round(100.0 * b["correct"] / b["questions"], 1) if b["questions"] else None
        b_net = round(b["net_pct_sum"] / b["simulados"], 1) if b["simulados"] else None
        by_banca.append(
            {
                "banca": b["banca"],
                "simulados": b["simulados"],
                "questions": b["questions"],
                "correct": b["correct"],
                "wrong": b["wrong"],
                "accuracy": b_acc,
                "net_pct": b_net,
            }
        )
    by_banca.sort(key=lambda x: (-x["simulados"], x["banca"]))

    by_discipline = []
    for d in disc_agg.values():
        d_acc = round(100.0 * d["correct"] / d["questions"], 1) if d["questions"] else None
        by_discipline.append(
            {
                "key": d["key"],
                "label": d["label"],
                "questions": d["questions"],
                "correct": d["correct"],
                "wrong": d["wrong"],
                "blank": d["blank"],
                "accuracy": d_acc,
                "avg_time_sec": round(d["time_sec"] / d["questions"], 1) if (d["questions"] and d["time_sec"] > 0) else None,
            }
        )
    by_discipline.sort(key=lambda x: (x["accuracy"] if x["accuracy"] is not None else 999.0, -x["questions"]))

    weak_topics = []
    for t in topic_agg.values():
        if t["questions"] >= 1:
            t_acc = round(100.0 * t["correct"] / t["questions"], 1)
            weak_topics.append(
                {
                    "discipline_key": t["discipline_key"],
                    "discipline": t["discipline"],
                    "topic": t["topic"],
                    "questions": t["questions"],
                    "correct": t["correct"],
                    "wrong": t["wrong"],
                    "accuracy": t_acc,
                }
            )
    weak_topics.sort(key=lambda x: (x["accuracy"], -x["questions"], x["topic"]))

    history_rows.reverse()  # Mais recentes primeiro

    return {
        "summary": {
            "total_simulados": len(history_rows),
            "completed_count": completed_cnt,
            "total_questions": total_q_done,
            "correct_count": total_correct,
            "wrong_count": total_wrong,
            "blank_count": total_blank,
            "avg_accuracy": avg_acc,
            "avg_net_pct": avg_net_pct,
            "avg_time_per_q": avg_time_q,
            "best_accuracy": best_acc,
            "delta_last_pp": delta_last_pp,
        },
        "timeline": completed_timeline,
        "by_banca": by_banca,
        "by_discipline": by_discipline,
        "weak_topics": weak_topics[:10],
        "history": history_rows,
        "available_bancas": available_bancas,
        "available_disciplines": available_disciplines,
    }
