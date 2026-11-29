"""Servidor FastAPI unificado do Cerebrum-IA (API /api/invoke + RAG + Tutor + Frontend dist/)."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from fastapi import FastAPI
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from cerebrum import db
from cerebrum.rag import DEFAULT_RAG_DIR, ingest_pdf, search_rag, sync_folder
from cerebrum.tutor import ask_tutor

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DIST_DIR = PROJECT_ROOT / "dist"

app = FastAPI(title="Cerebrum-IA")


class InvokePayload(BaseModel):
    cmd: str
    args: dict[str, Any] = {}


class TTSPayload(BaseModel):
    text: str
    voice: str = "pt-BR-AntonioNeural"


@app.on_event("startup")
def _on_startup() -> None:
    db.init_db()


def _dispatch(cmd: str, args: dict[str, Any]) -> Any:
    if cmd == "get_local_user":
        return db.db_get_or_create_local_user()
    if cmd == "list_rag_docs":
        return db.db_list_rag_docs()
    if cmd == "ingest_folder":
        return sync_folder(
            args.get("folderPath") or DEFAULT_RAG_DIR,
            cursinho=args.get("cursinho", ""),
            concurso_tag=args.get("concursoTag", ""),
            disciplina=args.get("disciplina", ""),
        )
    if cmd == "login":
        return db.db_login(args["username"], args["password"])
    if cmd == "register":
        return db.db_register(args["username"], args["email"], args["password"])
    if cmd == "get_dashboard":
        return db.db_get_dashboard(int(args["userId"]))
    if cmd == "switch_concurso":
        db.db_switch_concurso(int(args["userId"]), int(args["concursoId"]))
        return True
    if cmd == "get_next_card":
        return db.db_get_next_card(
            int(args["userId"]),
            int(args["concursoId"]),
            args.get("cardType"),
            int(args["materiaId"]) if args.get("materiaId") else None,
            args.get("assunto"),
        )
    if cmd == "get_edital_coverage":
        return db.db_get_edital_coverage(int(args["userId"]), int(args["concursoId"]))
    if cmd == "find_pdf_for_topic":
        return db.db_find_pdf_for_topic(args.get("materia", ""), args.get("assunto", ""))
    if cmd == "enrich_card_answer":
        card_id = int(args["cardId"])
        with db.get_conn() as conn:
            row = conn.execute(
                """
                SELECT f.id, f.materia_id, m.nome AS materia, f.pergunta, f.resposta,
                       COALESCE(f.assunto, '') AS assunto, f.pdf_path, f.pdf_page, f.tipo
                FROM flashcard f JOIN materia m ON m.id = f.materia_id
                WHERE f.id = ?
                """,
                (card_id,),
            ).fetchone()
        if not row:
            raise ValueError("Questão não encontrada.")
        res = ask_tutor(
            "Explique de forma objetiva e clara por que o gabarito desta questão está correto (e por que as demais alternativas estão erradas, se houver). Seja conciso (máximo 6 linhas).",
            disciplina=row["materia"],
            limit=3,
            card_context={
                "id": row["id"],
                "materia_id": row["materia_id"],
                "materia_nome": row["materia"],
                "assunto": row["assunto"],
                "pergunta": row["pergunta"],
                "resposta": row["resposta"],
                "pdf_path": row["pdf_path"],
                "pdf_page": row["pdf_page"],
                "tipo": row["tipo"],
            },
        )
        if res.get("used_cli") and res.get("answer"):
            new_resp = f"{row['resposta'].strip()}\n\nExplicação (IA):\n{res['answer'].strip()}"
            db.db_update_card(
                int(row["id"]),
                int(row["materia_id"]),
                row["pergunta"],
                new_resp,
                row["assunto"],
                row["pdf_path"],
                row["pdf_page"],
                row["tipo"],
            )
            return {"resposta": new_resp, "enriched": True}
        return {"resposta": row["resposta"], "enriched": False}
    if cmd == "submit_review":
        return db.db_submit_review(
            int(args["userId"]),
            int(args["cardId"]),
            int(args["score"]),
            float(args.get("responseTime", 5.0)),
            args.get("tipoErro"),
        )
    if cmd == "get_baralho":
        return db.db_get_baralho(
            int(args["userId"]),
            int(args["concursoId"]),
            int(args["materiaId"]) if args.get("materiaId") else None,
            args.get("assunto", ""),
            int(args.get("page", 1)),
        )
    if cmd == "get_stats":
        return db.db_get_stats(
            int(args["userId"]),
            int(args["concursoId"]),
            args.get("dateFrom"),
            args.get("dateTo"),
        )
    if cmd == "create_card":
        return db.db_create_card(
            int(args["materiaId"]),
            args["pergunta"],
            args["resposta"],
            args.get("assunto", ""),
            args.get("pdfPath"),
            int(args["pdfPage"]) if args.get("pdfPage") else None,
            args.get("tipo"),
        )
    if cmd == "update_card":
        db.db_update_card(
            int(args["cardId"]),
            int(args["materiaId"]),
            args["pergunta"],
            args["resposta"],
            args.get("assunto", ""),
            args.get("pdfPath"),
            int(args["pdfPage"]) if args.get("pdfPage") else None,
            args.get("tipo"),
        )
        return True
    if cmd == "delete_card":
        db.db_delete_card(int(args["cardId"]))
        return True
    if cmd == "get_materias":
        return db.db_get_materias(int(args["concursoId"]))
    if cmd == "get_materia_weights":
        return db.db_get_materia_weights(int(args["userId"]), int(args["concursoId"]))
    if cmd == "save_materia_weights":
        db.db_save_materia_weights(int(args["userId"]), args["weights"])
        return True
    if cmd == "save_settings":
        db.db_save_settings(int(args["userId"]), args["action"], str(args["value"]))
        return True
    if cmd == "add_extra_limit":
        db.db_add_extra_limit(int(args["userId"]), int(args["extraLimit"]))
        return True
    if cmd == "create_concurso":
        db.db_create_concurso(int(args["userId"]), args["nome"], args.get("descricao", ""))
        return True
    if cmd == "delete_concurso":
        db.db_delete_concurso(int(args["userId"]), int(args["concursoId"]))
        return True
    if cmd == "import_txt":
        return db.db_import_txt(int(args["userId"]), args["filename"], args["content"])
    if cmd == "open_pdf":
        file_path = args.get("filename", "")
        if file_path and Path(file_path).exists():
            os.startfile(file_path)  # type: ignore[attr-defined]
        return True
    # --- Comandos RAG & Tutor IA ---
    if cmd == "search_rag":
        return search_rag(
            args["query"],
            disciplina=args.get("disciplina"),
            concurso_tag=args.get("concursoTag"),
            limit=int(args.get("limit", 6)),
        )
    if cmd == "ingest_pdf":
        return ingest_pdf(
            args["pdfPath"],
            cursinho=args.get("cursinho", ""),
            concurso_tag=args.get("concursoTag", ""),
            disciplina=args.get("disciplina", ""),
            videoaula_url=args.get("videoaulaUrl", ""),
            materia_id=int(args["materiaId"]) if args.get("materiaId") else None,
        )
    if cmd == "ask_tutor":
        return ask_tutor(
            args["question"],
            user_id=int(args["userId"]) if args.get("userId") else None,
            concurso_id=int(args["concursoId"]) if args.get("concursoId") else None,
            disciplina=args.get("disciplina"),
            limit=int(args.get("limit", 5)),
            card_context=args.get("cardContext"),
        )
    if cmd == "get_caderno_erros":
        return db.db_get_caderno_erros(int(args["userId"]), args.get("materia", ""))
    if cmd == "save_caderno_erro":
        return db.db_upsert_caderno_erro(
            int(args["userId"]),
            args["resumoErro"],
            args["pontoChave"],
            materia=args.get("materia", ""),
            assunto=args.get("assunto", ""),
            flashcard_id=int(args["flashcardId"]) if args.get("flashcardId") else None,
            pdf_path=args.get("pdfPath"),
            pdf_page=int(args["pdfPage"]) if args.get("pdfPage") else None,
        )
    if cmd == "delete_caderno_erro":
        db.db_delete_caderno_erro(int(args["entryId"]))
        return True
    raise ValueError(f"Comando desconhecido: {cmd}")


@app.post("/api/invoke")
def api_invoke(payload: InvokePayload) -> JSONResponse:
    try:
        result = _dispatch(payload.cmd, payload.args)
        return JSONResponse({"result": result})
    except Exception as exc:
        return JSONResponse({"error": str(exc)}, status_code=400)


@app.post("/api/tts")
async def api_tts(payload: TTSPayload) -> Response:
    import edge_tts

    clean = payload.text.strip()[:1800]
    if not clean:
        return Response(status_code=204)
    communicate = edge_tts.Communicate(clean, voice=payload.voice, rate="+8%")
    audio_bytes = bytearray()
    async for chunk in communicate.stream():
        if chunk["type"] == "audio":
            audio_bytes.extend(chunk["data"])
    return Response(content=bytes(audio_bytes), media_type="audio/mpeg")


@app.get("/api/pdf")
def serve_pdf(path: str) -> FileResponse:
    p = Path(path)
    if not p.exists() or p.suffix.lower() != ".pdf":
        raise ValueError("PDF não encontrado.")
    return FileResponse(
        p,
        media_type="application/pdf",
        headers={"Content-Disposition": f'inline; filename="{p.name}"'},
    )


@app.get("/")
def root_index() -> FileResponse:
    return FileResponse(DIST_DIR / "index.html", headers={"Cache-Control": "no-store"})


@app.get("/favicon.ico")
def favicon_ico() -> FileResponse:
    ico = PROJECT_ROOT / "cerebrum_icon.ico"
    if ico.exists():
        return FileResponse(ico, media_type="image/x-icon")
    return FileResponse(DIST_DIR / "favicon.png", media_type="image/png")


@app.get("/manifest.json")
def web_manifest() -> JSONResponse:
    return JSONResponse(
        {
            "name": "Cerebrum.IA — Concursos Bancários",
            "short_name": "Cerebrum.IA",
            "start_url": "/",
            "display": "standalone",
            "background_color": "#f8fafc",
            "theme_color": "#dc2626",
            "icons": [
                {"src": "/favicon.png", "sizes": "128x128", "type": "image/png"},
                {"src": "/favicon.ico", "sizes": "256x256", "type": "image/x-icon"},
            ],
        }
    )


if DIST_DIR.exists():
    app.mount("/", StaticFiles(directory=str(DIST_DIR), html=True), name="dist")
