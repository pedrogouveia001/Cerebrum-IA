"""Integracao nativa Qt/Anki do Cerebrum RAG & Tutor Antigravity (AnkiWebView moderna + PDFs + Clean UI)."""

from __future__ import annotations

import html
import json
import os
import re
import sys
import threading
import time
import urllib.parse
from pathlib import Path
from typing import Any

from . import rag_core
from .analytics_core import compute_analytics, extract_discipline_from_deck, extract_topic_from_tags
from .analytics_html import build_analytics_page
from .dock_html import build_dock_page
from .rag_core import (
    AGY_MODEL_CHOICES,
    DEFAULT_AGY_MODEL,
    ask_rag_tutor,
    configure_runtime,
    extract_injected_blocks,
    open_pdf_at_page,
    reset_tutor_session,
    search_rag_chunks,
    shutdown_tutor_client,
    strip_html,
    warmup_tutor_async,
)
from .simulado_core import (
    BANCAS_CONFIG,
    DEFAULT_SIMULADOS_DB,
    build_anki_card_fields_from_question,
    collect_deck_catalog,
    compute_simulado_dashboard,
    create_simulado,
    delete_simulado,
    extract_card_seeds,
    finish_simulado,
    generate_simulado_questions,
    get_simulado,
    mark_question_sent_to_anki,
    save_question_answer,
    toggle_question_flag,
)
from .simulado_html import build_simulado_page
from .theme_ui import (
    build_minimal_dock_qss,
    get_reviewer_enhancer_script,
    get_webview_clean_css,
    is_night_mode,
    render_markdown_html,
)

try:
    from aqt import gui_hooks, mw
    from aqt.qt import QAction, QDialog, QDockWidget, QIcon, QKeySequence, Qt, QVBoxLayout, QWidget
    from aqt.utils import tooltip
    from aqt.webview import AnkiWebView

    _ANKI_AVAILABLE = True
except ImportError:
    _ANKI_AVAILABLE = False
    QDialog = object  # type: ignore[assignment,misc]
    QDockWidget = object  # type: ignore[assignment,misc]

TUTOR_BLOCK_RE = re.compile(r'<div class="cerebrum-tutor-note".*?</div>', re.S)
PDF_REF_BLOCK_RE = re.compile(r'<div class="cerebrum-pdf-ref".*?</div>', re.S)


def _infer_scope_from_deck(deck_name: str) -> str:
    low = (deck_name or "").lower()
    if "cpa" in low or "anbima" in low:
        return "cpa"
    if "banco do brasil" in low:
        return "bancarios"
    if "concursos - ti" in low or "arquivologia" in low:
        return "ti"
    return "todos"


