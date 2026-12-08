"""Calculo puro de estatisticas por disciplina, assunto e evolucao temporal no Anki."""

from __future__ import annotations

import re
import time
from collections import defaultdict
from datetime import date, datetime, timedelta
from typing import Any

_PT_ACCENTS = {
    "lingua": "Língua",
    "matematica": "Matemática",
    "raciocinio": "Raciocínio",
    "logico": "Lógico",
    "logicas": "Lógicas",
    "logica": "Lógica",
    "etica": "Ética",
    "estatistica": "Estatística",
    "estatisticas": "Estatísticas",
    "informatica": "Informática",
    "negociacao": "Negociação",
    "credito": "Crédito",
    "creditos": "Créditos",
    "legislacao": "Legislação",
    "autorregulacao": "Autorregulação",
    "bancario": "Bancário",
    "bancarios": "Bancários",
    "bancaria": "Bancária",
    "bancarias": "Bancárias",
    "especificos": "Específicos",
    "especifico": "Específico",
    "compreensao": "Compreensão",
    "interpretacao": "Interpretação",
    "coesao": "Coesão",
    "coerencia": "Coerência",
    "fonetica": "Fonética",
    "acentuacao": "Acentuação",
    "formacao": "Formação",
    "oracao": "Oração",
    "periodo": "Período",
    "funcoes": "Funções",
    "funcao": "Função",
    "colocacao": "Colocação",
    "pontuacao": "Pontuação",
    "concordancia": "Concordância",
    "regencia": "Regência",
    "redacao": "Redação",
    "comunicacoes": "Comunicações",
    "comunicacao": "Comunicação",
    "vocabulario": "Vocabulário",
    "equivalencias": "Equivalências",
    "equivalencia": "Equivalência",
    "argumentacao": "Argumentação",
    "basicas": "Básicas",
    "basica": "Básica",
    "basico": "Básico",
    "numeros": "Números",
    "numericos": "Numéricos",
    "numericas": "Numéricas",
    "razao": "Razão",
    "razoes": "Razões",
    "proporcao": "Proporção",
    "equacoes": "Equações",
    "equacao": "Equação",
    "exponencial": "Exponencial",
    "logaritmica": "Logarítmica",
    "sequencias": "Sequências",
    "combinatoria": "Combinatória",
    "binomio": "Binômio",
    "operacoes": "Operações",
    "operacao": "Operação",
    "amortizacao": "Amortização",
    "analise": "Analise",
    "apresentacao": "Apresentação",
    "posicao": "Posição",
    "media": "Média",
    "medias": "Médias",
    "dispersao": "Dispersão",
    "variancia": "Variância",
    "padrao": "Padrão",
    "distribuicoes": "Distribuições",
    "covariancia": "Covariância",
    "correlacao": "Correlação",
    "regressao": "Regressão",
    "orgaos": "Órgãos",
    "politica": "Política",
    "monetaria": "Monetária",
    "orcamento": "Orçamento",
    "publico": "Público",
    "publica": "Pública",
    "divida": "Dívida",
    "cambio": "Câmbio",
    "interbancario": "Interbancário",
    "seguro": "Seguro",
    "salario": "Salário",
    "salarial": "Salarial",
    "negocios": "Negócios",
    "transformacao": "Transformação",
    "seguranca": "Segurança",
    "informacao": "Informação",
    "ameacas": "Ameaças",
    "protecao": "Proteção",
    "organizacao": "Organização",
    "organizacional": "Organizacional",
    "apresentacoes": "Apresentações",
    "planilhas": "Planilhas",
    "eletronicas": "Eletrônicas",
    "computacao": "Computação",
    "multimidia": "Multimídia",
    "inteligencia": "Inteligência",
    "gestao": "Gestão",
    "decisao": "Decisão",
    "decisorio": "Decisório",
    "tecnicas": "Técnicas",
    "segmentacao": "Segmentação",
    "empatica": "Empática",
    "consumidor": "Consumidor",
    "deficiencia": "Deficiência",
    "prevencao": "Prevenção",
    "corrupcao": "Corrupção",
    "anticorrupcao": "Anticorrupção",
    "cibernetica": "Cibernética",
    "governanca": "Governança",
    "administracao": "Administração",
    "lideranca": "Liderança",
    "motivacao": "Motivação",
    "saude": "Saúde",
    "distancia": "Distância",
    "metodologias": "Metodologias",
    "ageis": "Ágeis",
    "ciencia": "Ciência",
    "juridico": "Jurídico",
    "titulos": "Títulos",
}
_PT_ACCENTS["analise"] = "Análise"

