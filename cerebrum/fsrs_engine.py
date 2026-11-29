"""Motor de repetição espaçada baseado exclusivamente no FSRS oficial do Anki (fsrs-py v6)."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from fsrs import Card, Rating, Scheduler, State

STATE_LABELS = {
    State.Learning: "aprendizado",
    State.Review: "revisao",
    State.Relearning: "reaprendizado",
}


def score_to_rating(score: int) -> Rating:
    """Converte nota da UI (0-10 ou 1-4) para Rating oficial do Anki."""
    if score <= 2:
        return Rating.Again
    if score <= 5:
        return Rating.Hard
    if score <= 8:
        return Rating.Good
    return Rating.Easy


def _load_card(fsrs_state_json: str | None) -> Card:
    if fsrs_state_json:
        try:
            return Card.from_dict(json.loads(fsrs_state_json))
        except Exception:
            pass
    return Card()


def review_card_fsrs(
    fsrs_state_json: str | None,
    score: int,
    desired_retention: float = 0.90,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Executa uma revisão usando o algoritmo oficial FSRS do Anki."""
    review_time = now or datetime.now(timezone.utc)
    if review_time.tzinfo is None:
        review_time = review_time.replace(tzinfo=timezone.utc)

    scheduler = Scheduler(
        desired_retention=max(0.70, min(0.97, desired_retention)),
        learning_steps=(),
        relearning_steps=(),
        enable_fuzzing=False,  # intervalo exibido no botão = intervalo realmente aplicado
    )
    card = _load_card(fsrs_state_json)
    rating = score_to_rating(score)

    updated_card, _review_log = scheduler.review_card(card, rating, review_datetime=review_time)

    delta_days = max(0, int(round((updated_card.due - review_time).total_seconds() / 86400.0)))
    estado = STATE_LABELS.get(updated_card.state, "aprendizado")

    return {
        "card_dict": updated_card.to_dict(),
        "fsrs_state_json": json.dumps(updated_card.to_dict()),
        "stability": float(updated_card.stability or 0.0),
        "difficulty": float(updated_card.difficulty or 0.0),
        "intervalo": delta_days,
        "estado": estado,
        "due": updated_card.due,
        # O banco compara com datetime.now() local: gravar o vencimento também em horário local.
        "due_str": updated_card.due.astimezone().replace(tzinfo=None).strftime("%Y-%m-%d %H:%M:%S.%f"),
        "rating": rating.name,
    }


def preview_intervals(
    fsrs_state_json: str | None,
    desired_retention: float = 0.90,
    now: datetime | None = None,
) -> dict[str, int]:
    """Retorna a previsão de intervalo (em dias) para os 4 botões do Anki."""
    return {
        "again": review_card_fsrs(fsrs_state_json, 0, desired_retention, now)["intervalo"],
        "hard": review_card_fsrs(fsrs_state_json, 3, desired_retention, now)["intervalo"],
        "good": review_card_fsrs(fsrs_state_json, 7, desired_retention, now)["intervalo"],
        "easy": review_card_fsrs(fsrs_state_json, 10, desired_retention, now)["intervalo"],
    }