class CerebrumRagDock(QDockWidget):
    """Painel lateral com AnkiWebView moderna para Tutor Antigravity e RAG FTS5."""

    def __init__(self, parent: Any) -> None:
        super().__init__("Tutor Antigravity", parent)
        self.setObjectName("CerebrumRagTutorDock")
        self.setAllowedAreas(Qt.DockWidgetArea.RightDockWidgetArea | Qt.DockWidgetArea.LeftDockWidgetArea)
        self.setTitleBarWidget(QWidget(self))
        self.setMinimumWidth(360)

        self.current_card_id: int | None = None
        self.current_note_id: int | None = None
        self.current_deck_name: str = ""
        self.current_front_raw: str = ""
        self.current_back_raw: str = ""
        self.selected_scope: str = "bancarios"
        self.selected_model: str = rag_core.DEFAULT_AGY_MODEL

        self._busy = False
        self._request_seq = 0
        self._warmed_once = False
        self._web_ready = False
        self._pending_js: list[str] = []
        self._dark = is_night_mode()
        self._answers_by_id: dict[str, str] = {}
        self._pending_patches: dict[str, dict[str, Any]] = {}
        self._applied_patches: dict[str, dict[str, Any]] = {}

        container = QWidget(self)
        layout = QVBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.web = AnkiWebView(parent=container, title="cerebrum_rag_dock")
        self.web.set_bridge_command(self._on_bridge_cmd, self)
        layout.addWidget(self.web)
        self.setWidget(container)

        self.setStyleSheet(build_minimal_dock_qss(self._dark))
        head_html, body_html = build_dock_page(AGY_MODEL_CHOICES, self.selected_model, self._dark)
        self.web.stdHtml(body_html, head=head_html, context=self)

    def _run_or_queue_js(self, code: str) -> None:
        if self._web_ready:
            self.web.eval(code)
            return
        self._pending_js.append(code)
        if len(self._pending_js) > 30:
            self._pending_js = self._pending_js[-30:]

    def _flush_pending_js(self) -> None:
        if not self._pending_js:
            return
        pending = self._pending_js[:]
        self._pending_js.clear()
        for code in pending:
            self.web.eval(code)

    def _eval_js(self, fn_name: str, payload: Any) -> None:
        arg = json.dumps(payload, ensure_ascii=False)
        self._run_or_queue_js(
            f"if (window.CerebrumUI && window.CerebrumUI.{fn_name}) {{ window.CerebrumUI.{fn_name}({arg}); }}"
        )

    def _eval_stream(self, msg_id: str, partial_text: str) -> None:
        a1 = json.dumps(msg_id, ensure_ascii=False)
        a2 = json.dumps(partial_text, ensure_ascii=False)
        self._run_or_queue_js(
            f"if (window.CerebrumUI && window.CerebrumUI.onStream) {{ window.CerebrumUI.onStream({a1}, {a2}); }}"
        )

    def _push_state_to_web(self) -> None:
        self._eval_js("setTheme", self._dark)
        self._eval_js("setConfig", {"scope": self.selected_scope, "model": self.selected_model})
        self._push_card_to_web()

    def _push_card_to_web(self) -> None:
        has_card = bool(self.current_front_raw)
        short_deck = self.current_deck_name.split("::")[-1] if self.current_deck_name else ""
        preview = strip_html(self.current_front_raw)[:95] if has_card else ""
        self._eval_js("setCard", {"hasCard": has_card, "deck": short_deck, "preview": preview})

    def apply_theme(self, dark: bool | None = None) -> None:
        self._dark = is_night_mode() if dark is None else bool(dark)
        self.setStyleSheet(build_minimal_dock_qss(self._dark))
        self._eval_js("setTheme", self._dark)

    def ensure_warmed(self) -> None:
        if not self._warmed_once:
            self._warmed_once = True
            warmup_tutor_async(self.selected_model)

    def sync_card(self, card: Any) -> None:
        try:
            note = card.note()
            deck_name = mw.col.decks.name(card.did)
            frente_idx = self._find_frente_index(note)
            front_raw = note.fields[frente_idx] if frente_idx < len(note.fields) else ""
            back_raw = self._read_back_field(note)
            self.current_card_id = int(card.id)
            self.current_note_id = int(note.id)
            self.current_deck_name = deck_name
            self.current_front_raw = front_raw
            self.current_back_raw = back_raw
            self.selected_scope = _infer_scope_from_deck(deck_name)
            self._eval_js("setConfig", {"scope": self.selected_scope, "model": self.selected_model})
            self._push_card_to_web()
        except Exception:
            pass

    @staticmethod
    def _find_frente_index(note: Any) -> int:
        keys = [k.lower() for k in note.keys()]
        for target in ("frente", "front", "pergunta", "questao", "questão"):
            if target in keys:
                return keys.index(target)
        return 0

    @staticmethod
    def _find_verso_index(note: Any) -> int:
        keys = [k.lower() for k in note.keys()]
        for target in ("verso", "back", "resposta"):
            if target in keys:
                return keys.index(target)
        return min(1, max(0, len(note.fields) - 1))

    def _read_back_field(self, note: Any) -> str:
        idx = self._find_verso_index(note)
        return note.fields[idx] if idx < len(note.fields) else ""

    def _on_bridge_cmd(self, cmd: str) -> Any:
        if not isinstance(cmd, str) or not cmd.startswith("cb|"):
            return None
        try:
            data = json.loads(cmd[3:])
        except Exception:
            return None

        action = data.get("action")
        if not self._web_ready:
            self._web_ready = True
            self._push_state_to_web()
            self._flush_pending_js()
        if action == "ready":
            return True
        if action == "close":
            self.hide()
            return True
        if action == "set_config":
            if data.get("scope") in ("bancarios", "cpa", "ti", "todos"):
                self.selected_scope = str(data["scope"])
            if data.get("model"):
                self.selected_model = str(data["model"])
            return True
        if action == "reset":
            self.reset_session_clicked()
            return True
        if action == "open_pdf":
            try:
                open_pdf_at_page(data.get("path", ""), int(data.get("page", 1) or 1))
            except Exception as exc:
                tooltip(f"Erro ao abrir PDF: {exc}")
            return True
        if action == "explain_card":
            self.explain_current_card()
            return True
        if action == "fix_card":
            self.fix_current_card()
            return True
        if action == "apply_card_patch":
            self._apply_card_patch(str(data.get("patchId", "")))
            return True
        if action == "revert_card_patch":
            self._revert_card_patch(str(data.get("patchId", "")))
            return True
        if action == "search_card":
            self.search_current_card()
            return True
        if action == "search_query":
            self._run_fts_search(str(data.get("query", "")).strip())
            return True
        if action == "ask":
            q = str(data.get("query", "")).strip()
            if q:
                self._run_tutor_async(q, display_user_text=q)
            return True
        if action == "save_verso":
            self._save_answer_by_id(str(data.get("msgId", "")))
            return True
        return None

    def reset_session_clicked(self) -> None:
        if self._busy:
            return

        def worker() -> None:
            reset_tutor_session()

            def done() -> None:
                self._answers_by_id.clear()
                self._pending_patches.clear()
                self._applied_patches.clear()
                self._eval_js("clearChat", {})
                tooltip("Nova sessão do Antigravity iniciada.")

            mw.taskman.run_on_main(done)

        threading.Thread(target=worker, daemon=True).start()

    def search_current_card(self) -> None:
        q = strip_html(self.current_front_raw)
        if len(q) < 10:
            self._eval_js("showPdfSearch", {"query": "Questão atual", "hits": []})
            return
        self._run_fts_search(q, display_query="Trechos da questão atual", deck_name=self.current_deck_name)

    def _run_fts_search(
        self,
        query_text: str,
        display_query: str | None = None,
        deck_name: str = "",
    ) -> None:
        if not query_text:
            return
        try:
            hits = search_rag_chunks(
                query_text,
                scope=self.selected_scope,
                limit=5,
                deck_name=deck_name,
            )
        except Exception as exc:
            tooltip(f"Erro no RAG: {exc}")
            hits = []
        self._eval_js("showPdfSearch", {"query": display_query or query_text, "hits": hits})

    def explain_current_card(self) -> None:
        if not self.current_front_raw:
            tooltip("Abra uma questão no revisor primeiro.")
            return
        self._run_tutor_async(
            "Explique esta questão passo a passo com base nos trechos do material (por que o gabarito está certo e os principais pontos de revisão).",
            display_user_text="Explique a questão atual com base no material.",
            rag_query=strip_html(self.current_front_raw),
        )

    def fix_current_card(self) -> None:
        if not self.current_front_raw:
            tooltip("Abra uma questão no revisor primeiro.")
            return
        self._run_tutor_async(
            (
                "Analise a formatação HTML e LaTeX da Frente e do Verso desta questão. "
                "Corrija quebras ruins, alternativas desalinhadas, HTML sujo ou fórmulas fora do MathJax "
                "e gere o bloco ```anki_card_patch``` preservando integralmente eventuais [[IMG_N]] e o gabarito."
            ),
            display_user_text="Analisar e corrigir a formatação desta questão.",
            rag_query=strip_html(self.current_front_raw),
            fix_mode=True,
        )

    def _run_tutor_async(
        self,
        prompt_question: str,
        display_user_text: str,
        rag_query: str = "",
        fix_mode: bool = False,
    ) -> None:
        if self._busy:
            tooltip("Antigravity já está processando uma pergunta...")
            return

        self._busy = True
        self._request_seq += 1
        req_seq = self._request_seq
        msg_id = str(req_seq)

        scope = self.selected_scope
        model_id = self.selected_model
        front = self.current_front_raw
        back = self.current_back_raw
        deck_name = self.current_deck_name
        target_note_id = self.current_note_id

        self._eval_js("beginTurn", {"msgId": msg_id, "userText": display_user_text})

        last_emit = [0.0]

        def on_chunk(partial: str) -> None:
            now = time.monotonic()
            if now - last_emit[0] < 0.08:
                return
            last_emit[0] = now

            def paint() -> None:
                if not self._busy or self._request_seq != req_seq:
                    return
                self._eval_stream(msg_id, partial)

            mw.taskman.run_on_main(paint)

        def worker() -> None:
            res = ask_rag_tutor(
                user_question=prompt_question,
                card_front=front,
                card_back=back,
                deck_name=deck_name,
                scope=scope,
                limit=5,
                model_id=model_id,
                on_chunk=on_chunk,
                rag_query=rag_query,
                fix_mode=fix_mode,
            )

            def on_done() -> None:
                if self._request_seq != req_seq:
                    return
                self._busy = False
                patch_payload = None
                if res.get("ok"):
                    self._answers_by_id[msg_id] = res["answer"]
                    raw_patch = res.get("card_patch")
                    if raw_patch and target_note_id:
                        patch_payload = {
                            "patchId": msg_id,
                            "noteId": target_note_id,
                            "summary": raw_patch.get("summary", ""),
                            "front_html": raw_patch.get("front_html"),
                            "back_html": raw_patch.get("back_html"),
                            "restored_images": int(raw_patch.get("restored_images") or 0),
                        }
                        self._pending_patches[msg_id] = patch_payload
                self._eval_js(
                    "finishTurn",
                    {
                        "msgId": msg_id,
                        "ok": bool(res.get("ok")),
                        "answer": res.get("answer", ""),
                        "sources": res.get("sources", []),
                        "model": res.get("model", model_id),
                        "error": res.get("error", ""),
                        "cardPatch": patch_payload,
                    },
                )

            mw.taskman.run_on_main(on_done)

        threading.Thread(target=worker, daemon=True).start()

    def _apply_card_patch(self, patch_id: str) -> None:
        patch = self._pending_patches.get(patch_id)
        if not patch or not mw or not mw.col:
            tooltip("Ajuste não encontrado ou expirado.")
            return
        note_id = int(patch.get("noteId") or 0)
        if not note_id:
            tooltip("Card alvo indisponível.")
            return
        try:
            note = mw.col.get_note(note_id)
            f_idx = self._find_frente_index(note)
            b_idx = self._find_verso_index(note)
            old_front = note.fields[f_idx] if f_idx < len(note.fields) else ""
            old_back = note.fields[b_idx] if b_idx < len(note.fields) else ""

            self._applied_patches[patch_id] = {
                "note_id": note_id,
                "front_idx": f_idx,
                "old_front": old_front,
                "back_idx": b_idx,
                "old_back": old_back,
            }

            if patch.get("front_html") is not None and f_idx < len(note.fields):
                note.fields[f_idx] = str(patch["front_html"])
            if patch.get("back_html") is not None and b_idx < len(note.fields):
                _, preserved_blocks = extract_injected_blocks(old_back)
                new_back = str(patch["back_html"])
                if preserved_blocks:
                    new_back = new_back.rstrip() + "".join(preserved_blocks)
                note.fields[b_idx] = new_back

            mw.col.update_note(note)
            if mw.reviewer and mw.reviewer.card and int(mw.reviewer.card.nid) == note_id:
                mw.reviewer.card.load()
                if mw.reviewer.state in ("question", "answer"):
                    mw.reviewer._redraw_current_card()
                self.current_front_raw = note.fields[f_idx] if f_idx < len(note.fields) else ""
                self.current_back_raw = note.fields[b_idx] if b_idx < len(note.fields) else ""
                self._push_card_to_web()
            self._eval_js("markPatchApplied", patch_id)
            tooltip("Ajuste aplicado no card!")
        except Exception as exc:
            tooltip(f"Erro ao aplicar ajuste: {exc}")

    def _revert_card_patch(self, patch_id: str) -> None:
        snap = self._applied_patches.get(patch_id)
        if not snap or not mw or not mw.col:
            tooltip("Estado original indisponível para desfazer.")
            return
        try:
            note_id = int(snap["note_id"])
            note = mw.col.get_note(note_id)
            f_idx = int(snap["front_idx"])
            b_idx = int(snap["back_idx"])
            if f_idx < len(note.fields):
                note.fields[f_idx] = str(snap["old_front"])
            if b_idx < len(note.fields):
                note.fields[b_idx] = str(snap["old_back"])
            mw.col.update_note(note)
            if mw.reviewer and mw.reviewer.card and int(mw.reviewer.card.nid) == note_id:
                mw.reviewer.card.load()
                if mw.reviewer.state in ("question", "answer"):
                    mw.reviewer._redraw_current_card()
                self.current_front_raw = note.fields[f_idx] if f_idx < len(note.fields) else ""
                self.current_back_raw = note.fields[b_idx] if b_idx < len(note.fields) else ""
                self._push_card_to_web()
            self._applied_patches.pop(patch_id, None)
            self._eval_js("markPatchReverted", patch_id)
            tooltip("Card restaurado ao estado anterior.")
        except Exception as exc:
            tooltip(f"Erro ao desfazer ajuste: {exc}")

    def _save_answer_by_id(self, msg_id: str) -> None:
        answer = self._answers_by_id.get(msg_id, "")
        if not answer or not mw.reviewer or not mw.reviewer.card:
            return
        try:
            card = mw.reviewer.card
            note = card.note()
            idx = self._find_verso_index(note)
            old_verso = note.fields[idx]
            rendered = render_markdown_html(answer, dark=False)
            tutor_div = (
                '<div class="cerebrum-tutor-note" style="margin-top:10px;padding:10px 12px;'
                'border-left:3px solid #7c3aed;background:rgba(139,92,246,0.08);border-radius:8px;'
                'font-size:13px;text-align:left;line-height:1.45;">'
                f'<b>Tutor Antigravity (RAG):</b><br>{rendered}</div>'
            )
            cleaned = TUTOR_BLOCK_RE.sub("", old_verso)
            m_pdf = PDF_REF_BLOCK_RE.search(cleaned)
            if m_pdf:
                pos = m_pdf.start()
                new_verso = cleaned[:pos] + tutor_div + cleaned[pos:]
            else:
                new_verso = cleaned + tutor_div
            note.fields[idx] = new_verso
            mw.col.update_note(note)
            card.load()
            if mw.reviewer.state == "answer":
                mw.reviewer._redraw_current_card()
            self.current_back_raw = new_verso
            self._eval_js("markSaved", msg_id)
            tooltip("Explicação do Antigravity salva no Verso!")
        except Exception as exc:
            tooltip(f"Erro ao salvar no Verso: {exc}")


