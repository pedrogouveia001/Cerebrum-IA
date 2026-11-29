"""Importador rápido de flashcards .tsv (formato Anki) para o SQLite do Cerebrum-IA."""

from __future__ import annotations

import csv
import hashlib
import html
import os
import re
from pathlib import Path
from typing import Any

from cerebrum.db import db_get_or_create_local_user, get_conn, init_db

DEFAULT_TSV_DIR = Path(os.environ.get("CEREBRUM_TSV_DIR", Path.home() / "Cerebrum" / "anki"))
CONCURSO_NOME = "Bancários (Caixa + BB + BNB)"
SMALL_RE = re.compile(r"<small>(.*?)</small>", re.IGNORECASE | re.DOTALL)
TAG_RE = re.compile(r"<[^>]+>")


def _clean_html(text: str) -> str:
    s = re.sub(r"<br\s*/?>", "\n", text, flags=re.IGNORECASE)
    s = TAG_RE.sub("", s)
    s = html.unescape(s)
    return re.sub(r"\n{3,}", "\n\n", s).strip()


def _extract_assunto(verso_html: str, fallback: str) -> str:
    m = SMALL_RE.search(verso_html)
    if m:
        raw = html.unescape(TAG_RE.sub("", m.group(1))).strip()
        if "·" in raw:
            return raw.split("·", 1)[1].strip()[:180]
        return raw[:180]
    return fallback[:180]


def import_tsv_folder(tsv_dir: Path = DEFAULT_TSV_DIR) -> dict[str, Any]:
    init_db()
    user = db_get_or_create_local_user()
    if not tsv_dir.exists():
        raise FileNotFoundError(f"Pasta TSV não encontrada: {tsv_dir}")

    tsv_files = sorted(tsv_dir.glob("*.tsv"))
    total_inserted = 0
    total_skipped = 0
    by_materia: dict[str, int] = {}

    with get_conn() as conn:
        row_c = conn.execute("SELECT id FROM concurso WHERE nome = ?", (CONCURSO_NOME,)).fetchone()
        if row_c:
            concurso_id = int(row_c["id"])
        else:
            cur = conn.execute(
                "INSERT INTO concurso (nome, descricao) VALUES (?, ?)",
                (CONCURSO_NOME, "Estudo unificado para Agente Comercial Caixa, BB e BNB"),
            )
            concurso_id = int(cur.lastrowid)

        conn.execute("UPDATE user SET active_concurso_id = ? WHERE id = ?", (concurso_id, user["id"]))

        existing_hashes = {
            r[0]
            for r in conn.execute(
                """
                SELECT f.content_hash FROM flashcard f
                JOIN materia m ON m.id = f.materia_id
                WHERE m.concurso_id = ? AND f.content_hash IS NOT NULL
                """,
                (concurso_id,),
            ).fetchall()
        }

        for tsv in tsv_files:
            mat_name = re.sub(r"^\d+\s+", "", tsv.stem).strip()
            row_m = conn.execute(
                "SELECT id FROM materia WHERE concurso_id = ? AND nome = ?",
                (concurso_id, mat_name),
            ).fetchone()
            if row_m:
                materia_id = int(row_m["id"])
            else:
                cur_m = conn.execute(
                    "INSERT INTO materia (concurso_id, nome, peso) VALUES (?, ?, 1.0)",
                    (concurso_id, mat_name),
                )
                materia_id = int(cur_m.lastrowid)

            batch: list[tuple[Any, ...]] = []
            with tsv.open("r", encoding="utf-8", errors="replace", newline="") as f:
                lines = (line for line in f if not line.startswith("#") and line.strip())
                reader = csv.reader(lines, delimiter="\t")
                for row in reader:
                    if len(row) < 2:
                        continue
                    pergunta = _clean_html(row[0])
                    if not pergunta:
                        continue
                    assunto = _extract_assunto(row[1], mat_name)
                    resposta = _clean_html(row[1])
                    norm = re.sub(r"\s+", " ", pergunta.lower()).strip()
                    chash = hashlib.sha256(norm.encode("utf-8")).hexdigest()
                    if chash in existing_hashes:
                        total_skipped += 1
                        continue
                    existing_hashes.add(chash)
                    batch.append((materia_id, pergunta, resposta, assunto, "questao", chash))

            if batch:
                conn.executemany(
                    """
                    INSERT INTO flashcard (materia_id, pergunta, resposta, assunto, tipo, content_hash)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    batch,
                )
                total_inserted += len(batch)
                by_materia[mat_name] = len(batch)

    return {
        "concurso_id": concurso_id,
        "files": len(tsv_files),
        "inserted": total_inserted,
        "skipped": total_skipped,
        "by_materia": by_materia,
    }


if __name__ == "__main__":
    res = import_tsv_folder()
    print(f"Importação concluída: {res['inserted']} inseridas, {res['skipped']} ignoradas ({res['files']} arquivos).")
    for m, qtd in res["by_materia"].items():
        print(f"  - {m}: {qtd}")
