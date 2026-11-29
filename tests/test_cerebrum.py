from pathlib import Path

import pymupdf as fitz
from fastapi.testclient import TestClient

from cerebrum.db import init_db
from cerebrum.fsrs_engine import preview_intervals, review_card_fsrs
from cerebrum.rag import ingest_pdf, search_rag
from cerebrum.server import app


def test_fsrs_official_progression() -> None:
    r1 = review_card_fsrs(None, score=7, desired_retention=0.90)
    assert r1["rating"] == "Good"
    assert r1["stability"] > 0
    assert r1["fsrs_state_json"]

    previews = preview_intervals(r1["fsrs_state_json"])
    assert previews["again"] <= previews["hard"] <= previews["good"] <= previews["easy"]

    r_again = review_card_fsrs(r1["fsrs_state_json"], score=0)
    assert r_again["rating"] == "Again"


def test_api_flow_and_rag(tmp_path: Path, monkeypatch) -> None:
    db_file = tmp_path / "test.db"
    monkeypatch.setenv("CEREBRUM_DB_PATH", str(db_file))
    init_db()

    client = TestClient(app)

    # Register
    res = client.post(
        "/api/invoke",
        json={"cmd": "register", "args": {"username": "pedro", "email": "p@test.com", "password": "123"}},
    )
    assert res.status_code == 200
    user = res.json()["result"]
    user_id = user["id"]
    concurso_id = user["active_concurso_id"]

    # Materias
    mats = client.post("/api/invoke", json={"cmd": "get_materias", "args": {"concursoId": concurso_id}}).json()["result"]
    assert len(mats) >= 6
    mat_id = mats[0]["id"]

    # Create card & review via official FSRS
    client.post(
        "/api/invoke",
        json={
            "cmd": "create_card",
            "args": {
                "materiaId": mat_id,
                "pergunta": "Qual o órgão normativo máximo do SFN?",
                "resposta": "Conselho Monetário Nacional (CMN).",
                "assunto": "SFN",
            },
        },
    )

    nxt = client.post(
        "/api/invoke",
        json={"cmd": "get_next_card", "args": {"userId": user_id, "concursoId": concurso_id}},
    ).json()["result"]
    assert nxt["assunto"] == "SFN"
    assert "interval_previews" in nxt

    rev = client.post(
        "/api/invoke",
        json={
            "cmd": "submit_review",
            "args": {"userId": user_id, "cardId": nxt["id"], "score": 7, "responseTime": 4.2},
        },
    ).json()["result"]
    assert rev["success"] is True
    assert rev["rating"] == "Good"

    # RAG PDF ingest & search
    pdf_path = tmp_path / "gran_bb_sfn.pdf"
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), "O Conselho Monetario Nacional (CMN) e o orgao normativo maximo do Sistema Financeiro Nacional.")
    doc.save(str(pdf_path))
    doc.close()

    ing = ingest_pdf(pdf_path, cursinho="gran", concurso_tag="CAIXA,BB,BNB", disciplina="Conhecimentos Bancários")
    assert ing["chunks"] >= 1

    hits = search_rag("Conselho Monetario Nacional")
    assert len(hits) >= 1
    assert hits[0]["filename"] == "gran_bb_sfn.pdf"
    assert hits[0]["page"] == 1
