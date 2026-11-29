"""Chatbot Tutor conectado ao RAG local e ao Antigravity CLI."""

from __future__ import annotations

import json
import os
import re
import shlex
import shutil
import subprocess
from typing import Any

from cerebrum.db import db_create_card, db_get_stats, db_update_card, db_upsert_caderno_erro
from cerebrum.rag import search_rag

ACTION_RE = re.compile(r"<<<CEREBRUM_ACTION>>>\s*(\{.*?\})\s*<<<END_ACTION>>>", re.DOTALL)


def _resolve_cli_command() -> list[str] | None:
    custom = os.environ.get("ANTIGRAVITY_CLI_CMD")
    if custom:
        return shlex.split(custom)
    for candidate in ("agy", "antigravity"):
        found = shutil.which(candidate)
        if found:
            return [found, "--disable-slash-commands", "--effort", "low", "--output-format", "text", "-p"]
    return None


def ask_tutor(
    question: str,
    user_id: int | None = None,
    concurso_id: int | None = None,
    disciplina: str | None = None,
    limit: int = 5,
    card_context: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Consulta o RAG local (com contexto da questão ativa) e atualiza o Caderno de Erros."""
    search_query = question
    if card_context:
        ctx_hint = f"{card_context.get('assunto', '')} {card_context.get('pergunta', '')[:160]}".strip()
        search_query = f"{question} {ctx_hint}".strip()
        if not disciplina and card_context.get("materia_nome"):
            disciplina = card_context["materia_nome"]

    hits = search_rag(search_query, disciplina=disciplina, limit=limit)

    context_blocks = []
    sources = []
    for idx, h in enumerate(hits, 1):
        context_blocks.append(
            f"[Fonte {idx}: {h['filename']} | Página {h['page']} | Cursinho: {h['cursinho']} | Disciplina: {h['disciplina']}]\n"
            f"{h['content']}"
        )
        sources.append(
            {
                "filename": h["filename"],
                "file_path": h["file_path"],
                "page": h["page"],
                "cursinho": h["cursinho"],
                "disciplina": h["disciplina"],
                "videoaula_url": h["videoaula_url"],
            }
        )

    weak_summary = ""
    if user_id and concurso_id:
        stats = db_get_stats(user_id, concurso_id)
        if stats["assuntos_fracos"]:
            top_weak = ", ".join(
                f"{a['assunto']} ({a['taxa_acerto']}%)" for a in stats["assuntos_fracos"][:5]
            )
            weak_summary = f"\nAssuntos com menor acerto do aluno: {top_weak}\n"

    card_block = ""
    if card_context:
        card_block = (
            f"\n=== QUESTÃO ATUAL EM ESTUDO ===\n"
            f"Matéria: {card_context.get('materia_nome', '')} | Assunto: {card_context.get('assunto', '')}\n"
            f"Pergunta: {card_context.get('pergunta', '')}\n"
            f"Resposta/Gabarito: {card_context.get('resposta', '')}\n"
        )

    prompt = (
        "Você é um tutor objetivo para concursos bancários (Caixa, Banco do Brasil e BNB). "
        "Responda em PT-BR de forma direta e clara com base nos trechos recuperados abaixo. "
        "Indique ao final qual PDF e página o aluno deve revisar.\n"
        "CAPACIDADES DE EDIÇÃO NO APP:\n"
        "- Se o aluno pedir para ALTERAR/CORRIGIR/REFORMATAR o enunciado ou a resposta da questão atual, "
        "inclua no FINAL da sua resposta exatamente este bloco JSON:\n"
        '<<<CEREBRUM_ACTION>>>{"action":"update_card","pergunta":"<enunciado completo atualizado>","resposta":"<resposta/gabarito completo atualizado>"}<<<END_ACTION>>>\n'
        "- Se o aluno pedir para CRIAR questões novas parecidas, inclua no FINAL da sua resposta exatamente este bloco JSON:\n"
        '<<<CEREBRUM_ACTION>>>{"action":"create_cards","cards":[{"pergunta":"<enunciado com alternativas se aplicável>","resposta":"<gabarito e comentário>","assunto":"<assunto>"}]}<<<END_ACTION>>>\n'
        "- Se o aluno pedir para ADICIONAR/ANOTAR algo no CADERNO DE ERROS, inclua no FINAL da sua resposta exatamente este bloco JSON bem resumido:\n"
        '<<<CEREBRUM_ACTION>>>{"action":"add_to_notebook","resumo_erro":"<1 linha curta do erro/dúvida>","ponto_chave":"<1 a 2 linhas com a regra/macete para não errar>"}<<<END_ACTION>>>\n'
        "Só inclua o bloco <<<CEREBRUM_ACTION>>> se o aluno pedir explicitamente.\n"
        f"{weak_summary}{card_block}\n"
        "=== TRECHOS RECUPERADOS DO MATERIAL ===\n"
        + ("\n\n".join(context_blocks) if context_blocks else "Nenhum trecho encontrado no índice RAG.")
        + f"\n\n=== DÚVIDA DO ALUNO ===\n{question}\n"
    )

    cli_cmd = _resolve_cli_command()
    used_cli = False
    if not cli_cmd:
        answer = (
            "Antigravity CLI não encontrado no PATH (defina ANTIGRAVITY_CLI_CMD se necessário). "
            "Abaixo estão os trechos mais relevantes encontrados nos seus PDFs:\n\n"
            + ("\n\n".join(context_blocks) if context_blocks else "Nenhum PDF indexado ainda.")
        )
    else:
        try:
            creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
            proc = subprocess.run(
                [*cli_cmd, prompt],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=90,
                check=False,
                creationflags=creationflags,
            )
            if proc.returncode == 0 and proc.stdout.strip():
                answer = proc.stdout.strip()
                used_cli = True
            else:
                err = (proc.stderr or proc.stdout or f"exit={proc.returncode}").strip()
                answer = f"Erro ao chamar Antigravity CLI ({err}). Fontes encontradas listadas abaixo."
        except Exception as exc:
            answer = f"Falha ao executar Antigravity CLI: {exc}. Fontes encontradas listadas abaixo."

    # Processa ações estruturadas (editar questão atual ou criar questões parecidas)
    action_result: dict[str, Any] | None = None
    if used_cli and card_context:
        m = ACTION_RE.search(answer)
        if m:
            try:
                payload = json.loads(m.group(1))
                act = payload.get("action")
                if act == "update_card" and card_context.get("id") and card_context.get("materia_id"):
                    new_q = (payload.get("pergunta") or card_context.get("pergunta") or "").strip()
                    new_a = (payload.get("resposta") or card_context.get("resposta") or "").strip()
                    db_update_card(
                        int(card_context["id"]),
                        int(card_context["materia_id"]),
                        new_q,
                        new_a,
                        card_context.get("assunto", ""),
                        card_context.get("pdf_path"),
                        card_context.get("pdf_page"),
                        card_context.get("tipo"),
                    )
                    action_result = {"type": "updated", "pergunta": new_q, "resposta": new_a}
                elif act == "create_cards" and card_context.get("materia_id"):
                    created_ids = []
                    for c in payload.get("cards", []):
                        pq = (c.get("pergunta") or "").strip()
                        pr = (c.get("resposta") or "").strip()
                        if pq and pr:
                            cid = db_create_card(
                                int(card_context["materia_id"]),
                                pq,
                                pr,
                                (c.get("assunto") or card_context.get("assunto") or "").strip(),
                                card_context.get("pdf_path"),
                                card_context.get("pdf_page"),
                                "questao",
                            )
                            created_ids.append(cid)
                    if created_ids:
                        action_result = {"type": "created", "count": len(created_ids)}
                elif act == "add_to_notebook" and user_id:
                    first_src = sources[0] if sources else {}
                    db_upsert_caderno_erro(
                        user_id=user_id,
                        resumo_erro=(payload.get("resumo_erro") or question).strip()[:160],
                        ponto_chave=(payload.get("ponto_chave") or "").strip()[:240],
                        materia=card_context.get("materia_nome", disciplina or ""),
                        assunto=card_context.get("assunto", ""),
                        flashcard_id=card_context.get("id"),
                        pdf_path=first_src.get("file_path") or card_context.get("pdf_path"),
                        pdf_page=first_src.get("page") or card_context.get("pdf_page"),
                    )
                    action_result = {"type": "notebook_saved"}
                answer = ACTION_RE.sub("", answer).strip()
            except Exception:
                pass

    return {
        "answer": answer,
        "sources": sources,
        "used_cli": used_cli,
        "notebook_updated": bool(action_result and action_result.get("type") == "notebook_saved"),
        "action_result": action_result,
    }