_UPPER_TOKENS = {
    "bb", "bnb", "caixa", "sfn", "spb", "pix", "sac", "vpl", "tir", "crm", "bi", "lgpd",
    "cdc", "sarb", "cmn", "copom", "selic", "fgts", "pis", "iso", "iec", "ti", "ia", "pa",
    "pg", "mmc", "mdc", "tea", "xp", "fne", "bndes", "finame", "bndespar", "tic", "ead",
    "se", "que", "sql", "api", "dns", "http", "https", "vpn", "tls", "ssl", "lc", "cdb",
}
_LOWER_WORDS = {"de", "da", "do", "das", "dos", "e", "em", "para", "com", "ou", "a", "o", "ao", "no", "na"}


def prettify_topic_slug(slug: str) -> str:
    """Converte 'sistema_financeiro_nacional_sfn' em 'Sistema Financeiro Nacional (SFN)' ou legivel."""
    raw = (slug or "").strip()
    if not raw:
        return "Sem assunto"
    parts = [p for p in re.split(r"[_\-]+", raw) if p]
    out: list[str] = []
    for idx, part in enumerate(parts):
        low = part.lower()
        if low in _UPPER_TOKENS:
            out.append(low.upper())
        elif low in _PT_ACCENTS:
            out.append(_PT_ACCENTS[low])
        elif idx > 0 and low in _LOWER_WORDS:
            out.append(low)
        else:
            out.append(part.capitalize())
    return " ".join(out) if out else "Sem assunto"


def extract_deck_and_discipline(deck_name: str) -> tuple[str, str, str]:
    """Retorna (root_deck, disc_key, disc_label), separando todos os sub-baralhos por baralho raiz."""
    name = (deck_name or "").strip() or "Geral"
    if "::" in name:
        root_deck, sub = name.split("::", 1)
        root_clean = root_deck.strip() or "Geral"
        sub_clean = sub.strip() or root_clean
        return (root_clean, name, sub_clean)
    return (name, name, name)


def extract_discipline_from_deck(deck_name: str) -> tuple[str, str]:
    """Wrapper compativel retornando (disc_key, disc_label)."""
    _root, disc_key, disc_label = extract_deck_and_discipline(deck_name)
    return (disc_key, disc_label)


def extract_topic_from_tags(tags_raw: str) -> tuple[str, str]:
    """Extrai (topic_slug, topic_label) a partir das tags da nota no Anki."""
    for tag in (tags_raw or "").split():
        if tag.lower().startswith("topico::"):
            slug = tag.split("::", 1)[1].strip()
            if slug:
                return (slug, prettify_topic_slug(slug))
    return ("sem_assunto", "Sem assunto")


def _compute_delta(revs: list[tuple[date, int]], ref_today: date) -> float | None:
    """Calcula variacao recente em pontos percentuais: ultimos 14d vs 14d anteriores, ou metade/metade."""
    if len(revs) < 4:
        return None
    cutoff_recent = ref_today - timedelta(days=13)
    cutoff_prev = ref_today - timedelta(days=27)

    rec = [e for d, e in revs if d >= cutoff_recent]
    prev = [e for d, e in revs if cutoff_prev <= d < cutoff_recent]
    if len(rec) >= 3 and len(prev) >= 3:
        acc_rec = 100.0 * sum(1 for e in rec if e >= 2) / len(rec)
        acc_prev = 100.0 * sum(1 for e in prev if e >= 2) / len(prev)
        return round(acc_rec - acc_prev, 1)

    if len(revs) >= 6:
        mid = len(revs) // 2
        first = [e for _, e in revs[:mid]]
        second = [e for _, e in revs[mid:]]
        acc1 = 100.0 * sum(1 for e in first if e >= 2) / len(first)
        acc2 = 100.0 * sum(1 for e in second if e >= 2) / len(second)
        return round(acc2 - acc1, 1)
    return None


def _disc_sort_key(item: dict[str, Any]) -> tuple[int, str]:
    label = item["label"]
    m = re.match(r"^(\d{2})\s+", label)
    if m:
        return (0, f"{int(m.group(1)):02d}_{label}")
    return (1, f"{-item['reviews']:09d}_{label.lower()}")


