"""Exporta um concurso do Cerebrum-IA para arquivo .apkg do Anki com sub-baralhos por disciplina."""

from __future__ import annotations

import argparse
import html
import os
import re
import sqlite3
import zlib
from pathlib import Path

import genanki

from cerebrum.db import DEFAULT_DB_PATH

MODEL_ID = 1894512703
BASE_DECK_SEED = 1945000000

CARD_CSS = """
.card {
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, sans-serif;
  font-size: 16px;
  line-height: 1.6;
  text-align: left;
  color: #0f172a;
  background-color: #ffffff;
  padding: 18px;
}
.nightMode .card {
  color: #e2e8f0;
  background-color: #18181b;
}
.meta {
  font-size: 12px;
  font-weight: 700;
  color: #dc2626;
  margin-bottom: 10px;
}
.stem {
  white-space: pre-wrap;
  margin-bottom: 14px;
}
.opts {
  display: flex;
  flex-direction: column;
  gap: 6px;
  margin-top: 10px;
}
.opt {
  padding: 8px 11px;
  border: 1px solid #cbd5e1;
  border-radius: 8px;
}
.nightMode .opt {
  border-color: #3f3f46;
}
.answer-box {
  margin-top: 14px;
  padding: 12px 14px;
  border-left: 4px solid #16a34a;
  background: rgba(22, 163, 74, 0.08);
  border-radius: 6px;
  white-space: pre-wrap;
}
"""

ANKI_MODEL = genanki.Model(
    MODEL_ID,
    "Cerebrum Concurso",
    fields=[
        {"name": "Meta"},
        {"name": "Frente"},
        {"name": "Verso"},
    ],
    templates=[
        {
            "name": "Cartão Padrão",
            "qfmt": '<div class="meta">{{Meta}}</div><div>{{Frente}}</div>',
            "afmt": '{{FrontSide}}<hr id="answer"><div class="answer-box">{{Verso}}</div>',
        }
    ],
    css=CARD_CSS,
)

OPT_LINE_RE = re.compile(r"^\s*([A-Ea-e])\s*[\)\.\-]\s+(.+)$")


def _stable_id(name: str) -> int:
    return BASE_DECK_SEED + (zlib.crc32(name.encode("utf-8")) % 100_000_000)


def _slug_tag(text: str) -> str:
    s = re.sub(r"[^\wÀ-ÿ]+", "_", (text or "Geral").strip())
    return s.strip("_") or "Geral"


def _format_question_html(raw_q: str) -> str:
    lines = (raw_q or "").strip().splitlines()
    stem_lines: list[str] = []
    opts: list[tuple[str, str]] = []
    for ln in lines:
        m = OPT_LINE_RE.match(ln)
        if m:
            opts.append((m.group(1).upper(), m.group(2).strip()))
        elif opts and ln.strip():
            opts[-1] = (opts[-1][0], f"{opts[-1][1]} {ln.strip()}")
        else:
            stem_lines.append(ln)

    stem_html = f'<div class="stem">{html.escape(chr(10).join(stem_lines).strip())}</div>'
    if len(opts) >= 2:
        opts_html = "".join(
            f'<div class="opt"><strong>{letter})</strong> {html.escape(txt)}</div>'
            for letter, txt in opts
        )
        return f'{stem_html}<div class="opts">{opts_html}</div>'
    return f'<div class="stem">{html.escape((raw_q or "").strip())}</div>'


def export_concurso_apkg(
    concurso_nome: str = "Concursos - TI",
    output_path: Path | None = None,
    db_path: Path = DEFAULT_DB_PATH,
) -> dict[str, object]:
    out = output_path or (Path(os.environ.get("CEREBRUM_EXPORT_DIR", Path.home() / "Desktop")) / f"{concurso_nome}.apkg")
    out.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        """
        SELECT f.id, m.nome AS materia, COALESCE(f.assunto, '') AS assunto,
               f.pergunta, f.resposta, COALESCE(f.content_hash, '') AS content_hash
        FROM flashcard f
        JOIN materia m ON m.id = f.materia_id
        JOIN concurso c ON c.id = m.concurso_id
        WHERE c.nome = ?
        ORDER BY m.nome, f.id
        """,
        (concurso_nome,),
    ).fetchall()
    conn.close()

    if not rows:
        raise ValueError(f"Nenhuma questão encontrada para '{concurso_nome}'.")

    decks_by_mat: dict[str, genanki.Deck] = {}
    counts: dict[str, int] = {}

    for r in rows:
        mat = r["materia"].strip()
        assunto = r["assunto"].strip()
        deck_name = f"{concurso_nome}::{mat}"
        if mat not in decks_by_mat:
            decks_by_mat[mat] = genanki.Deck(_stable_id(deck_name), deck_name)
            counts[mat] = 0

        meta = f"{mat} · {assunto}" if assunto and assunto != mat else mat
        frente = _format_question_html(r["pergunta"])
        verso = html.escape((r["resposta"] or "").strip()).replace("\n", "<br>")
        guid = r["content_hash"] or genanki.guid_for(concurso_nome, mat, r["id"])
        tags = [_slug_tag(mat)]
        if assunto:
            tags.append(_slug_tag(assunto)[:60])

        note = genanki.Note(
            model=ANKI_MODEL,
            fields=[html.escape(meta), frente, verso],
            tags=tags,
            guid=guid,
        )
        decks_by_mat[mat].add_note(note)
        counts[mat] += 1

    pkg = genanki.Package(list(decks_by_mat.values()))
    pkg.write_to_file(str(out))

    return {
        "output_path": str(out),
        "total_cards": len(rows),
        "decks": counts,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--concurso", default="Concursos - TI")
    parser.add_argument("--out", default="")
    args = parser.parse_args()
    out_p = Path(args.out) if args.out else None
    res = export_concurso_apkg(args.concurso, out_p)
    print(f"APKG_OK: {res['output_path']} ({res['total_cards']} cards em {len(res['decks'])} sub-baralhos)")
    for d, n in res["decks"].items():
        print(f"  - {d}: {n}")