class CerebrumAnalyticsDialog(QDialog):
    """Janela de estatisticas por disciplina, assunto e evolucao temporal."""

    def __init__(self, parent: Any) -> None:
        super().__init__(parent)
        self.setWindowTitle("Cerebrum.IA — Análise por Disciplina e Assunto")
        self.resize(1140, 760)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.web = AnkiWebView(parent=self, title="cerebrum_analytics")
        self.web.set_bridge_command(self._on_bridge_cmd, self)
        layout.addWidget(self.web)
        self.reload_data()

    def reload_data(self) -> None:
        if not mw or not mw.col:
            return
        data = compute_analytics(mw.col)
        head_html, body_html = build_analytics_page(data, is_night_mode())
        self.web.stdHtml(body_html, head=head_html, context=self)

    def apply_theme(self) -> None:
        dark = is_night_mode()
        self.web.eval(
            f"if (window.CerebrumAnalytics) {{ window.CerebrumAnalytics.setTheme({json.dumps(dark)}); }}"
        )

    def _on_bridge_cmd(self, cmd: str) -> Any:
        if cmd == "analytics|refresh":
            if mw and mw.col:
                data = compute_analytics(mw.col)
                self.web.eval(
                    f"if (window.CerebrumAnalytics) {{ window.CerebrumAnalytics.setData({json.dumps(data, ensure_ascii=False)}); }}"
                )
            return True
        if cmd == "analytics|close":
            self.close()
            return True
        return None