def compute_analytics_from_rows(
    decks_by_id: dict[int, str],
    card_rows: list[tuple[Any, ...]],
    revlog_rows: list[tuple[Any, ...]],
    days_rollover_hour: int = 4,
    ref_today: date | None = None,
) -> dict[str, Any]:
    """Calcula estatisticas por baralho, disciplina, assunto e raio-x diario."""
    today = ref_today or datetime.fromtimestamp(time.time() - days_rollover_hour * 3600).date()

    card_meta: dict[int, tuple[str, str, str, str, str]] = {}
    deck_stats: dict[str, dict[str, Any]] = {}
    disc_stats: dict[str, dict[str, Any]] = {}
    topic_stats: dict[tuple[str, str, str], dict[str, Any]] = {}

    studied_cards = 0
    mature_cards = 0

    for cid_raw, did_raw, queue, ctype, ivl, reps, lapses, tags_raw in card_rows:
        cid = int(cid_raw)
        did = int(did_raw)
        deck_name = decks_by_id.get(did, "Geral")
        root_deck, disc_key, disc_label = extract_deck_and_discipline(deck_name)
        topic_slug, topic_label = extract_topic_from_tags(tags_raw or "")
        card_meta[cid] = (root_deck, disc_key, disc_label, topic_slug, topic_label)

        is_studied = int(reps or 0) > 0
        is_mature = int(ivl or 0) >= 21
        if is_studied:
            studied_cards += 1
        if is_mature:
            mature_cards += 1

        rk_entry = deck_stats.setdefault(
            root_deck,
            {
                "key": root_deck,
                "label": root_deck,
                "total_cards": 0,
                "studied_cards": 0,
                "mature_cards": 0,
                "reviews": 0,
                "correct": 0,
                "time_ms": 0,
                "time_cnt": 0,
                "_revs": [],
            },
        )
        rk_entry["total_cards"] += 1
        if is_studied:
            rk_entry["studied_cards"] += 1
        if is_mature:
            rk_entry["mature_cards"] += 1

        d_entry = disc_stats.setdefault(
            disc_key,
            {
                "key": disc_key,
                "label": disc_label,
                "deck": root_deck,
                "total_cards": 0,
                "studied_cards": 0,
                "mature_cards": 0,
                "reviews": 0,
                "correct": 0,
                "time_ms": 0,
                "time_cnt": 0,
                "_revs": [],
            },
        )
        d_entry["total_cards"] += 1
        if is_studied:
            d_entry["studied_cards"] += 1
        if is_mature:
            d_entry["mature_cards"] += 1

        t_key = (root_deck, disc_key, topic_slug)
        t_entry = topic_stats.setdefault(
            t_key,
            {
                "slug": topic_slug,
                "label": topic_label,
                "deck": root_deck,
                "discipline": disc_label,
                "discipline_key": disc_key,
                "total_cards": 0,
                "studied_cards": 0,
                "reviews": 0,
                "correct": 0,
                "_revs": [],
            },
        )
        t_entry["total_cards"] += 1
        if is_studied:
            t_entry["studied_cards"] += 1

    daily_map: dict[date, dict[str, Any]] = {}
    day_items_map: dict[date, dict[tuple[str, str, str, str, str], list[int]]] = defaultdict(dict)
    day_hours_map: dict[date, dict[tuple[int, str, str], list[int]]] = defaultdict(dict)
    all_revs: list[tuple[date, int]] = []
    total_time_ms = 0
    total_time_cnt = 0

    for rid_raw, cid_raw, ease_raw, _ivl, time_raw, _rtype in revlog_rows:
        cid = int(cid_raw)
        meta = card_meta.get(cid)
        if meta is None:
            continue
        root_deck, disc_key, disc_label, topic_slug, topic_label = meta
        ease = int(ease_raw)
        is_ok = 1 if ease >= 2 else 0
        ts_sec = int(rid_raw) / 1000.0
        rev_dt_local = datetime.fromtimestamp(ts_sec)
        rev_day = datetime.fromtimestamp(ts_sec - days_rollover_hour * 3600).date()
        rev_hour = rev_dt_local.hour

        all_revs.append((rev_day, ease))
        t_ms = int(time_raw or 0)
        valid_ms = t_ms if 0 < t_ms <= 600_000 else 0
        if valid_ms:
            total_time_ms += valid_ms
            total_time_cnt += 1

        rk_entry = deck_stats[root_deck]
        rk_entry["reviews"] += 1
        rk_entry["correct"] += is_ok
        rk_entry["_revs"].append((rev_day, ease))
        if valid_ms:
            rk_entry["time_ms"] += valid_ms
            rk_entry["time_cnt"] += 1

        d_entry = disc_stats[disc_key]
        d_entry["reviews"] += 1
        d_entry["correct"] += is_ok
        d_entry["_revs"].append((rev_day, ease))
        if valid_ms:
            d_entry["time_ms"] += valid_ms
            d_entry["time_cnt"] += 1

        t_entry = topic_stats[(root_deck, disc_key, topic_slug)]
        t_entry["reviews"] += 1
        t_entry["correct"] += is_ok
        t_entry["_revs"].append((rev_day, ease))

        day_bucket = daily_map.get(rev_day)
        if day_bucket is None:
            day_bucket = {
                "total": 0,
                "correct": 0,
                "time_ms": 0,
                "by_deck": defaultdict(lambda: [0, 0, 0]),
                "by_disc": defaultdict(lambda: [0, 0, 0]),
            }
            daily_map[rev_day] = day_bucket
        day_bucket["total"] += 1
        day_bucket["correct"] += is_ok
        day_bucket["time_ms"] += valid_ms

        bdk = day_bucket["by_deck"][root_deck]
        bdk[0] += 1
        bdk[1] += is_ok
        bdk[2] += valid_ms

        bd = day_bucket["by_disc"][disc_key]
        bd[0] += 1
        bd[1] += is_ok
        bd[2] += valid_ms

        item_key = (root_deck, disc_key, disc_label, topic_slug, topic_label)
        di = day_items_map[rev_day].get(item_key)
        if di is None:
            di = [0, 0, 0]
            day_items_map[rev_day][item_key] = di
        di[0] += 1
        di[1] += is_ok
        di[2] += valid_ms

        hr_key = (rev_hour, root_deck, disc_key)
        dh = day_hours_map[rev_day].get(hr_key)
        if dh is None:
            dh = [0, 0]
            day_hours_map[rev_day][hr_key] = dh
        dh[0] += 1
        dh[1] += is_ok

    total_cards = len(card_rows)
    total_reviews = len(all_revs)
    total_correct = sum(1 for _, e in all_revs if e >= 2)
    overall_acc = round(100.0 * total_correct / total_reviews, 1) if total_reviews else None

    d7_start = today - timedelta(days=6)
    d14_start = today - timedelta(days=13)
    rec7 = [e for d, e in all_revs if d >= d7_start]
    prev7 = [e for d, e in all_revs if d14_start <= d < d7_start]
    delta_7d: float | None = None
    if rec7 and prev7:
        a7 = 100.0 * sum(1 for e in rec7 if e >= 2) / len(rec7)
        ap7 = 100.0 * sum(1 for e in prev7 if e >= 2) / len(prev7)
        delta_7d = round(a7 - ap7, 1)

    active_days = set(daily_map.keys())
    streak_days = 0
    cursor = today if today in active_days else (today - timedelta(days=1))
    while cursor in active_days:
        streak_days += 1
        cursor -= timedelta(days=1)

    decks_out: list[dict[str, Any]] = []
    for dk in deck_stats.values():
        revs_list = dk.pop("_revs")
        r_cnt = dk["reviews"]
        t_cnt = dk.pop("time_cnt")
        t_ms = dk.pop("time_ms")
        dk["accuracy"] = round(100.0 * dk["correct"] / r_cnt, 1) if r_cnt else None
        dk_rec7 = [e for d, e in revs_list if d >= d7_start]
        dk_prev7 = [e for d, e in revs_list if d14_start <= d < d7_start]
        if dk_rec7 and dk_prev7:
            dk["delta_7d"] = round(
                (100.0 * sum(1 for e in dk_rec7 if e >= 2) / len(dk_rec7))
                - (100.0 * sum(1 for e in dk_prev7 if e >= 2) / len(dk_prev7)),
                1,
            )
        else:
            dk["delta_7d"] = _compute_delta(revs_list, today)
        dk["avg_time_sec"] = round((t_ms / t_cnt) / 1000.0, 1) if t_cnt else None
        decks_out.append(dk)
    decks_out.sort(key=lambda x: (-x["reviews"], -x["total_cards"], x["label"].lower()))

    disciplines_out: list[dict[str, Any]] = []
    for d in disc_stats.values():
        revs_list = d.pop("_revs")
        r_cnt = d["reviews"]
        t_cnt = d.pop("time_cnt")
        t_ms = d.pop("time_ms")
        d["accuracy"] = round(100.0 * d["correct"] / r_cnt, 1) if r_cnt else None
        d["delta_recent"] = _compute_delta(revs_list, today)
        d["avg_time_sec"] = round((t_ms / t_cnt) / 1000.0, 1) if t_cnt else None
        disciplines_out.append(d)
    disciplines_out.sort(key=_disc_sort_key)

    topics_out: list[dict[str, Any]] = []
    for t in topic_stats.values():
        revs_list = t.pop("_revs")
        r_cnt = t["reviews"]
        t["accuracy"] = round(100.0 * t["correct"] / r_cnt, 1) if r_cnt else None
        t["delta_recent"] = _compute_delta(revs_list, today)
        topics_out.append(t)
    topics_out.sort(
        key=lambda x: (
            x["accuracy"] is None,
            x["accuracy"] if x["accuracy"] is not None else 999.0,
            -x["reviews"],
            x["label"],
        )
    )

    weak_topics = [t for t in topics_out if t["reviews"] >= 3 and t["accuracy"] is not None][:8]

    sorted_dates = sorted(daily_map.keys())
    daily_out: list[dict[str, Any]] = []
    for d_date in sorted_dates:
        b = daily_map[d_date]
        tot = b["total"]
        cor = b["correct"]
        daily_out.append(
            {
                "date": d_date.isoformat(),
                "total": tot,
                "correct": cor,
                "wrong": tot - cor,
                "acc": round(100.0 * cor / tot, 1) if tot else 0.0,
                "time_sec": round(b["time_ms"] / 1000.0, 1),
                "by_deck": {k: [v[0], v[1], round(v[2] / 1000.0, 1)] for k, v in b["by_deck"].items()},
                "by_disc": {k: [v[0], v[1], round(v[2] / 1000.0, 1)] for k, v in b["by_disc"].items()},
            }
        )

    detail_dates = sorted_dates[-180:]
    if today in daily_map and today not in detail_dates:
        detail_dates.append(today)
    daily_details: dict[str, dict[str, Any]] = {}
    for d_date in detail_dates:
        items_list = [
            [r_dk, d_k, d_lbl, t_slug, t_lbl, vals[0], vals[1], round(vals[2] / 1000.0, 1)]
            for (r_dk, d_k, d_lbl, t_slug, t_lbl), vals in day_items_map[d_date].items()
        ]
        items_list.sort(key=lambda x: (-x[5], x[2], x[4]))
        hours_list = [
            [hr, r_dk, d_k, vals[0], vals[1]]
            for (hr, r_dk, d_k), vals in day_hours_map[d_date].items()
        ]
        hours_list.sort(key=lambda x: (x[0], x[1], x[2]))
        daily_details[d_date.isoformat()] = {
            "items": items_list,
            "hours": hours_list,
        }

    summary = {
        "total_reviews": total_reviews,
        "accuracy": overall_acc,
        "delta_7d": delta_7d,
        "studied_cards": studied_cards,
        "total_cards": total_cards,
        "coverage_pct": round(100.0 * studied_cards / total_cards, 1) if total_cards else 0.0,
        "mature_cards": mature_cards,
        "avg_time_sec": round((total_time_ms / total_time_cnt) / 1000.0, 1) if total_time_cnt else None,
        "streak_days": streak_days,
        "today": today.isoformat(),
    }

    return {
        "summary": summary,
        "decks": decks_out,
        "disciplines": disciplines_out,
        "topics": topics_out,
        "weak_topics": weak_topics,
        "daily": daily_out,
        "daily_details": daily_details,
    }


def compute_analytics(col: Any, days_rollover_hour: int = 4) -> dict[str, Any]:
    """Extrai dados ao vivo da colecao Anki (read-only) e computa todas as metricas."""
    decks_by_id: dict[int, str] = {}
    for item in col.decks.all_names_and_ids():
        did = int(item.id if hasattr(item, "id") else item["id"])
        name = str(item.name if hasattr(item, "name") else item["name"])
        decks_by_id[did] = name

    card_rows = col.db.all(
        "SELECT c.id, c.did, c.queue, c.type, c.ivl, c.reps, c.lapses, n.tags "
        "FROM cards c JOIN notes n ON n.id = c.nid"
    )
    revlog_rows = col.db.all("SELECT id, cid, ease, ivl, time, type FROM revlog ORDER BY id ASC")
    return compute_analytics_from_rows(decks_by_id, card_rows, revlog_rows, days_rollover_hour=days_rollover_hour)
