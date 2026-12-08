"""Dashboard HTML/CSS/SVG de Estatisticas por Disciplina, Assunto e Tempo no padrao Cerebrum.IA."""

from __future__ import annotations

import json
from typing import Any


def build_analytics_page(data: dict[str, Any], dark: bool) -> tuple[str, str]:
    """Retorna (head_html, body_html) para AnkiWebView.stdHtml com graficos SVG interativos e ZERO emojis."""
    data_json = json.dumps(data, ensure_ascii=False)
    dark_class = "dark" if dark else ""

    head_html = """
<link href="https://fonts.googleapis.com/css2?family=Outfit:wght@400;500;600;700&display=swap" rel="stylesheet">
<style>
:root {
    --font-primary: 'Outfit', 'Segoe UI Variable', 'Segoe UI', system-ui, -apple-system, sans-serif;
    --bg-base: hsl(210, 30%, 96%);
    --bg-surface: #ffffff;
    --bg-card-row: hsl(210, 20%, 98%);
    --bg-card-row-hover: hsl(250, 60%, 97%);
    --color-primary: hsl(250, 75%, 55%);
    --color-primary-hover: hsl(250, 80%, 45%);
    --color-primary-soft: rgba(139, 92, 246, 0.10);
    --color-success: hsl(142, 60%, 38%);
    --color-success-soft: rgba(46, 204, 113, 0.13);
    --color-warning: hsl(25, 90%, 45%);
    --color-warning-soft: rgba(249, 115, 22, 0.13);
    --color-danger: hsl(350, 80%, 50%);
    --color-danger-soft: rgba(239, 68, 68, 0.13);
    --color-info: hsl(195, 80%, 40%);
    --text-main: hsl(222, 47%, 11%);
    --text-muted: hsl(215, 20%, 40%);
    --border-color: rgba(15, 23, 42, 0.08);
    --shadow-card: 0 8px 24px -6px rgba(15, 23, 42, 0.08);
}
body.dark,
body.nightMode,
body.night_mode {
    --bg-base: hsl(222, 47%, 9%);
    --bg-surface: hsl(223, 47%, 14%);
    --bg-card-row: hsl(223, 40%, 16%);
    --bg-card-row-hover: hsl(223, 40%, 19%);
    --color-primary: hsl(250, 89%, 65%);
    --color-primary-hover: hsl(250, 95%, 72%);
    --color-primary-soft: rgba(139, 92, 246, 0.16);
    --color-success: hsl(142, 70%, 45%);
    --color-success-soft: rgba(46, 204, 113, 0.15);
    --color-warning: hsl(25, 95%, 53%);
    --color-warning-soft: rgba(249, 115, 22, 0.15);
    --color-danger: hsl(350, 89%, 60%);
    --color-danger-soft: rgba(239, 68, 68, 0.15);
    --color-info: hsl(195, 89%, 55%);
    --text-main: hsl(210, 40%, 98%);
    --text-muted: hsl(215, 25%, 72%);
    --border-color: rgba(255, 255, 255, 0.08);
    --shadow-card: 0 15px 30px -10px rgba(0, 0, 0, 0.45);
}
*, *::before, *::after {
    box-sizing: border-box;
}
html, body {
    margin: 0;
    padding: 0;
    background: var(--bg-base);
    color: var(--text-main);
    font-family: var(--font-primary);
    font-size: 13.5px;
    -webkit-font-smoothing: antialiased;
}
::-webkit-scrollbar {
    width: 7px;
    height: 7px;
}
::-webkit-scrollbar-track {
    background: transparent;
}
::-webkit-scrollbar-thumb {
    background: var(--border-color);
    border-radius: 999px;
}
.page {
    max-width: 1180px;
    margin: 0 auto;
    padding: 18px 22px 32px;
    display: flex;
    flex-direction: column;
    gap: 16px;
}

/* Header & Filters */
.topbar {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    background: var(--bg-surface);
    border: 1px solid var(--border-color);
    border-radius: 16px;
    padding: 12px 16px;
    box-shadow: var(--shadow-card);
}
.title-wrap {
    display: flex;
    align-items: center;
    gap: 10px;
}
.title-icon {
    width: 30px;
    height: 30px;
    border-radius: 9px;
    background: var(--color-primary-soft);
    color: var(--color-primary);
    display: inline-flex;
    align-items: center;
    justify-content: center;
}
.title-main {
    font-size: 16px;
    font-weight: 700;
    letter-spacing: -0.015em;
}
.title-accent {
    color: var(--color-primary);
}
.title-sub {
    font-size: 12px;
    color: var(--text-muted);
}
.controls {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 8px;
}
.seg {
    display: inline-flex;
    background: var(--bg-base);
    border: 1px solid var(--border-color);
    border-radius: 10px;
    padding: 3px;
    gap: 2px;
}
.seg-btn {
    border: none;
    background: transparent;
    color: var(--text-muted);
    font-family: inherit;
    font-size: 12px;
    font-weight: 500;
    padding: 5px 10px;
    border-radius: 7px;
    cursor: pointer;
    transition: all 120ms ease;
}
.seg-btn:hover {
    color: var(--text-main);
}
.seg-btn.active {
    background: var(--color-primary-soft);
    color: var(--color-primary);
    font-weight: 600;
}
.disc-select {
    height: 32px;
    max-width: 240px;
    padding: 0 10px;
    font-family: inherit;
    font-size: 12.5px;
    color: var(--text-main);
    background: var(--bg-base);
    border: 1px solid var(--border-color);
    border-radius: 9px;
    outline: none;
}
.disc-select:focus {
    border-color: var(--color-primary);
}
.btn-refresh {
    height: 32px;
    padding: 0 12px;
    border: 1px solid var(--border-color);
    background: var(--bg-base);
    color: var(--text-main);
    font-family: inherit;
    font-size: 12.5px;
    font-weight: 600;
    border-radius: 9px;
    cursor: pointer;
    display: inline-flex;
    align-items: center;
    gap: 6px;
    transition: all 120ms ease;
}
.btn-refresh:hover {
    border-color: var(--color-primary);
    color: var(--color-primary);
    background: var(--color-primary-soft);
}

/* KPI Grid */
.kpi-grid {
    display: grid;
    grid-template-columns: repeat(5, minmax(0, 1fr));
    gap: 12px;
}
@media (max-width: 900px) {
    .kpi-grid {
        grid-template-columns: repeat(2, minmax(0, 1fr));
    }
}
.kpi-card {
    background: var(--bg-surface);
    border: 1px solid var(--border-color);
    border-radius: 14px;
    padding: 13px 15px;
    box-shadow: var(--shadow-card);
    display: flex;
    flex-direction: column;
    gap: 6px;
}
.kpi-label {
    font-size: 11.5px;
    font-weight: 600;
    color: var(--text-muted);
    text-transform: uppercase;
    letter-spacing: 0.04em;
}
.kpi-val-row {
    display: flex;
    align-items: baseline;
    gap: 8px;
}
.kpi-val {
    font-size: 22px;
    font-weight: 700;
    letter-spacing: -0.02em;
}
.kpi-sub {
    font-size: 11.5px;
    color: var(--text-muted);
}

/* Delta & Status badges */
.badge {
    display: inline-flex;
    align-items: center;
    padding: 2px 7px;
    border-radius: 999px;
    font-size: 11px;
    font-weight: 600;
}
.badge-up {
    background: var(--color-success-soft);
    color: var(--color-success);
}
.badge-down {
    background: var(--color-danger-soft);
    color: var(--color-danger);
}
.badge-flat {
    background: var(--bg-card-row);
    color: var(--text-muted);
}

/* Charts */
.charts-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 14px;
}
@media (max-width: 920px) {
    .charts-grid {
        grid-template-columns: 1fr;
    }
}
.panel {
    background: var(--bg-surface);
    border: 1px solid var(--border-color);
    border-radius: 16px;
    padding: 16px 18px;
    box-shadow: var(--shadow-card);
    display: flex;
    flex-direction: column;
    gap: 12px;
}
.panel-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    flex-wrap: wrap;
}
.panel-title {
    font-size: 14.5px;
    font-weight: 700;
}
.panel-hint {
    font-size: 11.5px;
    color: var(--text-muted);
}
.chart-box {
    position: relative;
    width: 100%;
    min-height: 210px;
}
.chart-box svg {
    width: 100%;
    height: 210px;
    display: block;
    overflow: visible;
}
.chart-empty {
    height: 210px;
    display: flex;
    align-items: center;
    justify-content: center;
    color: var(--text-muted);
    font-size: 12.5px;
    border: 1px dashed var(--border-color);
    border-radius: 10px;
}
.tooltip {
    position: fixed;
    pointer-events: none;
    z-index: 9999;
    background: var(--bg-surface);
    color: var(--text-main);
    border: 1px solid var(--border-color);
    border-radius: 9px;
    padding: 7px 10px;
    font-size: 12px;
    line-height: 1.45;
    box-shadow: var(--shadow-card);
    display: none;
}

/* Tables */
.data-table {
    width: 100%;
    border-collapse: separate;
    border-spacing: 0;
}
.data-table th {
    text-align: left;
    font-size: 11px;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: var(--text-muted);
    padding: 6px 10px 10px;
    border-bottom: 1px solid var(--border-color);
}
.data-table th.num,
.data-table td.num {
    text-align: right;
}
.data-table td {
    padding: 9px 10px;
    font-size: 13px;
    vertical-align: middle;
}
.disc-row {
    cursor: pointer;
    transition: background-color 110ms ease;
}
.disc-row:hover td {
    background: var(--bg-card-row-hover);
}
.disc-row.selected td {
    background: var(--color-primary-soft);
}
.disc-row td:first-child { border-radius: 9px 0 0 9px; }
.disc-row td:last-child { border-radius: 0 9px 9px 0; }
.topic-row:hover td {
    background: var(--bg-card-row-hover);
}
.topic-row td:first-child { border-radius: 9px 0 0 9px; }
.topic-row td:last-child { border-radius: 0 9px 9px 0; }

.acc-cell {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    justify-content: flex-end;
}
.acc-bar-track {
    width: 72px;
    height: 7px;
    border-radius: 999px;
    background: var(--bg-base);
    overflow: hidden;
    border: 1px solid var(--border-color);
}
.acc-bar-fill {
    height: 100%;
    border-radius: 999px;
}
.acc-pct {
    min-width: 44px;
    text-align: right;
    font-weight: 600;
}
.c-good { color: var(--color-success); }
.c-mid { color: var(--color-warning); }
.c-low { color: var(--color-danger); }
.bg-good { background: var(--color-success); }
.bg-mid { background: var(--color-warning); }
.bg-low { background: var(--color-danger); }
.muted { color: var(--text-muted); }

/* Weak chips */
.weak-wrap {
    display: flex;
    flex-wrap: wrap;
    gap: 7px;
}
.weak-chip {
    border: 1px solid rgba(239, 68, 68, 0.28);
    background: var(--color-danger-soft);
    color: var(--text-main);
    font-family: inherit;
    font-size: 12px;
    padding: 5px 10px;
    border-radius: 999px;
    cursor: pointer;
    display: inline-flex;
    align-items: center;
    gap: 6px;
    transition: transform 110ms ease, border-color 110ms ease;
}
.weak-chip:hover {
    transform: translateY(-1px);
    border-color: var(--color-danger);
}
.weak-chip strong {
    color: var(--color-danger);
}

/* Search & Sort */
.topic-controls {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 8px;
}
.search-input {
    height: 32px;
    min-width: 220px;
    padding: 0 11px;
    font-family: inherit;
    font-size: 12.5px;
    color: var(--text-main);
    background: var(--bg-base);
    border: 1px solid var(--border-color);
    border-radius: 9px;
    outline: none;
}
.search-input:focus {
    border-color: var(--color-primary);
}
</style>
"""

    body_html = f"""
<div id="analyticsRoot" class="{dark_class}">
  <div class="page">
    <header class="topbar">
      <div class="title-wrap">
        <span class="title-icon" aria-hidden="true">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><line x1="18" y1="20" x2="18" y2="10"/><line x1="12" y1="20" x2="12" y2="4"/><line x1="6" y1="20" x2="6" y2="14"/></svg>
        </span>
        <div>
          <div class="title-main">Cerebrum<span class="title-accent">.IA</span> · Análise de Desempenho</div>
          <div class="title-sub" id="scopeSubtitle">Visão por disciplina, assunto e evolução temporal</div>
        </div>
      </div>

      <div class="controls">
        <div class="seg" id="periodSeg">
          <button type="button" class="seg-btn" data-period="7">7d</button>
          <button type="button" class="seg-btn active" data-period="30">30d</button>
          <button type="button" class="seg-btn" data-period="90">90d</button>
          <button type="button" class="seg-btn" data-period="all">Tudo</button>
        </div>
        <div class="seg" id="granSeg">
          <button type="button" class="seg-btn active" data-gran="day">Diário</button>
          <button type="button" class="seg-btn" data-gran="week">Semanal</button>
        </div>
        <select id="discFilter" class="disc-select" aria-label="Filtrar por disciplina"></select>
        <button type="button" id="btnRefresh" class="btn-refresh">
          <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 12a9 9 0 1 0 3-6.7L3 8"/><path d="M3 3v5h5"/></svg>
          <span>Atualizar</span>
        </button>
      </div>
    </header>

    <section class="kpi-grid" id="kpiGrid"></section>

    <section class="charts-grid">
      <div class="panel">
        <div class="panel-head">
          <span class="panel-title">Evolução da Taxa de Acerto</span>
          <span class="panel-hint" id="accChartHint"></span>
        </div>
        <div class="chart-box" id="accChartBox"></div>
      </div>

      <div class="panel">
        <div class="panel-head">
          <span class="panel-title">Volume de Revisões (Acertos x Erros)</span>
          <span class="panel-hint" id="volChartHint"></span>
        </div>
        <div class="chart-box" id="volChartBox"></div>
      </div>
    </section>

    <section class="panel">
      <div class="panel-head">
        <div>
          <div class="panel-title">Desempenho por Disciplina</div>
          <div class="panel-hint">Clique em uma disciplina para filtrar gráficos e assuntos</div>
        </div>
        <button type="button" id="btnClearDisc" class="seg-btn" style="display:none;border:1px solid var(--border-color);">Limpar filtro</button>
      </div>
      <div style="overflow-x:auto;">
        <table class="data-table">
          <thead>
            <tr>
              <th>Disciplina</th>
              <th class="num">Revisões</th>
              <th class="num">Acerto</th>
              <th class="num">Variação</th>
              <th class="num">Cobertura</th>
              <th class="num">Tempo médio</th>
            </tr>
          </thead>
          <tbody id="discBody"></tbody>
        </table>
      </div>
    </section>

    <section class="panel">
      <div class="panel-head">
        <div>
          <div class="panel-title">Pontos de Atenção</div>
          <div class="panel-hint">Assuntos com menor taxa de acerto (mín. 3 revisões)</div>
        </div>
      </div>
      <div class="weak-wrap" id="weakWrap"></div>
    </section>

    <section class="panel">
      <div class="panel-head">
        <div>
          <div class="panel-title">Desempenho por Assunto</div>
          <div class="panel-hint" id="topicCountHint"></div>
        </div>
        <div class="topic-controls">
          <input type="text" id="topicSearch" class="search-input" placeholder="Buscar assunto ou disciplina..." />
          <select id="topicSort" class="disc-select" aria-label="Ordenar assuntos">
            <option value="worst">Pior acerto primeiro</option>
            <option value="best">Melhor acerto primeiro</option>
            <option value="reviews">Mais revisados</option>
            <option value="drop">Maior queda</option>
            <option value="coverage">Menor cobertura</option>
          </select>
        </div>
      </div>
      <div style="overflow-x:auto;">
        <table class="data-table">
          <thead>
            <tr>
              <th>Assunto</th>
              <th>Disciplina</th>
              <th class="num">Revisões</th>
              <th class="num">Acerto</th>
              <th class="num">Variação</th>
              <th class="num">Estudados / Total</th>
            </tr>
          </thead>
          <tbody id="topicBody"></tbody>
        </table>
      </div>
    </section>
  </div>
</div>
<div id="chartTooltip" class="tooltip"></div>

<script>
(function() {{
  let DATA = {data_json};
  const state = {{
    dark: {"true" if dark else "false"},
    period: "30",
    gran: "day",
    disc: "ALL",
    topicQuery: "",
    topicSort: "worst",
  }};

  const tooltipEl = document.getElementById("chartTooltip");
  const discSelect = document.getElementById("discFilter");
  const btnClearDisc = document.getElementById("btnClearDisc");

  function esc(str) {{
    return String(str || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }}

  function fmtPct(v) {{
    return (v === null || v === undefined) ? "—" : v.toFixed(1).replace(".", ",") + "%";
  }}

  function fmtDelta(v) {{
    if (v === null || v === undefined) return '<span class="badge badge-flat">—</span>';
    const sign = v > 0 ? "+" : "";
    const cls = v > 0.4 ? "badge-up" : (v < -0.4 ? "badge-down" : "badge-flat");
    return '<span class="badge ' + cls + '">' + sign + v.toFixed(1).replace(".", ",") + ' pp</span>';
  }}

  function accClass(v) {{
    if (v === null || v === undefined) return "muted";
    if (v >= 80) return "c-good";
    if (v >= 60) return "c-mid";
    return "c-low";
  }}

  function accBg(v) {{
    if (v === null || v === undefined) return "var(--text-muted)";
    if (v >= 80) return "bg-good";
    if (v >= 60) return "bg-mid";
    return "bg-low";
  }}

  function populateDiscFilter() {{
    const prev = state.disc;
    let html = '<option value="ALL">Todas as disciplinas</option>';
    for (const d of (DATA.disciplines || [])) {{
      html += '<option value="' + esc(d.key) + '">' + esc(d.label) + '</option>';
    }}
    discSelect.innerHTML = html;
    if ([...discSelect.options].some((o) => o.value === prev)) {{
      discSelect.value = prev;
    }} else {{
      state.disc = "ALL";
      discSelect.value = "ALL";
    }}
  }}

  function renderKPIs() {{
    const s = DATA.summary || {{}};
    let acc = s.accuracy;
    let delta = s.delta_7d;
    let revs = s.total_reviews || 0;
    let studied = s.studied_cards || 0;
    let total = s.total_cards || 0;
    let mature = s.mature_cards || 0;
    let avgT = s.avg_time_sec;
    let scopeTxt = "Toda a coleção · Sequência: " + (s.streak_days || 0) + " dia(s)";

    if (state.disc !== "ALL") {{
      const d = (DATA.disciplines || []).find((x) => x.key === state.disc);
      if (d) {{
        acc = d.accuracy;
        delta = d.delta_recent;
        revs = d.reviews;
        studied = d.studied_cards;
        total = d.total_cards;
        mature = d.mature_cards;
        avgT = d.avg_time_sec;
        scopeTxt = "Filtro ativo: " + d.label;
      }}
    }}
    document.getElementById("scopeSubtitle").textContent = scopeTxt;
    const cov = total ? (100 * studied / total).toFixed(1).replace(".", ",") + "%" : "0%";
    const avgTxt = (avgT !== null && avgT !== undefined) ? avgT.toFixed(1).replace(".", ",") + "s" : "—";

    document.getElementById("kpiGrid").innerHTML =
      '<div class="kpi-card">'
      + '<div class="kpi-label">Taxa de Acerto</div>'
      + '<div class="kpi-val-row"><span class="kpi-val ' + accClass(acc) + '">' + fmtPct(acc) + '</span>' + fmtDelta(delta) + '</div>'
      + '<div class="kpi-sub">Variação recente</div>'
      + '</div>'
      + '<div class="kpi-card">'
      + '<div class="kpi-label">Revisões</div>'
      + '<div class="kpi-val-row"><span class="kpi-val">' + revs.toLocaleString("pt-BR") + '</span></div>'
      + '<div class="kpi-sub">Total registrado no histórico</div>'
      + '</div>'
      + '<div class="kpi-card">'
      + '<div class="kpi-label">Cobertura</div>'
      + '<div class="kpi-val-row"><span class="kpi-val">' + cov + '</span></div>'
      + '<div class="kpi-sub">' + studied.toLocaleString("pt-BR") + ' de ' + total.toLocaleString("pt-BR") + ' cards vistos</div>'
      + '</div>'
      + '<div class="kpi-card">'
      + '<div class="kpi-label">Cards Maduros</div>'
      + '<div class="kpi-val-row"><span class="kpi-val">' + mature.toLocaleString("pt-BR") + '</span></div>'
      + '<div class="kpi-sub">Intervalo igual ou maior que 21d</div>'
      + '</div>'
      + '<div class="kpi-card">'
      + '<div class="kpi-label">Tempo Médio</div>'
      + '<div class="kpi-val-row"><span class="kpi-val">' + avgTxt + '</span></div>'
      + '<div class="kpi-sub">Por revisão respondida</div>'
      + '</div>';
  }}

  function isoWeekKey(dateStr) {{
    const p = dateStr.split("-").map(Number);
    const dt = new Date(Date.UTC(p[0], p[1] - 1, p[2]));
    const day = dt.getUTCDay() || 7;
    dt.setUTCDate(dt.getUTCDate() + 4 - day);
    const yearStart = new Date(Date.UTC(dt.getUTCFullYear(), 0, 1));
    const weekNo = Math.ceil((((dt - yearStart) / 86400000) + 1) / 7);
    return dt.getUTCFullYear() + "-S" + String(weekNo).padStart(2, "0");
  }}

  function fmtShortDate(label) {{
    if (label.indexOf("-S") >= 0) return label.slice(5);
    const p = label.split("-");
    return p[2] + "/" + p[1];
  }}

  function buildSeries() {{
    const daily = DATA.daily || [];
    if (!daily.length) return [];

    let cutoffStr = null;
    if (state.period !== "all") {{
      const days = Number(state.period);
      const refStr = (DATA.summary && DATA.summary.today) || daily[daily.length - 1].date;
      const refParts = refStr.split("-").map(Number);
      const refDt = new Date(Date.UTC(refParts[0], refParts[1] - 1, refParts[2]));
      refDt.setUTCDate(refDt.getUTCDate() - (days - 1));
      cutoffStr = refDt.toISOString().slice(0, 10);
    }}

    const buckets = new Map();
    for (const row of daily) {{
      if (cutoffStr && row.date < cutoffStr) continue;
      let tot = row.total;
      let cor = row.correct;
      if (state.disc !== "ALL") {{
        const arr = (row.by_disc && row.by_disc[state.disc]) || [0, 0];
        tot = arr[0];
        cor = arr[1];
      }}
      if (!tot) continue;
      const key = state.gran === "week" ? isoWeekKey(row.date) : row.date;
      let b = buckets.get(key);
      if (!b) {{
        b = {{ key: key, total: 0, correct: 0 }};
        buckets.set(key, b);
      }}
      b.total += tot;
      b.correct += cor;
    }}

    const out = [];
    for (const b of buckets.values()) {{
      out.push({{
        label: b.key,
        shortLabel: fmtShortDate(b.key),
        total: b.total,
        correct: b.correct,
        wrong: b.total - b.correct,
        acc: +(100 * b.correct / b.total).toFixed(1),
      }});
    }}
    return out;
  }}

  function showTip(evt, htmlTxt) {{
    tooltipEl.innerHTML = htmlTxt;
    tooltipEl.style.display = "block";
    const x = Math.min(window.innerWidth - 190, evt.clientX + 12);
    const y = Math.max(8, evt.clientY - 48);
    tooltipEl.style.left = x + "px";
    tooltipEl.style.top = y + "px";
  }}
  function hideTip() {{
    tooltipEl.style.display = "none";
  }}

  function renderCharts() {{
    const series = buildSeries();
    const accBox = document.getElementById("accChartBox");
    const volBox = document.getElementById("volChartBox");
    const periodLabel = state.period === "all" ? "Todo período" : "Últimos " + state.period + " dias";
    document.getElementById("accChartHint").textContent = periodLabel;
    document.getElementById("volChartHint").textContent = series.length + " ponto(s)";

    if (!series.length) {{
      accBox.innerHTML = '<div class="chart-empty">Sem revisões registradas neste filtro.</div>';
      volBox.innerHTML = '<div class="chart-empty">Sem revisões registradas neste filtro.</div>';
      return;
    }}

    const W = 520, H = 210, PL = 38, PR = 14, PT = 14, PB = 28;
    const CW = W - PL - PR, CH = H - PT - PB;

    // 1. Accuracy Line Chart
    let grid = "";
    for (const pct of [0, 25, 50, 75, 100]) {{
      const y = PT + CH - (pct / 100) * CH;
      grid += '<line x1="' + PL + '" y1="' + y + '" x2="' + (W - PR) + '" y2="' + y + '" stroke="var(--border-color)" stroke-width="1"/>';
      grid += '<text x="' + (PL - 6) + '" y="' + (y + 4) + '" text-anchor="end" font-size="10.5" fill="var(--text-muted)">' + pct + '%</text>';
    }}

    const totalRevs = series.reduce((a, b) => a + b.total, 0);
    const totalOk = series.reduce((a, b) => a + b.correct, 0);
    const meanAcc = totalRevs ? (100 * totalOk / totalRevs) : 0;
    const meanY = PT + CH - (meanAcc / 100) * CH;
    const meanLine = '<line x1="' + PL + '" y1="' + meanY + '" x2="' + (W - PR) + '" y2="' + meanY + '" stroke="var(--color-primary)" stroke-opacity="0.4" stroke-dasharray="4 4" stroke-width="1.2"/>';

    const pts = series.map((pt, idx) => {{
      const x = series.length === 1 ? (PL + CW / 2) : PL + (idx / (series.length - 1)) * CW;
      const y = PT + CH - (pt.acc / 100) * CH;
      return {{ x, y, pt }};
    }});

    const polyPoints = pts.map((p) => p.x.toFixed(1) + "," + p.y.toFixed(1)).join(" ");
    const areaPath = pts.length > 1
      ? 'M ' + pts[0].x.toFixed(1) + ' ' + (PT + CH) + ' ' + pts.map((p) => 'L ' + p.x.toFixed(1) + ' ' + p.y.toFixed(1)).join(' ') + ' L ' + pts[pts.length - 1].x.toFixed(1) + ' ' + (PT + CH) + ' Z'
      : '';

    let xLabels = "";
    const step = Math.max(1, Math.ceil(pts.length / 6));
    pts.forEach((p, i) => {{
      if (i % step === 0 || i === pts.length - 1) {{
        xLabels += '<text x="' + p.x.toFixed(1) + '" y="' + (H - 6) + '" text-anchor="middle" font-size="10.5" fill="var(--text-muted)">' + esc(p.pt.shortLabel) + '</text>';
      }}
    }});

    const dots = pts.map((p, idx) =>
      '<circle cx="' + p.x.toFixed(1) + '" cy="' + p.y.toFixed(1) + '" r="4" fill="var(--bg-surface)" stroke="var(--color-primary)" stroke-width="2.2" class="acc-dot" data-idx="' + idx + '" style="cursor:pointer;"/>'
    ).join("");

    accBox.innerHTML =
      '<svg viewBox="0 0 ' + W + ' ' + H + '">'
      + '<defs><linearGradient id="cbAreaGrad" x1="0" y1="0" x2="0" y2="1">'
      + '<stop offset="0%" stop-color="var(--color-primary)" stop-opacity="0.28"/>'
      + '<stop offset="100%" stop-color="var(--color-primary)" stop-opacity="0.0"/>'
      + '</linearGradient></defs>'
      + grid + meanLine
      + (areaPath ? '<path d="' + areaPath + '" fill="url(#cbAreaGrad)"/>' : '')
      + (pts.length > 1 ? '<polyline fill="none" stroke="var(--color-primary)" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" points="' + polyPoints + '"/>' : '')
      + xLabels + dots
      + '</svg>';

    accBox.querySelectorAll(".acc-dot").forEach((el) => {{
      el.addEventListener("mousemove", (evt) => {{
        const pt = series[Number(el.getAttribute("data-idx"))];
        showTip(evt, "<b>" + esc(pt.label) + "</b><br>Acerto: <b>" + fmtPct(pt.acc) + "</b> (" + pt.correct + "/" + pt.total + ")");
      }});
      el.addEventListener("mouseleave", hideTip);
    }});

    // 2. Stacked Volume Bar Chart
    const maxVol = Math.max(1, ...series.map((s) => s.total));
    let vGrid = "";
    for (const frac of [0, 0.5, 1]) {{
      const y = PT + CH - frac * CH;
      const lbl = Math.round(maxVol * frac);
      vGrid += '<line x1="' + PL + '" y1="' + y + '" x2="' + (W - PR) + '" y2="' + y + '" stroke="var(--border-color)" stroke-width="1"/>';
      vGrid += '<text x="' + (PL - 6) + '" y="' + (y + 4) + '" text-anchor="end" font-size="10.5" fill="var(--text-muted)">' + lbl + '</text>';
    }}

    const slotW = CW / series.length;
    const barW = Math.max(4, Math.min(28, slotW * 0.66));
    let bars = "";
    let vxLabels = "";
    series.forEach((pt, idx) => {{
      const cx = PL + idx * slotW + slotW / 2;
      const x = cx - barW / 2;
      const totH = (pt.total / maxVol) * CH;
      const okH = (pt.correct / maxVol) * CH;
      const errH = totH - okH;
      const yOk = PT + CH - okH;
      const yErr = yOk - errH;

      if (okH > 0) {{
        bars += '<rect x="' + x.toFixed(1) + '" y="' + yOk.toFixed(1) + '" width="' + barW.toFixed(1) + '" height="' + okH.toFixed(1) + '" rx="3" fill="var(--color-success)" fill-opacity="0.88" class="vol-bar" data-idx="' + idx + '" style="cursor:pointer;"/>';
      }}
      if (errH > 0) {{
        bars += '<rect x="' + x.toFixed(1) + '" y="' + yErr.toFixed(1) + '" width="' + barW.toFixed(1) + '" height="' + errH.toFixed(1) + '" rx="3" fill="var(--color-danger)" fill-opacity="0.82" class="vol-bar" data-idx="' + idx + '" style="cursor:pointer;"/>';
      }}
      if (idx % step === 0 || idx === series.length - 1) {{
        vxLabels += '<text x="' + cx.toFixed(1) + '" y="' + (H - 6) + '" text-anchor="middle" font-size="10.5" fill="var(--text-muted)">' + esc(pt.shortLabel) + '</text>';
      }}
    }});

    volBox.innerHTML = '<svg viewBox="0 0 ' + W + ' ' + H + '">' + vGrid + bars + vxLabels + '</svg>';
    volBox.querySelectorAll(".vol-bar").forEach((el) => {{
      el.addEventListener("mousemove", (evt) => {{
        const pt = series[Number(el.getAttribute("data-idx"))];
        showTip(evt, "<b>" + esc(pt.label) + "</b><br>Total: <b>" + pt.total + "</b> (" + pt.correct + " acertos · " + pt.wrong + " erros)");
      }});
      el.addEventListener("mouseleave", hideTip);
    }});
  }}

  function renderDisciplines() {{
    const body = document.getElementById("discBody");
    btnClearDisc.style.display = state.disc !== "ALL" ? "inline-block" : "none";
    const rows = (DATA.disciplines || []).map((d) => {{
      const selCls = state.disc === d.key ? " selected" : "";
      const acc = d.accuracy;
      const pctW = acc === null ? 0 : Math.max(0, Math.min(100, acc));
      const tTxt = (d.avg_time_sec !== null && d.avg_time_sec !== undefined) ? d.avg_time_sec.toFixed(1).replace(".", ",") + "s" : "—";
      const covPct = d.total_cards ? Math.round(100 * d.studied_cards / d.total_cards) : 0;
      return '<tr class="disc-row' + selCls + '" data-disc="' + esc(d.key) + '">'
        + '<td><b>' + esc(d.label) + '</b></td>'
        + '<td class="num">' + d.reviews.toLocaleString("pt-BR") + '</td>'
        + '<td class="num"><div class="acc-cell"><div class="acc-bar-track"><div class="acc-bar-fill ' + accBg(acc) + '" style="width:' + pctW + '%"></div></div><span class="acc-pct ' + accClass(acc) + '">' + fmtPct(acc) + '</span></div></td>'
        + '<td class="num">' + fmtDelta(d.delta_recent) + '</td>'
        + '<td class="num muted">' + d.studied_cards + ' / ' + d.total_cards + ' (' + covPct + '%)</td>'
        + '<td class="num muted">' + tTxt + '</td>'
        + '</tr>';
    }});
    body.innerHTML = rows.join("") || '<tr><td colspan="6" class="muted">Nenhuma disciplina encontrada.</td></tr>';
  }}

  function renderWeakTopics() {{
    const wrap = document.getElementById("weakWrap");
    let list = (DATA.topics || []).filter((t) => t.reviews >= 3 && t.accuracy !== null);
    if (state.disc !== "ALL") {{
      list = list.filter((t) => t.discipline_key === state.disc);
    }}
    list = list.slice().sort((a, b) => (a.accuracy - b.accuracy) || (b.reviews - a.reviews)).slice(0, 8);
    if (!list.length) {{
      wrap.innerHTML = '<span class="muted" style="font-size:12.5px;">Nenhum assunto com 3+ revisões neste filtro ainda.</span>';
      return;
    }}
    wrap.innerHTML = list.map((t) =>
      '<button type="button" class="weak-chip" data-topic-filter="' + esc(t.label) + '">'
      + '<span>' + esc(t.label) + '</span>'
      + '<strong>' + fmtPct(t.accuracy) + '</strong>'
      + '<span class="muted">(' + t.reviews + ' rev)</span>'
      + '</button>'
    ).join("");
  }}

  function renderTopics() {{
    const body = document.getElementById("topicBody");
    const q = state.topicQuery.trim().toLowerCase();
    let list = (DATA.topics || []).slice();
    if (state.disc !== "ALL") {{
      list = list.filter((t) => t.discipline_key === state.disc);
    }}
    if (q) {{
      list = list.filter((t) => t.label.toLowerCase().includes(q) || t.discipline.toLowerCase().includes(q));
    }}

    list.sort((a, b) => {{
      if (state.topicSort === "worst") {{
        if (a.accuracy === null && b.accuracy === null) return b.total_cards - a.total_cards;
        if (a.accuracy === null) return 1;
        if (b.accuracy === null) return -1;
        return (a.accuracy - b.accuracy) || (b.reviews - a.reviews);
      }}
      if (state.topicSort === "best") {{
        if (a.accuracy === null && b.accuracy === null) return b.total_cards - a.total_cards;
        if (a.accuracy === null) return 1;
        if (b.accuracy === null) return -1;
        return (b.accuracy - a.accuracy) || (b.reviews - a.reviews);
      }}
      if (state.topicSort === "reviews") {{
        return (b.reviews - a.reviews) || a.label.localeCompare(b.label);
      }}
      if (state.topicSort === "drop") {{
        const da = a.delta_recent === null ? 999 : a.delta_recent;
        const db = b.delta_recent === null ? 999 : b.delta_recent;
        return (da - db) || (b.reviews - a.reviews);
      }}
      if (state.topicSort === "coverage") {{
        const ca = a.total_cards ? a.studied_cards / a.total_cards : 0;
        const cb = b.total_cards ? b.studied_cards / b.total_cards : 0;
        return (ca - cb) || (b.total_cards - a.total_cards);
      }}
      return 0;
    }});

    document.getElementById("topicCountHint").textContent = list.length + " assunto(s)";
    body.innerHTML = list.map((t) => {{
      const acc = t.accuracy;
      const pctW = acc === null ? 0 : Math.max(0, Math.min(100, acc));
      return '<tr class="topic-row">'
        + '<td><b>' + esc(t.label) + '</b></td>'
        + '<td class="muted">' + esc(t.discipline) + '</td>'
        + '<td class="num">' + t.reviews.toLocaleString("pt-BR") + '</td>'
        + '<td class="num"><div class="acc-cell"><div class="acc-bar-track"><div class="acc-bar-fill ' + accBg(acc) + '" style="width:' + pctW + '%"></div></div><span class="acc-pct ' + accClass(acc) + '">' + fmtPct(acc) + '</span></div></td>'
        + '<td class="num">' + fmtDelta(t.delta_recent) + '</td>'
        + '<td class="num muted">' + t.studied_cards + ' / ' + t.total_cards + '</td>'
        + '</tr>';
    }}).join("") || '<tr><td colspan="6" class="muted">Nenhum assunto encontrado para essa busca.</td></tr>';
  }}

  function renderAll() {{
    populateDiscFilter();
    renderKPIs();
    renderCharts();
    renderDisciplines();
    renderWeakTopics();
    renderTopics();
  }}

  function applyTheme(dark) {{
    state.dark = !!dark;
    document.body.classList.toggle("dark", state.dark);
    document.getElementById("analyticsRoot").classList.toggle("dark", state.dark);
  }}

  window.CerebrumAnalytics = {{
    setData: function(newData) {{
      DATA = newData || DATA;
      renderAll();
    }},
    setTheme: function(dark) {{
      applyTheme(dark);
    }},
  }};

  document.getElementById("periodSeg").addEventListener("click", (e) => {{
    const btn = e.target.closest("[data-period]");
    if (!btn) return;
    state.period = btn.getAttribute("data-period");
    document.querySelectorAll("#periodSeg .seg-btn").forEach((b) => b.classList.toggle("active", b === btn));
    renderCharts();
  }});

  document.getElementById("granSeg").addEventListener("click", (e) => {{
    const btn = e.target.closest("[data-gran]");
    if (!btn) return;
    state.gran = btn.getAttribute("data-gran");
    document.querySelectorAll("#granSeg .seg-btn").forEach((b) => b.classList.toggle("active", b === btn));
    renderCharts();
  }});

  discSelect.addEventListener("change", () => {{
    state.disc = discSelect.value || "ALL";
    renderAll();
  }});

  btnClearDisc.addEventListener("click", () => {{
    state.disc = "ALL";
    renderAll();
  }});

  document.getElementById("discBody").addEventListener("click", (e) => {{
    const row = e.target.closest(".disc-row");
    if (!row) return;
    const key = row.getAttribute("data-disc");
    state.disc = (state.disc === key) ? "ALL" : key;
    renderAll();
  }});

  document.getElementById("weakWrap").addEventListener("click", (e) => {{
    const chip = e.target.closest("[data-topic-filter]");
    if (!chip) return;
    const val = chip.getAttribute("data-topic-filter") || "";
    const inp = document.getElementById("topicSearch");
    inp.value = val;
    state.topicQuery = val;
    renderTopics();
  }});

  document.getElementById("topicSearch").addEventListener("input", (e) => {{
    state.topicQuery = e.target.value || "";
    renderTopics();
  }});

  document.getElementById("topicSort").addEventListener("change", (e) => {{
    state.topicSort = e.target.value || "worst";
    renderTopics();
  }});

  document.getElementById("btnRefresh").addEventListener("click", () => {{
    if (typeof pycmd === "function") {{
      pycmd("analytics|refresh");
    }}
  }});

  applyTheme(state.dark);
  renderAll();
}})();
</script>
"""
    return head_html, body_html