_DOCK: CerebrumRagDock | None = None
_ANALYTICS_DLG: CerebrumAnalyticsDialog | None = None
_SIMULADO_DLG: Any = None


class CerebrumSimuladoDialog(QDialog):
    """Janela de geracao de simulados com IA, aplicacao de prova e dashboard dedicado."""

    def __init__(self, parent: Any) -> None:
        super().__init__(parent)
        self.setWindowTitle("Cerebrum.IA — Simulados com IA e Dashboard")
        self.resize(1220, 800)
        self._cancel_event: threading.Event | None = None
        self._gen_seq = 0
        self._banca_filter = "ALL"
        self._disc_filter = "ALL"

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.web = AnkiWebView(parent=self, title="cerebrum_simulados")
        self.web.set_bridge_command(self._on_bridge_cmd, self)
        layout.addWidget(self.web)
        self.reload_data()

    def _eval_sim(self, fn_name: str, *args: Any) -> None:
        args_js = ", ".join(json.dumps(a, ensure_ascii=False) for a in args)
        self.web.eval(
            f"if (window.CerebrumSimulados && window.CerebrumSimulados.{fn_name}) "
            f"{{ window.CerebrumSimulados.{fn_name}({args_js}); }}"
        )

    def _build_init_payload(self) -> dict[str, Any]:
        catalog = collect_deck_catalog(mw.col) if (mw and mw.col) else {"decks": [], "disciplines": []}
        dash = compute_simulado_dashboard(DEFAULT_SIMULADOS_DB, self._banca_filter, self._disc_filter)
        return {
            "catalog": catalog,
            "dashboard": dash,
            "models": [list(x) for x in AGY_MODEL_CHOICES],
            "default_model": rag_core.DEFAULT_AGY_MODEL,
        }

    def reload_data(self) -> None:
        if not mw or not mw.col:
            return
        head_html, body_html = build_simulado_page(self._build_init_payload(), is_night_mode())
        self.web.stdHtml(body_html, head=head_html, context=self)

    def refresh_dashboard(self) -> None:
        dash = compute_simulado_dashboard(DEFAULT_SIMULADOS_DB, self._banca_filter, self._disc_filter)
        self._eval_sim("setDashboard", dash)
        if mw and mw.col:
            self._eval_sim("setCatalog", collect_deck_catalog(mw.col))

    def apply_theme(self) -> None:
        self._eval_sim("setTheme", is_night_mode())

    def _on_bridge_cmd(self, cmd: str) -> Any:
        if not isinstance(cmd, str) or not cmd.startswith("sim|"):
            return None
        try:
            data = json.loads(cmd[4:])
        except Exception:
            return None

        action = data.get("action")
        if action == "ready":
            return True
        if action == "filter_dashboard":
            self._banca_filter = str(data.get("banca") or "ALL")
            self._disc_filter = str(data.get("disc") or "ALL")
            self.refresh_dashboard()
            return True
        if action == "start_generate":
            self._start_generate(data)
            return True
        if action == "cancel_generate":
            if self._cancel_event is not None:
                self._cancel_event.set()
            return True
        if action == "open_simulado":
            sim = get_simulado(DEFAULT_SIMULADOS_DB, int(data.get("simuladoId") or 0))
            if sim:
                self._eval_sim("openSimulado", sim)
            else:
                tooltip("Simulado não encontrado.")
            return True
        if action == "delete_simulado":
            delete_simulado(DEFAULT_SIMULADOS_DB, int(data.get("simuladoId") or 0))
            self.refresh_dashboard()
            return True
        if action == "save_answer":
            save_question_answer(
                DEFAULT_SIMULADOS_DB,
                int(data.get("questionId") or 0),
                str(data.get("userAnswer") or ""),
                data.get("timeSpentSec"),
            )
            return True
        if action == "toggle_flag":
            toggle_question_flag(
                DEFAULT_SIMULADOS_DB,
                int(data.get("questionId") or 0),
                bool(data.get("flagged")),
            )
            return True
        if action == "finish_simulado":
            sim = finish_simulado(
                DEFAULT_SIMULADOS_DB,
                int(data.get("simuladoId") or 0),
                int(data.get("elapsedSec") or 0),
            )
            if sim:
                self._eval_sim("openSimulado", sim)
                self.refresh_dashboard()
            return True
        if action == "open_pdf":
            try:
                open_pdf_at_page(data.get("path", ""), int(data.get("page", 1) or 1))
            except Exception as exc:
                tooltip(f"Erro ao abrir PDF: {exc}")
            return True
        if action == "save_question_anki":
            self._save_question_to_anki(int(data.get("questionId") or 0))
            return True
        if action == "save_wrong_anki":
            self._save_wrong_to_anki(int(data.get("simuladoId") or 0))
            return True
        return None

    def _start_generate(self, data: dict[str, Any]) -> None:
        if not mw or not mw.col:
            return
        if self._cancel_event is not None:
            self._cancel_event.set()
        cancel_ev = threading.Event()
        self._cancel_event = cancel_ev
        self._gen_seq += 1
        seq = self._gen_seq

        deck = str(data.get("deck") or "ALL")
        disc_keys = [str(x) for x in (data.get("discKeys") or []) if str(x)]
        banca = str(data.get("banca") or "Cesgranrio")
        if banca not in BANCAS_CONFIG:
            banca = "Cesgranrio"
        mode = str(data.get("mode") or "ia")
        focus = str(data.get("focus") or "geral")
        total_q = max(3, min(70, int(data.get("totalQuestions") or 10)))
        model_id = str(data.get("modelId") or rag_core.DEFAULT_AGY_MODEL)
        time_lim_sec = max(0, int(data.get("timeLimitMin") or 0)) * 60
        title = str(data.get("title") or "").strip() or (
            f"Simulado {banca} ({total_q}q)"
        )

        seeds = extract_card_seeds(
            mw.col,
            deck_filter=deck,
            disc_keys=disc_keys,
            focus=focus,
            max_seeds=160,
        )
        if not seeds:
            self._eval_sim("onGenerationError", "Nenhum card encontrado nas disciplinas selecionadas.")
            return

        rag_db = rag_core.DB_PATH

        def on_prog(done: int, tot: int, msg: str) -> None:
            def _ui() -> None:
                if seq == self._gen_seq:
                    self._eval_sim("onProgress", done, tot, msg)
            mw.taskman.run_on_main(_ui)

        def worker() -> None:
            try:
                questions = generate_simulado_questions(
                    seeds=seeds,
                    banca=banca,
                    total_questions=total_q,
                    mode=mode,
                    focus=focus,
                    model_id=model_id,
                    rag_db_path=rag_db,
                    on_progress=on_prog,
                    cancel_event=cancel_ev,
                )
                if cancel_ev.is_set():
                    raise RuntimeError("Geração cancelada.")
                q_style = str(BANCAS_CONFIG[banca]["style"])
                sim_id = create_simulado(
                    DEFAULT_SIMULADOS_DB,
                    title=title,
                    deck=deck,
                    banca=banca,
                    question_style=q_style,
                    mode=mode,
                    focus=focus,
                    model_id=model_id,
                    questions=questions,
                    time_limit_sec=time_lim_sec,
                )
                sim = get_simulado(DEFAULT_SIMULADOS_DB, sim_id)

                def _ok() -> None:
                    if seq != self._gen_seq:
                        return
                    if sim:
                        self._eval_sim("openSimulado", sim)
                    self.refresh_dashboard()

                mw.taskman.run_on_main(_ok)
            except Exception as exc:
                err_txt = str(exc)

                def _err() -> None:
                    if seq == self._gen_seq:
                        self._eval_sim("onGenerationError", err_txt)

                mw.taskman.run_on_main(_err)

        threading.Thread(target=worker, daemon=True).start()

    def _add_note_for_question(self, q: dict[str, Any]) -> bool:
        if not mw or not mw.col or q.get("sent_to_anki"):
            return False
        model = (
            mw.col.models.by_name("Básico")
            or mw.col.models.by_name("Basic")
            or mw.col.models.current()
        )
        if not model:
            return False
        note = mw.col.new_note(model)
        f_idx = CerebrumRagDock._find_frente_index(note)
        b_idx = CerebrumRagDock._find_verso_index(note)
        front_h, back_h, tags = build_anki_card_fields_from_question(q)
        if f_idx < len(note.fields):
            note.fields[f_idx] = front_h
        if b_idx < len(note.fields):
            note.fields[b_idx] = back_h
        note.tags = tags
        did = mw.col.decks.id(q["discipline_key"]) if q.get("discipline_key") else mw.col.decks.current()["id"]
        mw.col.add_note(note, did)
        mark_question_sent_to_anki(DEFAULT_SIMULADOS_DB, int(q["id"]))
        return True

    def _save_question_to_anki(self, question_id: int) -> None:
        from .simulado_core import init_simulado_db
        conn = init_simulado_db(DEFAULT_SIMULADOS_DB)
        try:
            row = conn.execute("SELECT * FROM simulado_questions WHERE id = ?", (question_id,)).fetchone()
        finally:
            conn.close()
        if not row:
            tooltip("Questão não encontrada.")
            return
        q = dict(row)
        q["options"] = json.loads(q.pop("options_json") or "{}")
        if self._add_note_for_question(q):
            self._eval_sim("onQuestionSavedAnki", question_id)
            tooltip("Questão adicionada ao Anki!")
        else:
            tooltip("Questão já salva anteriormente ou modelo indisponível.")

    def _save_wrong_to_anki(self, simulado_id: int) -> None:
        sim = get_simulado(DEFAULT_SIMULADOS_DB, simulado_id)
        if not sim:
            return
        added = 0
        for q in sim.get("questions", []):
            if q.get("is_correct") == 0 and not q.get("sent_to_anki"):
                if self._add_note_for_question(q):
                    added += 1
        self._eval_sim("onWrongSavedAnki", added)
        tooltip(f"{added} questão(ões) errada(s) enviada(s) para o Anki!" if added else "Nenhuma errada pendente para enviar.")


