"""Ingestão de PDFs (Gran/Estratégia) e busca RAG com SQLite FTS5."""

from __future__ import annotations

import argparse
import os
import re
from pathlib import Path
from typing import Any

import pymupdf as fitz

from cerebrum.db import db_create_card, get_conn, init_db

DEFAULT_RAG_DIR = Path(os.environ.get("CEREBRUM_RAG_DIR", Path.home() / "Cerebrum" / "pdfs"))
CHUNK_SIZE = 1200
CHUNK_OVERLAP = 200
QUESTION_HEADER_RE = re.compile(
    r"(?:^|\n)\s*(?:Quest[aã]o\s+\d+|\d{1,3}\.\s*\((?:CESGRANRIO|FGV|CEBRASPE|CESPE|FCC|VUNESP)[^)]*\))",
    re.IGNORECASE,
)


def _chunk_text(text: str, size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> list[str]:
    clean = re.sub(r"\s+", " ", text).strip()
    if not clean:
        return []
    chunks: list[str] = []
    start = 0
    while start < len(clean):
        end = min(len(clean), start + size)
        chunks.append(clean[start:end])
        if end >= len(clean):
            break
        start = max(end - overlap, start + 1)
    return chunks


def _infer_metadata_from_path(pdf_path: Path, base_dir: Path | None = None) -> dict[str, str]:
    parts_lower = " ".join(p.lower() for p in pdf_path.parts)
    cursinho = "estrategia" if "estrateg" in parts_lower else ("gran" if "gran" in parts_lower else "")
    tags = []
    if "caixa" in parts_lower or "cef" in parts_lower:
        tags.append("CAIXA")
    if "bb" in parts_lower or "banco do brasil" in parts_lower:
        tags.append("BB")
    if "bnb" in parts_lower or "nordeste" in parts_lower:
        tags.append("BNB")
    concurso_tag = ",".join(tags) if tags else "BANCARIOS"

    disciplina = ""
    root = base_dir or DEFAULT_RAG_DIR
    try:
        rel = pdf_path.resolve().relative_to(root.resolve())
        if len(rel.parts) >= 2:
            disciplina = re.sub(r"^\d+\s+", "", rel.parts[0]).strip()
    except Exception:
        pass
    if not disciplina:
        disciplina = re.sub(r"^\d+\s+", "", pdf_path.parent.name).strip() or "Geral"
    return {"cursinho": cursinho, "concurso_tag": concurso_tag, "disciplina": disciplina}


def ingest_pdf(
    pdf_path: str | Path,
    cursinho: str = "",
    concurso_tag: str = "",
    disciplina: str = "",
    videoaula_url: str = "",
    materia_id: int | None = None,
    skip_if_unchanged: bool = False,
    base_dir: Path | None = None,
) -> dict[str, Any]:
    """Indexa um PDF no RAG (chunks por página) com suporte a skip incremental por mtime."""
    path = Path(pdf_path).resolve()
    if not path.exists():
        raise FileNotFoundError(f"PDF não encontrado: {path}")

    mtime = path.stat().st_mtime
    if skip_if_unchanged:
        with get_conn() as conn:
            row = conn.execute(
                "SELECT id, file_mtime FROM rag_documents WHERE file_path = ?",
                (str(path),),
            ).fetchone()
            if row and abs(float(row["file_mtime"] or 0.0) - mtime) < 1.0:
                return {"file": path.name, "pages": 0, "chunks": 0, "questions": 0, "skipped": True}

    inferred = _infer_metadata_from_path(path, base_dir=base_dir)
    cursinho = cursinho or inferred["cursinho"]
    concurso_tag = concurso_tag or inferred["concurso_tag"]
    disciplina = disciplina or inferred["disciplina"]

    doc = fitz.open(str(path))
    total_pages = len(doc)
    chunks_inserted = 0
    questions_inserted = 0

    with get_conn() as conn:
        existing = conn.execute("SELECT id FROM rag_documents WHERE file_path = ?", (str(path),)).fetchone()
        if existing:
            conn.execute("DELETE FROM rag_documents WHERE id = ?", (existing["id"],))

        cur = conn.execute(
            """
            INSERT INTO rag_documents (file_path, filename, cursinho, concurso_tag, disciplina, videoaula_url, total_pages, file_mtime)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (str(path), path.name, cursinho, concurso_tag, disciplina, videoaula_url, total_pages, mtime),
        )
        doc_id = int(cur.lastrowid)

        for page_idx in range(total_pages):
            page_num = page_idx + 1
            text = doc[page_idx].get_text("text") or ""
            if not text.strip():
                continue

            for idx, chunk in enumerate(_chunk_text(text)):
                conn.execute(
                    """
                    INSERT INTO rag_chunks (document_id, page, chunk_index, disciplina, assunto, concurso_tag, cursinho, content)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (doc_id, page_num, idx, disciplina, path.stem, concurso_tag, cursinho, chunk),
                )
                chunks_inserted += 1

            # Extração opcional de questões detectadas na página
            if materia_id is not None and QUESTION_HEADER_RE.search(text):
                blocks = QUESTION_HEADER_RE.split(text)
                headers = QUESTION_HEADER_RE.findall(text)
                for hdr, body in zip(headers, blocks[1:]):
                    enunciado = f"{hdr.strip()} {body.strip()}"[:1500]
                    if len(enunciado) > 80:
                        db_create_card(
                            materia_id=materia_id,
                            pergunta=enunciado,
                            resposta=f"Consulte o comentário em {path.name} (pág. {page_num}).",
                            assunto=path.stem[:180],
                            pdf_path=str(path),
                            pdf_page=page_num,
                            tipo="questao",
                        )
                        questions_inserted += 1

    doc.close()
    return {
        "file": path.name,
        "pages": total_pages,
        "chunks": chunks_inserted,
        "questions": questions_inserted,
        "skipped": False,
    }


def sync_folder(folder_path: str | Path = DEFAULT_RAG_DIR, cursinho: str = "", concurso_tag: str = "", disciplina: str = "") -> dict[str, Any]:
    """Sincroniza incrementalmente todos os PDFs de uma pasta (pula já indexados sem alteração)."""
    root = Path(folder_path)
    if not root.exists():
        raise FileNotFoundError(f"Pasta não encontrada: {root}")
    pdfs = [root] if root.is_file() else sorted(root.rglob("*.pdf"))
    indexed = 0
    skipped = 0
    errors = 0
    total_chunks = 0
    for pdf in pdfs:
        try:
            res = ingest_pdf(
                pdf,
                cursinho=cursinho,
                concurso_tag=concurso_tag,
                disciplina=disciplina,
                skip_if_unchanged=True,
                base_dir=root if root.is_dir() else root.parent,
            )
            if res.get("skipped"):
                skipped += 1
            else:
                indexed += 1
                total_chunks += res["chunks"]
        except Exception:
            errors += 1
    return {
        "files": len(pdfs),
        "indexed": indexed,
        "skipped": skipped,
        "errors": errors,
        "total_chunks": total_chunks,
    }


def search_rag(
    query: str,
    disciplina: str | None = None,
    concurso_tag: str | None = None,
    limit: int = 6,
) -> list[dict[str, Any]]:
    """Busca lexical BM25 (SQLite FTS5) nos PDFs indexados."""
    tokens = re.findall(r"[\wÀ-ÿ]{2,}", query)
    if not tokens:
        return []
    fts_query = " OR ".join(f'"{t}"' for t in tokens[:12])

    where = ["rag_chunks_fts MATCH ?"]
    params: list[Any] = [fts_query]
    if disciplina:
        where.append("c.disciplina LIKE ?")
        params.append(f"%{disciplina}%")
    if concurso_tag:
        where.append("c.concurso_tag LIKE ?")
        params.append(f"%{concurso_tag}%")

    wsql = " AND ".join(where)
    with get_conn() as conn:
        rows = conn.execute(
            f"""
            SELECT c.id, c.page, c.disciplina, c.assunto, c.concurso_tag, c.cursinho, c.content,
                   d.filename, d.file_path, d.videoaula_url,
                   bm25(rag_chunks_fts) AS rank
            FROM rag_chunks_fts
            JOIN rag_chunks c ON c.id = rag_chunks_fts.rowid
            JOIN rag_documents d ON d.id = c.document_id
            WHERE {wsql}
            ORDER BY rank ASC
            LIMIT ?
            """,
            [*params, limit],
        ).fetchall()
        return [dict(r) for r in rows]


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingestão e busca RAG do Cerebrum-IA")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_ing = sub.add_parser("ingest", help="Indexar um PDF ou pasta de PDFs")
    p_ing.add_argument("target", help="Caminho do arquivo PDF ou pasta")
    p_ing.add_argument("--cursinho", default="", help="gran | estrategia")
    p_ing.add_argument("--concurso", default="", help="Ex: CAIXA,BB,BNB")
    p_ing.add_argument("--disciplina", default="", help="Nome da disciplina")

    p_q = sub.add_parser("search", help="Buscar trechos no RAG")
    p_q.add_argument("query", help="Pergunta ou termo de busca")
    p_q.add_argument("--limit", type=int, default=5)

    args = parser.parse_args()
    init_db()

    if args.cmd == "ingest":
        target = Path(args.target)
        pdfs = [target] if target.is_file() else sorted(target.rglob("*.pdf"))
        total_chunks = 0
        for pdf in pdfs:
            res = ingest_pdf(pdf, cursinho=args.cursinho, concurso_tag=args.concurso, disciplina=args.disciplina)
            total_chunks += res["chunks"]
            print(f"[OK] {res['file']} ({res['pages']}p, {res['chunks']} chunks)")
        print(f"Concluído: {len(pdfs)} PDFs, {total_chunks} chunks indexados.")
    elif args.cmd == "search":
        hits = search_rag(args.query, limit=args.limit)
        for i, h in enumerate(hits, 1):
            print(f"\n[{i}] {h['filename']} (p. {h['page']}) [{h['cursinho']}/{h['disciplina']}]")
            print(h["content"][:350], "...")


if __name__ == "__main__":
    main()