def _open_simulados() -> None:
    global _SIMULADO_DLG
    if not _ANKI_AVAILABLE or not mw:
        return
    if _SIMULADO_DLG is None:
        _SIMULADO_DLG = CerebrumSimuladoDialog(mw)
    else:
        _SIMULADO_DLG.refresh_dashboard()
    _SIMULADO_DLG.show()
    _SIMULADO_DLG.raise_()
    _SIMULADO_DLG.activateWindow()


def _open_analytics() -> None:
    global _ANALYTICS_DLG
    if not _ANKI_AVAILABLE or not mw:
        return
    if _ANALYTICS_DLG is None:
        _ANALYTICS_DLG = CerebrumAnalyticsDialog(mw)
    else:
        _ANALYTICS_DLG.reload_data()
    _ANALYTICS_DLG.show()
    _ANALYTICS_DLG.raise_()
    _ANALYTICS_DLG.activateWindow()


def _ensure_dock(show: bool = True) -> CerebrumRagDock | None:
    global _DOCK
    if not _ANKI_AVAILABLE or not mw:
        return None
    if _DOCK is None:
        _DOCK = CerebrumRagDock(mw)
        mw.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, _DOCK)
        try:
            mw.resizeDocks([_DOCK], [400], Qt.Orientation.Horizontal)
        except Exception:
            pass
        _DOCK.hide()
    if show:
        _DOCK.show()
        _DOCK.raise_()
        if mw.reviewer and mw.reviewer.card:
            _DOCK.sync_card(mw.reviewer.card)
    return _DOCK


def _toggle_dock() -> None:
    dock = _ensure_dock(show=False)
    if dock is None:
        return
    if dock.isVisible():
        dock.hide()
    else:
        dock.show()
        dock.raise_()
        if mw.reviewer and mw.reviewer.card:
            dock.sync_card(mw.reviewer.card)


_SUN_SVG = (
    '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<circle cx="12" cy="12" r="4"/><path d="M12 2v2"/><path d="M12 20v2"/>'
    '<path d="m4.93 4.93 1.41 1.41"/><path d="m17.66 17.66 1.41 1.41"/>'
    '<path d="M2 12h2"/><path d="M20 12h2"/>'
    '<path d="m6.34 17.66-1.41 1.41"/><path d="m19.07 4.93-1.41 1.41"/></svg>'
)
_MOON_SVG = (
    '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/></svg>'
)


def _toggle_theme() -> None:
    if not _ANKI_AVAILABLE or not mw:
        return
    try:
        from aqt.theme import Theme, theme_manager

        dark_now = is_night_mode()
        target = Theme.LIGHT if dark_now else Theme.DARK
        mw.pm.set_theme(target)
        theme_manager.apply_style()
        _on_theme_did_change()
        if getattr(mw, "toolbar", None):
            mw.toolbar.draw()
        mw.reset()
        tooltip("Modo claro ativado." if dark_now else "Modo escuro ativado.")
    except Exception as exc:
        tooltip(f"Erro ao alternar tema: {exc}")


def _on_top_toolbar_links(links: list[str], toolbar: Any) -> None:
    try:
        links[:] = [
            lnk
            for lnk in links
            if not re.search(r"""(?:id\s*=\s*['"]?|pycmd\(['"])(?:browse|stats)\b""", lnk, re.I)
        ]
        links.append(
            toolbar.create_link(
                "cerebrum_simulados",
                "Simulados",
                _open_simulados,
                tip="Gerar Simulados com IA e Dashboard (Ctrl+Shift+M)",
                id="cerebrum_simulados",
            )
        )
        links.append(
            toolbar.create_link(
                "cerebrum_analytics",
                "Análise",
                _open_analytics,
                tip="Estatísticas por Disciplina, Assunto e Tempo (Ctrl+Shift+E)",
                id="cerebrum_analytics",
            )
        )
        links.append(
            toolbar.create_link(
                "cerebrum_rag",
                "Tutor IA",
                _toggle_dock,
                tip="Abrir/ocultar Tutor Antigravity + RAG (Ctrl+Shift+R)",
                id="cerebrum_rag",
            )
        )
        dark_now = is_night_mode()
        theme_link = toolbar.create_link(
            "cerebrum_theme",
            "Tema",
            _toggle_theme,
            tip=(
                "Alternar para modo claro (Ctrl+Shift+D)"
                if dark_now
                else "Alternar para modo escuro (Ctrl+Shift+D)"
            ),
            id="cerebrum_theme",
        )
        theme_svg = _SUN_SVG if dark_now else _MOON_SVG
        links.append(theme_link.replace(">Tema</a>", f">{theme_svg}</a>"))
    except Exception:
        pass


def _on_webview_will_set_content(web_content: Any, context: Any) -> None:
    ctx_name = type(context).__name__ if context is not None else ""
    css = get_webview_clean_css(ctx_name)
    if css:
        web_content.head += f'<style id="cerebrum-clean-ui">{css}</style>'
    if ctx_name == "Reviewer":
        web_content.body += get_reviewer_enhancer_script()
    elif ctx_name == "ReviewerBottomBar":
        web_content.body += """
<script>
(function() {
  function injectCerebrumBtns() {
    if (document.getElementById("cbExplainBtn")) return;
    var editBtn = document.querySelector("button[onclick*='edit']");
    if (!editBtn) return;
    editBtn.insertAdjacentHTML(
      "afterend",
      '<button type="button" id="cbExplainBtn" title="Explicar questão com Antigravity (RAG)" onclick="pycmd(\\'cerebrum_dock|explain\\');return false;">Explicar IA</button>' +
      '<button type="button" id="cbPdfBtn" title="Buscar trechos desta questão nos PDFs" onclick="pycmd(\\'cerebrum_dock|search\\');return false;">PDFs</button>'
    );
  }
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", injectCerebrumBtns);
  } else {
    injectCerebrumBtns();
  }
})();
</script>
"""


def _on_theme_did_change() -> None:
    if _DOCK is not None:
        _DOCK.apply_theme()
    if _ANALYTICS_DLG is not None and _ANALYTICS_DLG.isVisible():
        _ANALYTICS_DLG.apply_theme()
    if _SIMULADO_DLG is not None and _SIMULADO_DLG.isVisible():
        _SIMULADO_DLG.apply_theme()


def on_card_will_show(text: str, card: Any, kind: str) -> str:
    if kind not in ("reviewQuestion", "reviewAnswer") or 'class="cb-card-header"' in text:
        return text
    try:
        deck_name = mw.col.decks.name(card.did)
        _, disc_label = extract_discipline_from_deck(deck_name)
        note = card.note()
        _, topic_label = extract_topic_from_tags(" ".join(note.tags))
        topic_html = (
            f'<span class="cb-topic-pill">{html.escape(topic_label)}</span>'
            if topic_label and topic_label != "Sem assunto"
            else ""
        )
        header = (
            '<div class="cb-card-header">'
            f'<span class="cb-disc-pill">{html.escape(disc_label)}</span>'
            f"{topic_html}</div>"
        )
        return header + text
    except Exception:
        return text


def on_reviewer_show_card(card: Any) -> None:
    if _DOCK is not None:
        _DOCK.sync_card(card)


def on_js_message(handled: tuple[bool, Any], message: str, context: Any) -> tuple[bool, Any]:
    if not isinstance(message, str):
        return handled

    if message.startswith("cerebrum_pdf|"):
        try:
            parts = message.split("|", 2)
            if len(parts) != 3:
                tooltip("Link de PDF inválido.")
                return (True, None)
            pdf_path = Path(urllib.parse.unquote(parts[1])).resolve()
            try:
                page = max(1, int(parts[2]))
            except ValueError:
                page = 1
            open_pdf_at_page(pdf_path, page)
        except Exception as exc:
            tooltip(f"Erro ao abrir PDF: {exc}")
        return (True, None)

    if message.startswith("cerebrum_dock|"):
        action = message.split("|", 1)[1].strip()
        if action == "toggle":
            _toggle_dock()
            return (True, None)
        dock = _ensure_dock(show=True)
        if dock is not None:
            if mw.reviewer and mw.reviewer.card:
                dock.sync_card(mw.reviewer.card)
            if action == "search":
                dock.search_current_card()
            elif action == "explain":
                dock.explain_current_card()
            elif action == "fix":
                dock.fix_current_card()
        return (True, None)

    return handled


def _on_main_window_init() -> None:
    try:
        cfg = mw.addonManager.getConfig(__name__)
        if isinstance(cfg, dict):
            configure_runtime(cfg)
    except Exception:
        pass
    try:
        icon_candidates = [Path(sys.executable).resolve().parent / "icon.ico"]
        local_app = os.environ.get("LOCALAPPDATA", "")
        if local_app:
            icon_candidates.append(Path(local_app) / "Programs" / "Anki" / "icon.ico")
        for icon_path in icon_candidates:
            if icon_path.is_file():
                icon = QIcon(str(icon_path))
                mw.setWindowIcon(icon)
                if getattr(mw, "app", None):
                    mw.app.setWindowIcon(icon)
                break
    except Exception:
        pass
    try:
        if getattr(mw, "toolbar", None) and getattr(mw.toolbar, "web", None):
            mw.toolbar.web.setFixedHeight(52)
    except Exception:
        pass
    _ensure_dock(show=False)
    act_simulados = QAction("Simulados com IA e Dashboard", mw)
    act_simulados.setShortcut(QKeySequence("Ctrl+Shift+M"))
    act_simulados.triggered.connect(_open_simulados)
    mw.form.menuTools.addAction(act_simulados)

    act_analytics = QAction("Análise por Disciplina e Assunto", mw)
    act_analytics.setShortcut(QKeySequence("Ctrl+Shift+E"))
    act_analytics.triggered.connect(_open_analytics)
    mw.form.menuTools.addAction(act_analytics)

    act = QAction("Tutor Antigravity (RAG)", mw)
    act.setShortcut(QKeySequence("Ctrl+Shift+R"))
    act.triggered.connect(_toggle_dock)
    mw.form.menuTools.addAction(act)

    act_theme = QAction("Alternar Modo Claro / Escuro", mw)
    act_theme.setShortcut(QKeySequence("Ctrl+Shift+D"))
    act_theme.triggered.connect(_toggle_theme)
    mw.form.menuTools.addAction(act_theme)


if _ANKI_AVAILABLE:
    gui_hooks.main_window_did_init.append(_on_main_window_init)
    gui_hooks.top_toolbar_did_init_links.append(_on_top_toolbar_links)
    gui_hooks.webview_will_set_content.append(_on_webview_will_set_content)
    if hasattr(gui_hooks, "theme_did_change"):
        gui_hooks.theme_did_change.append(_on_theme_did_change)
    gui_hooks.webview_did_receive_js_message.append(on_js_message)
    gui_hooks.card_will_show.append(on_card_will_show)
    gui_hooks.reviewer_did_show_question.append(on_reviewer_show_card)
    gui_hooks.reviewer_did_show_answer.append(on_reviewer_show_card)
    gui_hooks.profile_will_close.append(shutdown_tutor_client)
