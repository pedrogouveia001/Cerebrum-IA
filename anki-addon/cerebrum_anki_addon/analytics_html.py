"""Template HTML/CSS/JS do dashboard Analise por Disciplina e Assunto (Cerebrum.IA).

Visual alinhado ao Design System do Cerebrum.IA (tokens de tema escuro/claro,
tipografia limpa, graficos SVG inline sem dependencias externas e sem emojis).
"""

from __future__ import annotations

import json
from typing import Any


def _safe_json_for_script(obj: Any) -> str:
    raw = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    return raw.replace("</", "<\\/")


_CSS = r"""
:root {
  --bg-base: #f5f5f7;
  --bg-surface: #ffffff;
  --bg-surface-alt: #f0f1f6;
  --bg-elevated: #eceef5;
  --text-primary: #1a1d24;
  --text-secondary: #5a6070;
  --text-tertiary: #848b9c;
  --border-subtle: rgba(15, 23, 42, 0.08);
  --border-medium: rgba(15, 23, 42, 0.14);
  --color-primary: hsl(250, 75%, 56%);
  --color-primary-soft: hsla(250, 75%, 56%, 0.12);
  --color-primary-border: hsla(250, 75%, 56%, 0.34);
  --color-green: #16a34a;
  --color-green-soft: rgba(22, 163, 74, 0.12);
  --color-amber: #d97706;
  --color-amber-soft: rgba(217, 119, 6, 0.14);
  --color-red: #dc2626;
  --color-red-soft: rgba(220, 38, 38, 0.12);
  --shadow-card: 0 2px 10px rgba(15, 23, 42, 0.04);
  --radius-card: 16px;
  --radius-pill: 10px;
}

body.dark,
body.nightMode,
body.night_mode {
  --bg-base: #0b101b;
  --bg-surface: #111726;
  --bg-surface-alt: #161f33;
  --bg-elevated: #1c263d;
  --text-primary: #eef2ff;
  --text-secondary: #9aa5be;
  --text-tertiary: #68738d;
  --border-subtle: rgba(255, 255, 255, 0.07);
  --border-medium: rgba(255, 255, 255, 0.14);
  --color-primary: hsl(250, 82%, 67%);
  --color-primary-soft: hsla(250, 82%, 67%, 0.15);
  --color-primary-border: hsla(250, 82%, 67%, 0.42);
  --color-green: #22c55e;
  --color-green-soft: rgba(34, 197, 94, 0.14);
  --color-amber: #f59e0b;
  --color-amber-soft: rgba(245, 158, 11, 0.15);
  --color-red: #f43f5e;
  --color-red-soft: rgba(244, 63, 94, 0.15);
  --shadow-card: 0 4px 18px rgba(0, 0, 0, 0.35);
}

* {
  box-sizing: border-box;
  margin: 0;
  padding: 0;
}

html, body {
  width: 100%;
  min-height: 100%;
  background: var(--bg-base);
  color: var(--text-primary);
  font-family: 'Outfit', 'Segoe UI', system-ui, -apple-system, sans-serif;
  font-size: 13px;
  line-height: 1.45;
  -webkit-font-smoothing: antialiased;
}

::-webkit-scrollbar { width: 8px; height: 8px; }
::-webkit-scrollbar-track { background: transparent; }
::-webkit-scrollbar-thumb {
  background: var(--border-medium);
  border-radius: 999px;
}

.cb-shell {
  max-width: 1360px;
  margin: 0 auto;
  padding: 18px 20px 28px;
  display: flex;
  flex-direction: column;
  gap: 14px;
}

/* Header */
.cb-header {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 14px 18px;
  background: var(--bg-surface);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-card);
  box-shadow: var(--shadow-card);
}

.cb-brand {
  display: flex;
  align-items: center;
  gap: 11px;
}

.cb-brand-mark {
  width: 34px;
  height: 34px;
  border-radius: 10px;
  background: var(--color-primary-soft);
  border: 1px solid var(--color-primary-border);
  color: var(--color-primary);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.cb-title {
  font-size: 16px;
  font-weight: 700;
  letter-spacing: -0.02em;
  color: var(--text-primary);
}

.cb-title span {
  color: var(--color-primary);
}

.cb-subtitle {
  font-size: 11.5px;
  color: var(--text-secondary);
  margin-top: 1px;
}

.cb-controls {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
}

.seg {
  display: inline-flex;
  align-items: center;
  padding: 3px;
  border-radius: var(--radius-pill);
  background: var(--bg-surface-alt);
  border: 1px solid var(--border-subtle);
  gap: 2px;
}

.seg-btn {
  appearance: none;
  border: none;
  background: transparent;
  color: var(--text-secondary);
  font-family: inherit;
  font-size: 12px;
  font-weight: 500;
  padding: 5px 10px;
  border-radius: 7px;
  cursor: pointer;
  transition: background 140ms ease, color 140ms ease;
}

.seg-btn:hover {
  color: var(--text-primary);
}

.seg-btn.active {
  background: var(--color-primary-soft);
  color: var(--color-primary);
  font-weight: 600;
}

.cb-select {
  appearance: auto;
  background: var(--bg-surface-alt);
  color: var(--text-primary);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-pill);
  padding: 6px 10px;
  font-family: inherit;
  font-size: 12px;
  font-weight: 500;
  min-width: 170px;
  max-width: 245px;
  cursor: pointer;
  outline: none;
}

.cb-select:focus {
  border-color: var(--color-primary-border);
}

.cb-btn {
  appearance: none;
  display: inline-flex;
  align-items: center;
  gap: 6px;
  background: var(--bg-surface-alt);
  color: var(--text-primary);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-pill);
  padding: 6px 12px;
  font-family: inherit;
  font-size: 12px;
  font-weight: 600;
  cursor: pointer;
  transition: border-color 140ms ease, background 140ms ease;
}

.cb-btn:hover {
  border-color: var(--color-primary-border);
  background: var(--color-primary-soft);
}

.icon-btn {
  appearance: none;
  width: 28px;
  height: 28px;
  border-radius: 8px;
  border: 1px solid var(--border-subtle);
  background: var(--bg-surface-alt);
  color: var(--text-primary);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  transition: border-color 140ms ease, background 140ms ease;
}

.icon-btn:hover:not(:disabled) {
  border-color: var(--color-primary-border);
  background: var(--color-primary-soft);
}

.icon-btn:disabled {
  opacity: 0.35;
  cursor: default;
}

/* KPI Grid */
.kpi-grid {
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: 12px;
}

@media (max-width: 1020px) {
  .kpi-grid { grid-template-columns: repeat(3, minmax(0, 1fr)); }
}
@media (max-width: 640px) {
  .kpi-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}

.kpi-card {
  background: var(--bg-surface);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-card);
  padding: 14px 16px;
  box-shadow: var(--shadow-card);
  display: flex;
  flex-direction: column;
  gap: 5px;
}

.kpi-label {
  font-size: 11px;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: var(--text-secondary);
}

.kpi-value-row {
  display: flex;
  align-items: baseline;
  gap: 8px;
  flex-wrap: wrap;
}

.kpi-value {
  font-size: 24px;
  font-weight: 700;
  letter-spacing: -0.02em;
  color: var(--text-primary);
}

.kpi-sub {
  font-size: 11.5px;
  color: var(--text-tertiary);
}

/* Badges / Deltas */
.badge {
  display: inline-flex;
  align-items: center;
  padding: 2px 7px;
  border-radius: 999px;
  font-size: 11px;
  font-weight: 600;
  letter-spacing: -0.01em;
}

.badge-up { background: var(--color-green-soft); color: var(--color-green); }
.badge-down { background: var(--color-red-soft); color: var(--color-red); }
.badge-flat { background: var(--bg-surface-alt); color: var(--text-secondary); }
.badge-warn { background: var(--color-amber-soft); color: var(--color-amber); }

.acc-high { color: var(--color-green); }
.acc-mid { color: var(--color-amber); }
.acc-low { color: var(--color-red); }

/* Charts grid */
.charts-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
}

@media (max-width: 960px) {
  .charts-grid { grid-template-columns: 1fr; }
}

.card {
  background: var(--bg-surface);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-card);
  padding: 16px 18px;
  box-shadow: var(--shadow-card);
  display: flex;
  flex-direction: column;
  gap: 12px;
  transition: border-color 180ms ease;
}

.card-flash {
  border-color: var(--color-primary-border);
}

.card-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  flex-wrap: wrap;
}

.card-title {
  font-size: 14px;
  font-weight: 650;
  color: var(--text-primary);
}

.card-hint {
  font-size: 11.5px;
  color: var(--text-tertiary);
}

.chart-box {
  position: relative;
  width: 100%;
  min-height: 210px;
}

.chart-svg {
  width: 100%;
  height: 210px;
  display: block;
  overflow: visible;
}

.chart-svg-sm {
  width: 100%;
  height: 165px;
  display: block;
  overflow: visible;
}

.chart-empty {
  height: 170px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--text-tertiary);
  font-size: 12.5px;
  border: 1px dashed var(--border-subtle);
  border-radius: 12px;
}

.chart-tooltip {
  position: fixed;
  pointer-events: none;
  z-index: 9999;
  padding: 7px 10px;
  border-radius: 9px;
  background: var(--bg-elevated);
  border: 1px solid var(--border-medium);
  color: var(--text-primary);
  font-size: 11.5px;
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.35);
  white-space: nowrap;
  opacity: 0;
  transition: opacity 100ms ease;
}

/* Daily X-Ray Panel */
.xray-controls {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
}

.xray-select {
  min-width: 195px;
}

.xray-kpis {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 10px;
}

@media (max-width: 820px) {
  .xray-kpis { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}

.mini-kpi {
  background: var(--bg-surface-alt);
  border: 1px solid var(--border-subtle);
  border-radius: 12px;
  padding: 10px 12px;
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.mini-kpi-label {
  font-size: 10.5px;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  color: var(--text-tertiary);
}

.mini-kpi-val {
  font-size: 18px;
  font-weight: 700;
  color: var(--text-primary);
}

.mini-kpi-sub {
  font-size: 11px;
  color: var(--text-secondary);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.xray-split {
  display: grid;
  grid-template-columns: 1fr 1.25fr;
  gap: 12px;
}

@media (max-width: 960px) {
  .xray-split { grid-template-columns: 1fr; }
}

.xray-subcard {
  background: var(--bg-surface-alt);
  border: 1px solid var(--border-subtle);
  border-radius: 12px;
  padding: 12px 14px;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.xray-subcard-title {
  font-size: 12.5px;
  font-weight: 650;
  color: var(--text-primary);
}

/* Tables */
.table-wrap {
  width: 100%;
  overflow-x: auto;
  max-height: 410px;
  overflow-y: auto;
}

.table-wrap-sm {
  max-height: 250px;
}

table.cb-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 12.5px;
}

.cb-table th {
  text-align: left;
  font-size: 11px;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  color: var(--text-tertiary);
  padding: 8px 10px;
  border-bottom: 1px solid var(--border-subtle);
  position: sticky;
  top: 0;
  background: var(--bg-surface);
  z-index: 2;
  white-space: nowrap;
}

.xray-subcard .cb-table th {
  background: var(--bg-surface-alt);
}

.cb-table th.num,
.cb-table td.num {
  text-align: right;
  font-variant-numeric: tabular-nums;
}

.cb-table td {
  padding: 8px 10px;
  border-bottom: 1px solid var(--border-subtle);
  color: var(--text-primary);
  vertical-align: middle;
}

.cb-table tbody tr {
  transition: background 120ms ease;
}

.cb-table tbody tr.clickable {
  cursor: pointer;
}

.cb-table tbody tr:hover {
  background: var(--bg-surface-alt);
}

.xray-subcard .cb-table tbody tr:hover {
  background: var(--bg-elevated);
}

.cb-table tbody tr.row-selected {
  background: var(--color-primary-soft);
}

.disc-name {
  font-weight: 600;
  color: var(--text-primary);
}

.disc-sub {
  font-size: 11px;
  color: var(--text-tertiary);
  margin-top: 1px;
}

.bar-track {
  width: 96px;
  height: 6px;
  border-radius: 999px;
  background: var(--bg-elevated);
  overflow: hidden;
  display: inline-block;
  vertical-align: middle;
}

.bar-fill {
  height: 100%;
  border-radius: 999px;
}

/* Bottom split: weak topics + all topics */
.bottom-grid {
  display: grid;
  grid-template-columns: 360px 1fr;
  gap: 12px;
}

@media (max-width: 1060px) {
  .bottom-grid { grid-template-columns: 1fr; }
}

.weak-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.weak-item {
  padding: 10px 12px;
  border-radius: 12px;
  background: var(--bg-surface-alt);
  border: 1px solid var(--border-subtle);
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  cursor: pointer;
  transition: border-color 140ms ease;
}

.weak-item:hover {
  border-color: var(--color-primary-border);
}

.weak-meta {
  min-width: 0;
}

.weak-title {
  font-size: 12.5px;
  font-weight: 600;
  color: var(--text-primary);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.weak-sub {
  font-size: 11px;
  color: var(--text-secondary);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.weak-score {
  text-align: right;
  flex-shrink: 0;
}

.search-input {
  background: var(--bg-surface-alt);
  color: var(--text-primary);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-pill);
  padding: 5px 11px;
  font-family: inherit;
  font-size: 12px;
  width: 210px;
  outline: none;
}

.search-input:focus {
  border-color: var(--color-primary-border);
}

.topic-tag {
  display: inline-block;
  padding: 1px 7px;
  border-radius: 999px;
  background: var(--bg-surface-alt);
  border: 1px solid var(--border-subtle);
  color: var(--text-secondary);
  font-size: 11px;
  margin-left: 6px;
}

.clickable-chart {
  cursor: pointer;
}
"""


_JS = r"""
(function() {
  let DATA = window.__CEREBRUM_INIT_DATA__ || {
    summary: {},
    decks: [],
    disciplines: [],
    topics: [],
    weak_topics: [],
    daily: [],
    daily_details: {}
  };

  const state = {
    period: "30",   // "1" | "7" | "30" | "90" | "all"
    gran: "day",    // "day" | "week"
    deck: "ALL",
    disc: "ALL",
    search: "",
    selectedDay: null
  };

  const deckSel = document.getElementById("deckFilter");
  const discSel = document.getElementById("discFilter");
  const periodSeg = document.getElementById("periodSeg");
  const granSeg = document.getElementById("granSeg");
  const topicSearch = document.getElementById("topicSearch");
  const btnRefresh = document.getElementById("btnRefresh");
  const tooltip = document.getElementById("chartTooltip");
  const daySelect = document.getElementById("daySelect");
  const dayPrevBtn = document.getElementById("dayPrevBtn");
  const dayNextBtn = document.getElementById("dayNextBtn");
  const dayTodayBtn = document.getElementById("dayTodayBtn");
  const xrayCard = document.getElementById("dailyXrayCard");

  function escHtml(s) {
    return String(s == null ? "" : s)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function fmtNum(n) {
    if (n == null || isNaN(n)) return "\u2014";
    return Number(n).toLocaleString("pt-BR");
  }

  function fmtPct(v) {
    if (v == null || isNaN(v)) return "\u2014";
    return Number(v).toFixed(1).replace(".", ",") + "%";
  }

  function fmtSec(v) {
    if (v == null || isNaN(v)) return "\u2014";
    return Number(v).toFixed(1).replace(".", ",") + "s";
  }

  function fmtDuration(sec) {
    if (sec == null || isNaN(sec) || sec <= 0) return "0s";
    const s = Math.round(Number(sec));
    const h = Math.floor(s / 3600);
    const m = Math.floor((s % 3600) / 60);
    const remS = s % 60;
    if (h > 0) return h + "h " + (m < 10 ? "0" : "") + m + "m";
    if (m > 0) return m + "m " + (remS < 10 ? "0" : "") + remS + "s";
    return remS + "s";
  }

  function accClass(v) {
    if (v == null) return "";
    if (v >= 80) return "acc-high";
    if (v >= 65) return "acc-mid";
    return "acc-low";
  }

  function barColor(v) {
    if (v == null) return "var(--text-tertiary)";
    if (v >= 80) return "var(--color-green)";
    if (v >= 65) return "var(--color-amber)";
    return "var(--color-red)";
  }

  function deltaBadge(d, titleText) {
    if (d == null) {
      return '<span class="badge badge-flat" title="' + escHtml(titleText || "Sem base comparativa suficiente") + '">\u2014</span>';
    }
    const sign = d > 0 ? "+" : "";
    const txt = sign + Number(d).toFixed(1).replace(".", ",") + " pp";
    const tAttr = titleText ? ' title="' + escHtml(titleText) + '"' : "";
    if (d >= 1) return '<span class="badge badge-up"' + tAttr + '>' + txt + '</span>';
    if (d <= -1) return '<span class="badge badge-down"' + tAttr + '>' + txt + '</span>';
    return '<span class="badge badge-flat"' + tAttr + '>' + txt + '</span>';
  }

  function parseIsoUtc(iso) {
    if (!iso) return new Date();
    const parts = String(iso).split("-");
    if (parts.length !== 3) return new Date();
    return new Date(Date.UTC(Number(parts[0]), Number(parts[1]) - 1, Number(parts[2])));
  }

  function isoFromUtc(dt) {
    const y = dt.getUTCFullYear();
    const m = String(dt.getUTCMonth() + 1).padStart(2, "0");
    const d = String(dt.getUTCDate()).padStart(2, "0");
    return y + "-" + m + "-" + d;
  }

  function addDaysIso(iso, deltaDays) {
    const dt = parseIsoUtc(iso);
    dt.setUTCDate(dt.getUTCDate() + deltaDays);
    return isoFromUtc(dt);
  }

  function fmtDateBR(iso) {
    if (!iso) return "";
    const p = String(iso).split("-");
    if (p.length !== 3) return iso;
    return p[2] + "/" + p[1] + "/" + p[0];
  }

  function fmtShortDateBR(iso) {
    if (!iso) return "";
    const p = String(iso).split("-");
    if (p.length !== 3) return iso;
    return p[2] + "/" + p[1];
  }

  function weekdayBR(iso) {
    if (!iso) return "";
    const names = ["Dom", "Seg", "Ter", "Qua", "Qui", "Sex", "S\u00e1b"];
    const dt = parseIsoUtc(iso);
    return names[dt.getUTCDay()] || "";
  }

  function periodLabel(p) {
    if (p === "1") return "Hoje";
    if (p === "7") return "\u00daltimos 7 dias";
    if (p === "30") return "\u00daltimos 30 dias";
    if (p === "90") return "\u00daltimos 90 dias";
    return "Todo o hist\u00f3rico";
  }

  function getPeriodBounds() {
    const today = (DATA.summary && DATA.summary.today) || isoFromUtc(new Date());
    if (state.period === "all") {
      return { winStart: null, winEnd: null, prevStart: null, prevEnd: null, today: today, daysCount: null };
    }
    const n = Math.max(1, Number(state.period) || 30);
    const winStart = addDaysIso(today, -(n - 1));
    const winEnd = today;
    const prevEnd = addDaysIso(winStart, -1);
    const prevStart = addDaysIso(prevEnd, -(n - 1));
    return { winStart: winStart, winEnd: winEnd, prevStart: prevStart, prevEnd: prevEnd, today: today, daysCount: n };
  }

  function inRange(iso, start, end) {
    if (start && iso < start) return false;
    if (end && iso > end) return false;
    return true;
  }

  function sliceDailyTuple(d, deckKey, discKey) {
    if (discKey && discKey !== "ALL") {
      const pair = (d.by_disc && d.by_disc[discKey]) || [0, 0, 0];
      return { total: pair[0] || 0, correct: pair[1] || 0, timeSec: pair[2] || 0 };
    }
    if (deckKey && deckKey !== "ALL") {
      const pair = (d.by_deck && d.by_deck[deckKey]) || [0, 0, 0];
      return { total: pair[0] || 0, correct: pair[1] || 0, timeSec: pair[2] || 0 };
    }
    return { total: d.total || 0, correct: d.correct || 0, timeSec: d.time_sec || 0 };
  }

  function getMaps() {
    const deckMap = {};
    (DATA.decks || []).forEach(function(dk) { deckMap[dk.key] = dk; });
    const discMap = {};
    (DATA.disciplines || []).forEach(function(d) { discMap[d.key] = d; });
    const topicMap = {};
    (DATA.topics || []).forEach(function(t) {
      topicMap[(t.deck || "") + "\u0000" + (t.discipline_key || "") + "\u0000" + (t.slug || "")] = t;
    });
    return { deckMap: deckMap, discMap: discMap, topicMap: topicMap };
  }

  function populateDeckSelect() {
    const current = state.deck;
    const decks = DATA.decks || [];
    deckSel.innerHTML = '<option value="ALL">Todos os baralhos (' + decks.length + ')</option>';
    let found = false;
    decks.forEach(function(dk) {
      const opt = document.createElement("option");
      opt.value = dk.key;
      opt.textContent = dk.label + " (" + fmtNum(dk.total_cards) + " cards)";
      deckSel.appendChild(opt);
      if (dk.key === current) found = true;
    });
    state.deck = found ? current : "ALL";
    deckSel.value = state.deck;
  }

  function populateDiscSelect() {
    const current = state.disc;
    const discs = (DATA.disciplines || []).filter(function(d) {
      return state.deck === "ALL" || d.deck === state.deck;
    });
    const labelCounts = {};
    discs.forEach(function(d) {
      labelCounts[d.label] = (labelCounts[d.label] || 0) + 1;
    });
    discSel.innerHTML = '<option value="ALL">Todas as disciplinas (' + discs.length + ')</option>';
    let found = false;
    discs.forEach(function(d) {
      const opt = document.createElement("option");
      opt.value = d.key;
      const prefix = (state.deck === "ALL" && labelCounts[d.label] > 1 && d.deck) ? ("[" + d.deck + "] ") : "";
      opt.textContent = prefix + d.label + " (" + fmtNum(d.total_cards) + " cards)";
      discSel.appendChild(opt);
      if (d.key === current) found = true;
    });
    state.disc = found ? current : "ALL";
    discSel.value = state.disc;
  }

  function getAvailableDays() {
    const today = (DATA.summary && DATA.summary.today) || "";
    const set = {};
    Object.keys(DATA.daily_details || {}).forEach(function(k) { set[k] = true; });
    (DATA.daily || []).forEach(function(d) { if (d.date) set[d.date] = true; });
    if (today) set[today] = true;
    const arr = Object.keys(set);
    arr.sort();
    arr.reverse(); // mais recente primeiro
    return arr;
  }

  function ensureSelectedDay() {
    const days = getAvailableDays();
    const today = (DATA.summary && DATA.summary.today) || "";
    if (state.selectedDay && days.indexOf(state.selectedDay) !== -1) {
      return days;
    }
    if (today && DATA.daily_details && DATA.daily_details[today]) {
      state.selectedDay = today;
    } else {
      const detailKeys = Object.keys(DATA.daily_details || {}).sort();
      state.selectedDay = detailKeys.length ? detailKeys[detailKeys.length - 1] : (days[0] || today);
    }
    return days;
  }

  function populateDaySelect() {
    const days = ensureSelectedDay();
    const today = (DATA.summary && DATA.summary.today) || "";
    const dailyLookup = {};
    (DATA.daily || []).forEach(function(d) { dailyLookup[d.date] = d; });

    daySelect.innerHTML = "";
    days.forEach(function(iso) {
      const opt = document.createElement("option");
      opt.value = iso;
      const dObj = dailyLookup[iso];
      const sl = dObj ? sliceDailyTuple(dObj, state.deck, state.disc) : { total: 0 };
      const tagHoje = iso === today ? " (Hoje)" : "";
      opt.textContent = fmtDateBR(iso) + tagHoje + " \u2014 " + fmtNum(sl.total) + " rev.";
      daySelect.appendChild(opt);
    });
    if (state.selectedDay) daySelect.value = state.selectedDay;

    const idx = days.indexOf(state.selectedDay);
    dayPrevBtn.disabled = idx === -1 || idx >= days.length - 1;
    dayNextBtn.disabled = idx <= 0;
  }

  function renderHeaderMeta() {
    const s = DATA.summary || {};
    const { discMap } = getMaps();
    const parts = [];
    parts.push(state.deck === "ALL" ? "Todos os baralhos" : state.deck);
    if (state.disc !== "ALL") {
      const dObj = discMap[state.disc];
      parts.push(dObj ? dObj.label : state.disc);
    } else {
      parts.push("Todas as disciplinas");
    }
    parts.push(periodLabel(state.period));
    parts.push("Sequ\u00eancia: " + fmtNum(s.streak_days || 0) + " dia(s)");
    document.getElementById("headerMeta").textContent = parts.join(" \u2022 ");
  }

  function computePeriodMetrics(deckKey, discKey, bounds) {
    const daily = DATA.daily || [];
    let curTot = 0, curCor = 0, curSec = 0;
    let prevTot = 0, prevCor = 0;
    for (let i = 0; i < daily.length; i++) {
      const row = daily[i];
      if (!bounds.winStart || inRange(row.date, bounds.winStart, bounds.winEnd)) {
        const sl = sliceDailyTuple(row, deckKey, discKey);
        curTot += sl.total;
        curCor += sl.correct;
        curSec += sl.timeSec;
      } else if (bounds.prevStart && inRange(row.date, bounds.prevStart, bounds.prevEnd)) {
        const slPrev = sliceDailyTuple(row, deckKey, discKey);
        prevTot += slPrev.total;
        prevCor += slPrev.correct;
      }
    }
    const acc = curTot > 0 ? Math.round((1000.0 * curCor) / curTot) / 10 : null;
    const prevAcc = prevTot > 0 ? Math.round((1000.0 * prevCor) / prevTot) / 10 : null;
    const delta = (acc != null && prevAcc != null) ? Math.round((acc - prevAcc) * 10) / 10 : null;
    const avgSec = (curTot > 0 && curSec > 0) ? Math.round((10.0 * curSec) / curTot) / 10 : null;
    return { total: curTot, correct: curCor, wrong: curTot - curCor, timeSec: curSec, acc: acc, delta: delta, avgSec: avgSec };
  }

  function renderKPIs() {
    const s = DATA.summary || {};
    const { deckMap, discMap } = getMaps();
    const bounds = getPeriodBounds();

    // Dados estruturais (cards, cobertura, maduros) dependem de baralho/disciplina
    let totalCards = s.total_cards || 0;
    let studiedCards = s.studied_cards || 0;
    let matureCards = s.mature_cards || 0;
    let structDelta = s.delta_7d;
    let structAvgTime = s.avg_time_sec;
    let structTotal = s.total_reviews || 0;
    let structCorrect = null;
    let structAcc = s.accuracy;

    if (state.disc !== "ALL" && discMap[state.disc]) {
      const d = discMap[state.disc];
      totalCards = d.total_cards;
      studiedCards = d.studied_cards;
      matureCards = d.mature_cards;
      structDelta = d.delta_recent;
      structAvgTime = d.avg_time_sec;
      structTotal = d.reviews;
      structCorrect = d.correct;
      structAcc = d.accuracy;
    } else if (state.deck !== "ALL" && deckMap[state.deck]) {
      const dk = deckMap[state.deck];
      totalCards = dk.total_cards;
      studiedCards = dk.studied_cards;
      matureCards = dk.mature_cards;
      structDelta = dk.delta_7d;
      structAvgTime = dk.avg_time_sec;
      structTotal = dk.reviews;
      structCorrect = dk.correct;
      structAcc = dk.accuracy;
    }

    const cov = totalCards > 0 ? Math.round((1000 * studiedCards) / totalCards) / 10 : 0;

    let acc = structAcc;
    let delta = structDelta;
    let revs = structTotal;
    let cor = structCorrect;
    let wrg = cor != null ? (revs - cor) : null;
    let avgTime = structAvgTime;
    let totalSec = 0;

    if (state.period !== "all") {
      const m = computePeriodMetrics(state.deck, state.disc, bounds);
      acc = m.acc;
      delta = m.delta;
      revs = m.total;
      cor = m.correct;
      wrg = m.wrong;
      avgTime = m.avgSec;
      totalSec = m.timeSec;
    } else {
      const mAll = computePeriodMetrics(state.deck, state.disc, bounds);
      totalSec = mAll.timeSec;
      if (cor == null) {
        cor = mAll.correct;
        wrg = mAll.wrong;
      }
    }

    const accEl = document.getElementById("kpiAcc");
    accEl.textContent = fmtPct(acc);
    accEl.className = "kpi-value " + accClass(acc);

    const deltaHint = state.period === "all"
      ? "Compara\u00e7\u00e3o entre os \u00faltimos 7 dias e os 7 dias anteriores"
      : ("Diferen\u00e7a em pp vs. " + (state.period === "1" ? "ontem" : (state.period + " dias anteriores")));
    document.getElementById("kpiDelta").innerHTML = deltaBadge(delta, deltaHint);

    document.getElementById("kpiAccSub").textContent =
      state.period === "all"
        ? "Hist\u00f3rico completo (varia\u00e7\u00e3o 7d)"
        : (delta == null ? (periodLabel(state.period) + " (sem base anterior)") : ("Comparado aos " + (state.period === "1" ? "dados de ontem" : (state.period + "d anteriores"))));

    document.getElementById("kpiRevs").textContent = fmtNum(revs);
    document.getElementById("kpiRevsSub").textContent =
      cor != null ? (fmtNum(cor) + " acertos \u2022 " + fmtNum(wrg) + " erros (" + periodLabel(state.period).toLowerCase() + ")") : periodLabel(state.period);

    document.getElementById("kpiCov").textContent = fmtPct(cov);
    const scopeLbl = state.disc !== "ALL" ? "da disciplina" : (state.deck !== "ALL" ? "do baralho" : "da cole\u00e7\u00e3o");
    document.getElementById("kpiCovSub").textContent =
      fmtNum(studiedCards) + " de " + fmtNum(totalCards) + " cards vistos (" + scopeLbl + ")";

    document.getElementById("kpiMature").textContent = fmtNum(matureCards);
    document.getElementById("kpiMatureSub").textContent = "Intervalo igual ou maior que 21d (" + scopeLbl + ")";

    document.getElementById("kpiTime").textContent = fmtSec(avgTime);
    document.getElementById("kpiTimeSub").textContent =
      totalSec > 0 ? ("Tempo total no per\u00edodo: " + fmtDuration(totalSec)) : "Por revis\u00e3o respondida";
  }

  function isoWeekStart(dateStr) {
    const dt = parseIsoUtc(dateStr);
    const day = dt.getUTCDay();
    const diff = (day === 0 ? -6 : 1) - day;
    dt.setUTCDate(dt.getUTCDate() + diff);
    return isoFromUtc(dt);
  }

  function buildSeries() {
    const bounds = getPeriodBounds();
    const rows = [];
    (DATA.daily || []).forEach(function(d) {
      if (bounds.winStart && !inRange(d.date, bounds.winStart, bounds.winEnd)) return;
      const sl = sliceDailyTuple(d, state.deck, state.disc);
      if (sl.total <= 0) return;
      rows.push({
        date: d.date,
        total: sl.total,
        correct: sl.correct,
        wrong: sl.total - sl.correct,
        acc: Math.round((1000 * sl.correct) / sl.total) / 10,
        timeSec: sl.timeSec
      });
    });

    if (state.gran === "day") {
      return rows.map(function(r) {
        return {
          date: r.date,
          label: fmtShortDateBR(r.date),
          fullDate: fmtDateBR(r.date) + " (" + weekdayBR(r.date) + ")",
          total: r.total,
          correct: r.correct,
          wrong: r.wrong,
          acc: r.acc,
          timeSec: r.timeSec
        };
      });
    }

    const weeks = {};
    rows.forEach(function(r) {
      const wk = isoWeekStart(r.date);
      if (!weeks[wk]) weeks[wk] = { date: wk, total: 0, correct: 0, wrong: 0, timeSec: 0 };
      weeks[wk].total += r.total;
      weeks[wk].correct += r.correct;
      weeks[wk].wrong += r.wrong;
      weeks[wk].timeSec += r.timeSec;
    });

    return Object.keys(weeks).sort().map(function(wk) {
      const w = weeks[wk];
      return {
        date: wk,
        label: "Sem " + fmtShortDateBR(wk),
        fullDate: "Semana de " + fmtDateBR(wk),
        total: w.total,
        correct: w.correct,
        wrong: w.wrong,
        acc: w.total ? Math.round((1000 * w.correct) / w.total) / 10 : 0,
        timeSec: w.timeSec
      };
    });
  }

  function showTip(evt, html) {
    tooltip.innerHTML = html;
    tooltip.style.opacity = "1";
    const pad = 12;
    const x = Math.min(window.innerWidth - 260, evt.clientX + pad);
    const y = Math.max(10, evt.clientY - 46);
    tooltip.style.left = x + "px";
    tooltip.style.top = y + "px";
  }

  function hideTip() {
    tooltip.style.opacity = "0";
  }

  function selectDayFromChart(dateIso) {
    if (!dateIso || state.gran !== "day") return;
    state.selectedDay = dateIso;
    renderDailyXRay();
    renderCharts();
    if (xrayCard) {
      xrayCard.classList.add("card-flash");
      setTimeout(function() { xrayCard.classList.remove("card-flash"); }, 700);
    }
  }

  function renderAccChart(series) {
    const host = document.getElementById("accChartBox");
    if (!series.length) {
      host.innerHTML = '<div class="chart-empty">Sem revis\u00f5es no per\u00edodo e filtro selecionados.</div>';
      return;
    }
    const W = 560, H = 205;
    const padL = 38, padR = 14, padT = 14, padB = 26;
    const pw = W - padL - padR;
    const ph = H - padT - padB;

    const minY = 0, maxY = 100;
    const xAt = function(i) {
      return series.length === 1 ? (padL + pw / 2) : (padL + (i / (series.length - 1)) * pw);
    };
    const yAt = function(v) {
      return padT + ph - ((v - minY) / (maxY - minY)) * ph;
    };

    let svg = '<svg class="chart-svg" viewBox="0 0 ' + W + ' ' + H + '" preserveAspectRatio="none">';
    svg += '<defs><linearGradient id="cbAccGrad" x1="0" y1="0" x2="0" y2="1">'
      + '<stop offset="0%" stop-color="var(--color-primary)" stop-opacity="0.28"/>'
      + '<stop offset="100%" stop-color="var(--color-primary)" stop-opacity="0.0"/>'
      + '</linearGradient></defs>';

    [0, 25, 50, 75, 100].forEach(function(tick) {
      const y = yAt(tick);
      svg += '<line x1="' + padL + '" y1="' + y.toFixed(1) + '" x2="' + (W - padR) + '" y2="' + y.toFixed(1)
        + '" stroke="var(--border-subtle)" stroke-width="1"/>';
      svg += '<text x="' + (padL - 8) + '" y="' + (y + 4).toFixed(1)
        + '" text-anchor="end" fill="var(--text-tertiary)" font-size="10">' + tick + '%</text>';
    });

    const y80 = yAt(80);
    svg += '<line x1="' + padL + '" y1="' + y80.toFixed(1) + '" x2="' + (W - padR) + '" y2="' + y80.toFixed(1)
      + '" stroke="var(--color-green)" stroke-opacity="0.35" stroke-dasharray="4 4" stroke-width="1"/>';

    const pts = series.map(function(s, i) { return { x: xAt(i), y: yAt(s.acc), s: s }; });

    if (pts.length > 1) {
      const lineD = pts.map(function(p, i) { return (i === 0 ? "M" : "L") + p.x.toFixed(1) + "," + p.y.toFixed(1); }).join(" ");
      const areaD = lineD + " L" + pts[pts.length - 1].x.toFixed(1) + "," + (padT + ph) + " L" + pts[0].x.toFixed(1) + "," + (padT + ph) + " Z";
      svg += '<path d="' + areaD + '" fill="url(#cbAccGrad)"/>';
      svg += '<path d="' + lineD + '" fill="none" stroke="var(--color-primary)" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>';
    }

    const stepLbl = Math.max(1, Math.ceil(series.length / 6));
    pts.forEach(function(p, i) {
      if (i === 0 || i === pts.length - 1 || i % stepLbl === 0) {
        svg += '<text x="' + p.x.toFixed(1) + '" y="' + (H - 6)
          + '" text-anchor="middle" fill="var(--text-tertiary)" font-size="10">' + escHtml(p.s.label) + '</text>';
      }
      const isSelected = state.gran === "day" && p.s.date === state.selectedDay;
      const r = isSelected ? 6 : (pts.length <= 45 ? 4 : 3);
      if (isSelected) {
        svg += '<circle cx="' + p.x.toFixed(1) + '" cy="' + p.y.toFixed(1)
          + '" r="10" fill="var(--color-primary)" fill-opacity="0.20"/>';
      }
      svg += '<circle class="cb-dot' + (state.gran === "day" ? " clickable-chart" : "") + '" data-idx="' + i + '" cx="' + p.x.toFixed(1) + '" cy="' + p.y.toFixed(1)
        + '" r="' + r + '" fill="var(--bg-surface)" stroke="' + (isSelected ? "var(--color-green)" : "var(--color-primary)") + '" stroke-width="2.4"/>';
    });

    svg += '</svg>';
    host.innerHTML = svg;

    host.querySelectorAll(".cb-dot").forEach(function(el) {
      const idx = Number(el.getAttribute("data-idx"));
      const item = series[idx];
      el.addEventListener("mousemove", function(ev) {
        const extra = state.gran === "day" ? '<div style="color:var(--text-tertiary);font-size:10.5px;">Clique para abrir Raio-X</div>' : "";
        showTip(ev, '<strong>' + escHtml(item.fullDate) + '</strong><div>Acerto: <b>' + fmtPct(item.acc) + '</b> (' + fmtNum(item.correct) + '/' + fmtNum(item.total) + ')</div>' + extra);
      });
      el.addEventListener("mouseleave", hideTip);
      if (state.gran === "day") {
        el.addEventListener("click", function() { selectDayFromChart(item.date); });
      }
    });
  }

  function renderVolChart(series) {
    const host = document.getElementById("volChartBox");
    if (!series.length) {
      host.innerHTML = '<div class="chart-empty">Sem dados de volume neste filtro.</div>';
      return;
    }
    const W = 560, H = 205;
    const padL = 42, padR = 12, padT = 14, padB = 26;
    const pw = W - padL - padR;
    const ph = H - padT - padB;

    const maxTot = Math.max.apply(null, series.map(function(s) { return s.total; }).concat([1]));
    const slotW = pw / series.length;
    const barW = Math.max(4, Math.min(28, slotW * 0.64));

    let svg = '<svg class="chart-svg" viewBox="0 0 ' + W + ' ' + H + '" preserveAspectRatio="none">';
    [0, Math.round(maxTot / 2), maxTot].forEach(function(tick) {
      const y = padT + ph - (tick / maxTot) * ph;
      svg += '<line x1="' + padL + '" y1="' + y.toFixed(1) + '" x2="' + (W - padR) + '" y2="' + y.toFixed(1)
        + '" stroke="var(--border-subtle)" stroke-width="1"/>';
      svg += '<text x="' + (padL - 8) + '" y="' + (y + 4).toFixed(1)
        + '" text-anchor="end" fill="var(--text-tertiary)" font-size="10">' + fmtNum(tick) + '</text>';
    });

    const stepLbl = Math.max(1, Math.ceil(series.length / 6));
    series.forEach(function(s, i) {
      const cx = padL + i * slotW + slotW / 2;
      const x = cx - barW / 2;
      const totH = Math.max(2, (s.total / maxTot) * ph);
      const corH = (s.correct / maxTot) * ph;
      const wrgH = Math.max(0, totH - corH);
      const yCor = padT + ph - corH;
      const yWrg = yCor - wrgH;
      const isSelected = state.gran === "day" && s.date === state.selectedDay;

      svg += '<g class="cb-bar' + (state.gran === "day" ? " clickable-chart" : "") + '" data-idx="' + i + '">';
      if (isSelected) {
        svg += '<rect x="' + (x - 2.5).toFixed(1) + '" y="' + (padT).toFixed(1)
          + '" width="' + (barW + 5).toFixed(1) + '" height="' + ph.toFixed(1)
          + '" rx="4" fill="var(--color-primary)" fill-opacity="0.14" stroke="var(--color-primary-border)" stroke-width="1"/>';
      }
      if (corH > 0) {
        svg += '<rect x="' + x.toFixed(1) + '" y="' + yCor.toFixed(1)
          + '" width="' + barW.toFixed(1) + '" height="' + corH.toFixed(1)
          + '" rx="3" fill="var(--color-green)" fill-opacity="0.88"/>';
      }
      if (wrgH > 0) {
        svg += '<rect x="' + x.toFixed(1) + '" y="' + yWrg.toFixed(1)
          + '" width="' + barW.toFixed(1) + '" height="' + wrgH.toFixed(1)
          + '" rx="3" fill="var(--color-red)" fill-opacity="0.82"/>';
      }
      svg += '<rect x="' + (padL + i * slotW).toFixed(1) + '" y="' + padT + '" width="' + slotW.toFixed(1)
        + '" height="' + ph + '" fill="transparent"/></g>';

      if (i === 0 || i === series.length - 1 || i % stepLbl === 0) {
        svg += '<text x="' + cx.toFixed(1) + '" y="' + (H - 6)
          + '" text-anchor="middle" fill="var(--text-tertiary)" font-size="10">' + escHtml(s.label) + '</text>';
      }
    });

    svg += '</svg>';
    host.innerHTML = svg;

    host.querySelectorAll(".cb-bar").forEach(function(el) {
      const idx = Number(el.getAttribute("data-idx"));
      const item = series[idx];
      el.addEventListener("mousemove", function(ev) {
        const extra = state.gran === "day" ? '<div style="color:var(--text-tertiary);font-size:10.5px;">Clique para abrir Raio-X</div>' : "";
        showTip(ev, '<strong>' + escHtml(item.fullDate) + '</strong><div>Acertos: ' + fmtNum(item.correct) + ' | Erros: ' + fmtNum(item.wrong) + ' (' + fmtPct(item.acc) + ')</div>' + extra);
      });
      el.addEventListener("mouseleave", hideTip);
      if (state.gran === "day") {
        el.addEventListener("click", function() { selectDayFromChart(item.date); });
      }
    });
  }

  function renderCharts() {
    const series = buildSeries();
    const hint = state.period === "1"
      ? "Dia atual (clique para inspecionar)"
      : (state.period === "all" ? "Todo o hist\u00f3rico" : ("\u00daltimos " + state.period + " dias"));
    document.getElementById("accChartHint").textContent = hint;
    document.getElementById("volChartHint").textContent = series.length
      ? (series.length + (state.gran === "day" ? " dia(s) com estudo" : " semana(s)"))
      : "Sem pontos";
    renderAccChart(series);
    renderVolChart(series);
  }

  function renderDailyXRay() {
    populateDaySelect();
    const day = state.selectedDay;
    const today = (DATA.summary && DATA.summary.today) || "";
    const detail = (DATA.daily_details && day && DATA.daily_details[day]) || null;

    document.getElementById("xrayDateLabel").textContent =
      day ? (weekdayBR(day) + ", " + fmtDateBR(day) + (day === today ? " \u2022 Hoje" : "")) : "\u2014";

    // Filtrar itens por baralho e disciplina selecionados
    const items = (detail && detail.items ? detail.items : []).filter(function(row) {
      const rDk = row[0], dK = row[1];
      if (state.deck !== "ALL" && rDk !== state.deck) return false;
      if (state.disc !== "ALL" && dK !== state.disc) return false;
      return true;
    });

    const hoursRaw = (detail && detail.hours ? detail.hours : []).filter(function(row) {
      const rDk = row[1], dK = row[2];
      if (state.deck !== "ALL" && rDk !== state.deck) return false;
      if (state.disc !== "ALL" && dK !== state.disc) return false;
      return true;
    });

    let dayTot = 0, dayCor = 0, daySec = 0;
    const discAgg = {};
    const discOrder = [];
    const topicSet = {};

    items.forEach(function(row) {
      const rDk = row[0], dK = row[1], dLbl = row[2], tSlug = row[3], revs = row[5], cor = row[6], tSec = row[7];
      dayTot += revs;
      dayCor += cor;
      daySec += tSec;
      topicSet[dK + "\u0000" + tSlug] = true;
      if (!discAgg[dK]) {
        discAgg[dK] = { key: dK, deck: rDk, label: dLbl, revs: 0, cor: 0, timeSec: 0 };
        discOrder.push(discAgg[dK]);
      }
      discAgg[dK].revs += revs;
      discAgg[dK].cor += cor;
      discAgg[dK].timeSec += tSec;
    });

    // Fallback com DATA.daily se o dia tiver mais de 180 dias ativos (fora da janela de daily_details)
    let truncatedOlder = false;
    if (!detail && day) {
      const dailyMatch = (DATA.daily || []).find(function(d) { return d.date === day; });
      if (dailyMatch) {
        const sl = sliceDailyTuple(dailyMatch, state.deck, state.disc);
        dayTot = sl.total;
        dayCor = sl.correct;
        daySec = sl.timeSec;
        if (dayTot > 0) truncatedOlder = true;
      }
    }

    const dayWrg = Math.max(0, dayTot - dayCor);
    const dayAcc = dayTot > 0 ? Math.round((1000 * dayCor) / dayTot) / 10 : null;
    const avgSec = (dayTot > 0 && daySec > 0) ? Math.round((10 * daySec) / dayTot) / 10 : null;

    document.getElementById("xrayRevs").textContent = fmtNum(dayTot);
    document.getElementById("xrayRevsSub").textContent =
      dayTot > 0 ? (fmtNum(dayCor) + " certas \u2022 " + fmtNum(dayWrg) + " erradas") : "Nenhuma revis\u00e3o neste filtro";

    const xAccEl = document.getElementById("xrayAcc");
    xAccEl.textContent = fmtPct(dayAcc);
    xAccEl.className = "mini-kpi-val " + accClass(dayAcc);
    document.getElementById("xrayAccSub").textContent =
      dayTot > 0 ? (fmtNum(Object.keys(topicSet).length) + " assunto(s) estudado(s)") : "Sem dados";

    document.getElementById("xrayTime").textContent = fmtDuration(daySec);
    document.getElementById("xrayTimeSub").textContent =
      avgSec != null ? ("M\u00e9dia de " + fmtSec(avgSec) + " por card") : "Sem registro de tempo";

    discOrder.sort(function(a, b) { return b.revs - a.revs || a.label.localeCompare(b.label, "pt-BR"); });
    const topDisc = discOrder[0];
    document.getElementById("xrayFocus").textContent = topDisc ? topDisc.label : (truncatedOlder ? "Hist\u00f3rico antigo" : "\u2014");
    document.getElementById("xrayFocusSub").textContent = topDisc
      ? (fmtNum(topDisc.revs) + " rev (" + fmtPct(Math.round((1000 * topDisc.cor) / topDisc.revs) / 10) + ") \u2022 " + discOrder.length + " disc.")
      : (truncatedOlder ? "Detalhe hor\u00e1rio salvo nos \u00faltimos 180 dias" : "Selecione outro dia no menu acima");

    // Grafico horario 00h..23h
    const hrBuckets = [];
    for (let h = 0; h < 24; h++) hrBuckets.push({ hour: h, revs: 0, cor: 0 });
    hoursRaw.forEach(function(row) {
      const hr = row[0], revs = row[3], cor = row[4];
      if (hr >= 0 && hr < 24) {
        hrBuckets[hr].revs += revs;
        hrBuckets[hr].cor += cor;
      }
    });

    const hourHost = document.getElementById("xrayHourChart");
    const maxHr = Math.max.apply(null, hrBuckets.map(function(b) { return b.revs; }));
    if (maxHr <= 0) {
      hourHost.innerHTML = '<div class="chart-empty" style="height:145px;">'
        + (truncatedOlder ? "Detalhamento por hora dispon\u00edvel nos \u00faltimos 180 dias ativos." : "Sem revis\u00f5es neste dia/filtro.")
        + '</div>';
    } else {
      const W = 920, H = 155;
      const padL = 34, padR = 12, padT = 12, padB = 24;
      const pw = W - padL - padR;
      const ph = H - padT - padB;
      const slotW = pw / 24;
      const barW = Math.max(10, slotW * 0.62);

      let svg = '<svg class="chart-svg-sm" viewBox="0 0 ' + W + ' ' + H + '" preserveAspectRatio="none">';
      [0, Math.round(maxHr / 2), maxHr].forEach(function(tick) {
        const y = padT + ph - (tick / maxHr) * ph;
        svg += '<line x1="' + padL + '" y1="' + y.toFixed(1) + '" x2="' + (W - padR) + '" y2="' + y.toFixed(1)
          + '" stroke="var(--border-subtle)" stroke-width="1"/>';
        svg += '<text x="' + (padL - 6) + '" y="' + (y + 3).toFixed(1)
          + '" text-anchor="end" fill="var(--text-tertiary)" font-size="10">' + fmtNum(tick) + '</text>';
      });

      hrBuckets.forEach(function(b) {
        const cx = padL + b.hour * slotW + slotW / 2;
        const x = cx - barW / 2;
        if (b.revs > 0) {
          const totH = Math.max(2, (b.revs / maxHr) * ph);
          const corH = (b.cor / maxHr) * ph;
          const wrgH = Math.max(0, totH - corH);
          const yCor = padT + ph - corH;
          const yWrg = yCor - wrgH;
          svg += '<g class="cb-hr-bar" data-hr="' + b.hour + '">';
          if (corH > 0) {
            svg += '<rect x="' + x.toFixed(1) + '" y="' + yCor.toFixed(1)
              + '" width="' + barW.toFixed(1) + '" height="' + corH.toFixed(1)
              + '" rx="3" fill="var(--color-green)" fill-opacity="0.86"/>';
          }
          if (wrgH > 0) {
            svg += '<rect x="' + x.toFixed(1) + '" y="' + yWrg.toFixed(1)
              + '" width="' + barW.toFixed(1) + '" height="' + wrgH.toFixed(1)
              + '" rx="3" fill="var(--color-red)" fill-opacity="0.80"/>';
          }
          svg += '<rect x="' + (padL + b.hour * slotW).toFixed(1) + '" y="' + padT + '" width="' + slotW.toFixed(1)
            + '" height="' + ph + '" fill="transparent"/></g>';
        }
        if (b.hour % 2 === 0 || b.hour === 23) {
          svg += '<text x="' + cx.toFixed(1) + '" y="' + (H - 6)
            + '" text-anchor="middle" fill="var(--text-tertiary)" font-size="10">'
            + (b.hour < 10 ? "0" : "") + b.hour + 'h</text>';
        }
      });

      svg += '</svg>';
      hourHost.innerHTML = svg;

      hourHost.querySelectorAll(".cb-hr-bar").forEach(function(el) {
        const hr = Number(el.getAttribute("data-hr"));
        const b = hrBuckets[hr];
        const hAcc = b.revs ? Math.round((1000 * b.cor) / b.revs) / 10 : 0;
        const hrStr = (hr < 10 ? "0" : "") + hr + ":00 \u2013 " + (hr < 10 ? "0" : "") + hr + ":59";
        el.addEventListener("mousemove", function(ev) {
          showTip(ev, '<strong>' + hrStr + '</strong><div>' + fmtNum(b.revs) + ' rev. (' + fmtNum(b.cor) + ' certas, ' + fmtPct(hAcc) + ')</div>');
        });
        el.addEventListener("mouseleave", hideTip);
      });
    }

    // Tabela: Disciplinas no dia
    const dBody = document.getElementById("xrayDiscBody");
    if (!discOrder.length) {
      dBody.innerHTML = '<tr><td colspan="4" class="kpi-sub">Nenhuma disciplina revisada neste dia/filtro.</td></tr>';
    } else {
      dBody.innerHTML = discOrder.map(function(d) {
        const acc = d.revs ? Math.round((1000 * d.cor) / d.revs) / 10 : null;
        const selected = state.disc === d.key ? " row-selected" : "";
        return '<tr class="clickable' + selected + '" data-disc="' + escHtml(d.key) + '">'
          + '<td><div class="disc-name">' + escHtml(d.label) + '</div>'
          + (state.deck === "ALL" ? '<div class="disc-sub">' + escHtml(d.deck) + '</div>' : '')
          + '</td>'
          + '<td class="num">' + fmtNum(d.revs) + '</td>'
          + '<td class="num"><strong class="' + accClass(acc) + '">' + fmtPct(acc) + '</strong></td>'
          + '<td class="num">' + fmtDuration(d.timeSec) + '</td>'
          + '</tr>';
      }).join("");

      dBody.querySelectorAll("tr[data-disc]").forEach(function(tr) {
        tr.addEventListener("click", function() {
          const dk = tr.getAttribute("data-disc");
          state.disc = (state.disc === dk) ? "ALL" : dk;
          discSel.value = state.disc;
          renderAll();
        });
      });
    }

    // Tabela: Assuntos no dia
    const tBody = document.getElementById("xrayTopicsBody");
    if (!items.length) {
      tBody.innerHTML = '<tr><td colspan="4" class="kpi-sub">Nenhum assunto detalhado neste dia/filtro.</td></tr>';
    } else {
      const sortedItems = items.slice().sort(function(a, b) {
        return b[5] - a[5] || String(a[4]).localeCompare(String(b[4]), "pt-BR");
      });
      tBody.innerHTML = sortedItems.slice(0, 60).map(function(row) {
        const dK = row[1], dLbl = row[2], tLbl = row[4], revs = row[5], cor = row[6], tSec = row[7];
        const acc = revs > 0 ? Math.round((1000 * cor) / revs) / 10 : null;
        return '<tr class="clickable" data-disc="' + escHtml(dK) + '">'
          + '<td><div class="disc-name">' + escHtml(tLbl) + '</div>'
          + '<div class="disc-sub">' + escHtml(dLbl) + '</div></td>'
          + '<td class="num">' + fmtNum(revs) + '</td>'
          + '<td class="num"><strong class="' + accClass(acc) + '">' + fmtPct(acc) + '</strong></td>'
          + '<td class="num">' + fmtDuration(tSec) + '</td>'
          + '</tr>';
      }).join("");

      tBody.querySelectorAll("tr[data-disc]").forEach(function(tr) {
        tr.addEventListener("click", function() {
          const dk = tr.getAttribute("data-disc");
          state.disc = (state.disc === dk) ? "ALL" : dk;
          discSel.value = state.disc;
          renderAll();
        });
      });
    }
  }

  function computePeriodDisciplines(bounds) {
    const base = (DATA.disciplines || []).filter(function(d) {
      return state.deck === "ALL" || d.deck === state.deck;
    });

    if (state.period === "all") {
      return base.map(function(d) {
        return {
          key: d.key,
          label: d.label,
          deck: d.deck,
          reviews: d.reviews,
          accuracy: d.accuracy,
          delta: d.delta_recent,
          studied_cards: d.studied_cards,
          total_cards: d.total_cards,
          avg_time_sec: d.avg_time_sec
        };
      });
    }

    const daily = DATA.daily || [];
    const curAgg = {};
    const prevAgg = {};
    for (let i = 0; i < daily.length; i++) {
      const row = daily[i];
      const byD = row.by_disc || {};
      if (inRange(row.date, bounds.winStart, bounds.winEnd)) {
        Object.keys(byD).forEach(function(k) {
          const vals = byD[k];
          if (!curAgg[k]) curAgg[k] = [0, 0, 0];
          curAgg[k][0] += vals[0] || 0;
          curAgg[k][1] += vals[1] || 0;
          curAgg[k][2] += vals[2] || 0;
        });
      } else if (bounds.prevStart && inRange(row.date, bounds.prevStart, bounds.prevEnd)) {
        Object.keys(byD).forEach(function(k) {
          const vals = byD[k];
          if (!prevAgg[k]) prevAgg[k] = [0, 0];
          prevAgg[k][0] += vals[0] || 0;
          prevAgg[k][1] += vals[1] || 0;
        });
      }
    }

    const rows = [];
    base.forEach(function(d) {
      const c = curAgg[d.key] || [0, 0, 0];
      if (c[0] <= 0 && state.disc !== d.key) return;
      const p = prevAgg[d.key] || [0, 0];
      const acc = c[0] > 0 ? Math.round((1000 * c[1]) / c[0]) / 10 : null;
      const prevAcc = p[0] > 0 ? Math.round((1000 * p[1]) / p[0]) / 10 : null;
      const delta = (acc != null && prevAcc != null) ? Math.round((acc - prevAcc) * 10) / 10 : null;
      const avgTime = (c[0] > 0 && c[2] > 0) ? Math.round((10 * c[2]) / c[0]) / 10 : null;
      rows.push({
        key: d.key,
        label: d.label,
        deck: d.deck,
        reviews: c[0],
        accuracy: acc,
        delta: delta,
        studied_cards: d.studied_cards,
        total_cards: d.total_cards,
        avg_time_sec: avgTime
      });
    });

    rows.sort(function(a, b) {
      return b.reviews - a.reviews || a.label.localeCompare(b.label, "pt-BR");
    });
    return rows;
  }

  function renderDisciplinesTable() {
    const body = document.getElementById("discTableBody");
    const bounds = getPeriodBounds();
    const list = computePeriodDisciplines(bounds);

    document.getElementById("discTableHint").textContent =
      state.period === "all"
        ? "Clique em uma disciplina para filtrar gr\u00e1ficos e assuntos"
        : (list.length + " disciplina(s) com revis\u00f5es (" + periodLabel(state.period).toLowerCase() + ") \u2022 clique para filtrar");

    if (!list.length) {
      body.innerHTML = '<tr><td colspan="6" class="kpi-sub">Nenhuma disciplina com revis\u00f5es no per\u00edodo e baralho selecionados.</td></tr>';
      return;
    }

    const showDeckSub = state.deck === "ALL";
    body.innerHTML = list.map(function(d) {
      const cov = d.total_cards ? Math.round((100 * d.studied_cards) / d.total_cards) : 0;
      const acc = d.accuracy;
      const w = acc == null ? 0 : Math.max(0, Math.min(100, acc));
      const selected = state.disc === d.key ? " row-selected" : "";
      const deltaHint = state.period === "all"
        ? "Varia\u00e7\u00e3o 7d vs 7d anteriores (ou primeira/segunda metade)"
        : ("Varia\u00e7\u00e3o vs. " + (state.period === "1" ? "ontem" : (state.period + "d anteriores")));
      return '<tr class="clickable' + selected + '" data-disc="' + escHtml(d.key) + '">'
        + '<td><div class="disc-name">' + escHtml(d.label) + '</div>'
        + (showDeckSub && d.deck ? '<div class="disc-sub">' + escHtml(d.deck) + '</div>' : '')
        + '</td>'
        + '<td class="num">' + fmtNum(d.reviews) + '</td>'
        + '<td class="num">'
        +   '<span class="bar-track" style="margin-right:8px;"><span class="bar-fill" style="width:' + w + '%;background:' + barColor(acc) + ';"></span></span>'
        +   '<strong class="' + accClass(acc) + '">' + fmtPct(acc) + '</strong>'
        + '</td>'
        + '<td class="num">' + deltaBadge(d.delta, deltaHint) + '</td>'
        + '<td class="num">' + fmtNum(d.studied_cards) + ' / ' + fmtNum(d.total_cards) + ' (' + cov + '%)</td>'
        + '<td class="num">' + fmtSec(d.avg_time_sec) + '</td>'
        + '</tr>';
    }).join("");

    body.querySelectorAll("tr[data-disc]").forEach(function(tr) {
      tr.addEventListener("click", function() {
        const key = tr.getAttribute("data-disc");
        state.disc = (state.disc === key) ? "ALL" : key;
        discSel.value = state.disc;
        renderAll();
      });
    });
  }

  function computeActiveTopics() {
    const bounds = getPeriodBounds();
    const { topicMap } = getMaps();

    if (state.period === "all") {
      return (DATA.topics || []).filter(function(t) {
        if (state.deck !== "ALL" && t.deck !== state.deck) return false;
        if (state.disc !== "ALL" && t.discipline_key !== state.disc) return false;
        return true;
      }).map(function(t) {
        return {
          slug: t.slug,
          label: t.label,
          deck: t.deck,
          discipline: t.discipline,
          discipline_key: t.discipline_key,
          reviews: t.reviews,
          accuracy: t.accuracy,
          delta: t.delta_recent,
          studied_cards: t.studied_cards,
          total_cards: t.total_cards
        };
      });
    }

    const details = DATA.daily_details || {};
    const curAgg = {};
    const prevAgg = {};
    const keys = Object.keys(details);

    for (let i = 0; i < keys.length; i++) {
      const iso = keys[i];
      const isCur = inRange(iso, bounds.winStart, bounds.winEnd);
      const isPrev = bounds.prevStart && inRange(iso, bounds.prevStart, bounds.prevEnd);
      if (!isCur && !isPrev) continue;

      const items = details[iso].items || [];
      for (let j = 0; j < items.length; j++) {
        const row = items[j];
        const rDk = row[0], dK = row[1], dLbl = row[2], tSlug = row[3], tLbl = row[4], revs = row[5], cor = row[6];
        if (state.deck !== "ALL" && rDk !== state.deck) continue;
        if (state.disc !== "ALL" && dK !== state.disc) continue;
        const mapKey = rDk + "\u0000" + dK + "\u0000" + tSlug;
        if (isCur) {
          if (!curAgg[mapKey]) {
            curAgg[mapKey] = {
              slug: tSlug,
              label: tLbl,
              deck: rDk,
              discipline: dLbl,
              discipline_key: dK,
              revs: 0,
              cor: 0
            };
          }
          curAgg[mapKey].revs += revs;
          curAgg[mapKey].cor += cor;
        } else if (isPrev) {
          if (!prevAgg[mapKey]) prevAgg[mapKey] = [0, 0];
          prevAgg[mapKey][0] += revs;
          prevAgg[mapKey][1] += cor;
        }
      }
    }

    const list = Object.keys(curAgg).map(function(mapKey) {
      const item = curAgg[mapKey];
      const meta = topicMap[mapKey] || {};
      const acc = item.revs > 0 ? Math.round((1000 * item.cor) / item.revs) / 10 : null;
      const prev = prevAgg[mapKey];
      const prevAcc = (prev && prev[0] > 0) ? Math.round((1000 * prev[1]) / prev[0]) / 10 : null;
      const delta = (acc != null && prevAcc != null) ? Math.round((acc - prevAcc) * 10) / 10 : null;
      return {
        slug: item.slug,
        label: item.label,
        deck: item.deck,
        discipline: item.discipline,
        discipline_key: item.discipline_key,
        reviews: item.revs,
        accuracy: acc,
        delta: delta,
        studied_cards: meta.studied_cards != null ? meta.studied_cards : 0,
        total_cards: meta.total_cards != null ? meta.total_cards : 0
      };
    });

    list.sort(function(a, b) {
      if (a.accuracy == null && b.accuracy != null) return 1;
      if (a.accuracy != null && b.accuracy == null) return -1;
      if (a.accuracy !== b.accuracy) return a.accuracy - b.accuracy;
      return b.reviews - a.reviews || a.label.localeCompare(b.label, "pt-BR");
    });
    return list;
  }

  function renderWeakTopics(activeTopics) {
    const host = document.getElementById("weakList");
    const weak = activeTopics.filter(function(t) {
      return t.reviews >= 3 && t.accuracy != null;
    }).slice(0, 8);

    if (!weak.length) {
      host.innerHTML = '<div class="kpi-sub">Nenhum assunto com 3+ revis\u00f5es neste per\u00edodo/filtro.</div>';
      return;
    }

    host.innerHTML = weak.map(function(t) {
      return '<div class="weak-item" data-disc="' + escHtml(t.discipline_key) + '">'
        + '<div class="weak-meta">'
        +   '<div class="weak-title">' + escHtml(t.label) + '</div>'
        +   '<div class="weak-sub">' + escHtml(t.discipline)
        +     (state.deck === "ALL" && t.deck ? (' \u2022 ' + escHtml(t.deck)) : '')
        +     ' \u2022 ' + fmtNum(t.reviews) + ' rev.</div>'
        + '</div>'
        + '<div class="weak-score">'
        +   '<div class="' + accClass(t.accuracy) + '" style="font-weight:700;font-size:13.5px;">' + fmtPct(t.accuracy) + '</div>'
        +   '<div>' + deltaBadge(t.delta) + '</div>'
        + '</div>'
        + '</div>';
    }).join("");

    host.querySelectorAll(".weak-item").forEach(function(el) {
      el.addEventListener("click", function() {
        state.disc = el.getAttribute("data-disc");
        discSel.value = state.disc;
        renderAll();
      });
    });
  }

  function renderTopicsTable(activeTopics) {
    const body = document.getElementById("topicsTableBody");
    const q = (state.search || "").trim().toLowerCase();
    const list = activeTopics.filter(function(t) {
      if (q) {
        const hay = (t.label + " " + t.discipline + " " + (t.deck || "")).toLowerCase();
        if (hay.indexOf(q) === -1) return false;
      }
      return true;
    });

    document.getElementById("topicsCountLabel").textContent = fmtNum(list.length) + " assunto(s)";
    if (!list.length) {
      body.innerHTML = '<tr><td colspan="6" class="kpi-sub">Nenhum assunto encontrado para o per\u00edodo e filtros atuais.</td></tr>';
      return;
    }

    const capped = list.slice(0, 120);
    body.innerHTML = capped.map(function(t) {
      const deckBadge = (state.deck === "ALL" && t.deck)
        ? '<span class="topic-tag">' + escHtml(t.deck) + '</span>' : "";
      return '<tr>'
        + '<td><strong>' + escHtml(t.label) + '</strong>' + deckBadge + '</td>'
        + '<td>' + escHtml(t.discipline) + '</td>'
        + '<td class="num">' + fmtNum(t.reviews) + '</td>'
        + '<td class="num"><strong class="' + accClass(t.accuracy) + '">' + fmtPct(t.accuracy) + '</strong></td>'
        + '<td class="num">' + deltaBadge(t.delta) + '</td>'
        + '<td class="num">' + fmtNum(t.studied_cards) + ' / ' + fmtNum(t.total_cards) + '</td>'
        + '</tr>';
    }).join("");
  }

  function renderAll() {
    renderHeaderMeta();
    renderKPIs();
    renderCharts();
    renderDailyXRay();
    renderDisciplinesTable();
    const activeTopics = computeActiveTopics();
    renderWeakTopics(activeTopics);
    renderTopicsTable(activeTopics);
  }

  periodSeg.addEventListener("click", function(ev) {
    const btn = ev.target.closest(".seg-btn");
    if (!btn) return;
    periodSeg.querySelectorAll(".seg-btn").forEach(function(b) { b.classList.remove("active"); });
    btn.classList.add("active");
    state.period = btn.getAttribute("data-period") || "30";
    if (state.period === "1" && DATA.summary && DATA.summary.today) {
      state.selectedDay = DATA.summary.today;
    }
    renderAll();
  });

  granSeg.addEventListener("click", function(ev) {
    const btn = ev.target.closest(".seg-btn");
    if (!btn) return;
    granSeg.querySelectorAll(".seg-btn").forEach(function(b) { b.classList.remove("active"); });
    btn.classList.add("active");
    state.gran = btn.getAttribute("data-gran") || "day";
    renderCharts();
  });

  deckSel.addEventListener("change", function() {
    state.deck = deckSel.value || "ALL";
    state.disc = "ALL";
    populateDiscSelect();
    renderAll();
  });

  discSel.addEventListener("change", function() {
    state.disc = discSel.value || "ALL";
    renderAll();
  });

  daySelect.addEventListener("change", function() {
    state.selectedDay = daySelect.value || state.selectedDay;
    renderDailyXRay();
    renderCharts();
  });

  dayPrevBtn.addEventListener("click", function() {
    const days = getAvailableDays();
    const idx = days.indexOf(state.selectedDay);
    if (idx !== -1 && idx + 1 < days.length) {
      state.selectedDay = days[idx + 1];
      renderDailyXRay();
      renderCharts();
    }
  });

  dayNextBtn.addEventListener("click", function() {
    const days = getAvailableDays();
    const idx = days.indexOf(state.selectedDay);
    if (idx > 0) {
      state.selectedDay = days[idx - 1];
      renderDailyXRay();
      renderCharts();
    }
  });

  dayTodayBtn.addEventListener("click", function() {
    if (DATA.summary && DATA.summary.today) {
      state.selectedDay = DATA.summary.today;
      renderDailyXRay();
      renderCharts();
    }
  });

  topicSearch.addEventListener("input", function() {
    state.search = topicSearch.value || "";
    renderTopicsTable(computeActiveTopics());
  });

  btnRefresh.addEventListener("click", function() {
    if (typeof pycmd === "function") pycmd("analytics|refresh");
  });

  window.CerebrumAnalytics = {
    setData: function(newData) {
      DATA = newData || DATA;
      populateDeckSelect();
      populateDiscSelect();
      ensureSelectedDay();
      renderAll();
    },
    setTheme: function(dark) {
      document.body.classList.toggle("dark", !!dark);
      document.body.classList.toggle("nightMode", !!dark);
    }
  };

  populateDeckSelect();
  populateDiscSelect();
  ensureSelectedDay();
  renderAll();
})();
"""


def build_analytics_page(data: dict[str, Any], dark: bool) -> tuple[str, str]:
    """Gera (head_html, body_html) para AnkiWebView.stdHtml com tema claro/escuro."""
    payload = _safe_json_for_script(data)
    head_html = f"""<meta charset="utf-8"/>
<title>Cerebrum.IA — Análise por Disciplina e Assunto</title>
<style>{_CSS}</style>"""
    dark_js = "true" if dark else "false"
    body_html = f"""<script>
(function() {{
  if ({dark_js}) {{
    document.body.classList.add("dark", "nightMode");
  }} else {{
    document.body.classList.remove("dark", "nightMode", "night_mode");
  }}
}})();
</script>
<div class="cb-shell">
  <header class="cb-header">
    <div class="cb-brand">
      <div class="cb-brand-mark" aria-hidden="true">
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round">
          <path d="M3 3v18h18"/><path d="M7 14l4-4 4 3 5-6"/>
        </svg>
      </div>
      <div>
        <div class="cb-title">Cerebrum.<span>IA</span> &bull; An&aacute;lise de Desempenho</div>
        <div class="cb-subtitle" id="headerMeta">Carregando estat&iacute;sticas...</div>
      </div>
    </div>

    <div class="cb-controls">
      <div class="seg" id="periodSeg" title="Per&iacute;odo dos indicadores, gr&aacute;ficos e tabelas">
        <button class="seg-btn" data-period="1">Hoje</button>
        <button class="seg-btn" data-period="7">7d</button>
        <button class="seg-btn active" data-period="30">30d</button>
        <button class="seg-btn" data-period="90">90d</button>
        <button class="seg-btn" data-period="all">Tudo</button>
      </div>
      <div class="seg" id="granSeg" title="Granularidade temporal">
        <button class="seg-btn active" data-gran="day">Di&aacute;rio</button>
        <button class="seg-btn" data-gran="week">Semanal</button>
      </div>
      <select class="cb-select" id="deckFilter" title="Filtrar por baralho raiz"></select>
      <select class="cb-select" id="discFilter" title="Filtrar por disciplina"></select>
      <button class="cb-btn" id="btnRefresh" title="Recarregar dados ao vivo da cole&ccedil;&atilde;o">
        <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
          <path d="M21 12a9 9 0 1 1-2.64-6.36"/><polyline points="21 3 21 9 15 9"/>
        </svg>
        Atualizar
      </button>
    </div>
  </header>

  <section class="kpi-grid">
    <div class="kpi-card">
      <div class="kpi-label">Taxa de Acerto</div>
      <div class="kpi-value-row">
        <div class="kpi-value" id="kpiAcc">&mdash;</div>
        <div id="kpiDelta"></div>
      </div>
      <div class="kpi-sub" id="kpiAccSub">Varia&ccedil;&atilde;o comparativa</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">Revis&otilde;es</div>
      <div class="kpi-value" id="kpiRevs">0</div>
      <div class="kpi-sub" id="kpiRevsSub">No per&iacute;odo selecionado</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">Cobertura</div>
      <div class="kpi-value" id="kpiCov">0%</div>
      <div class="kpi-sub" id="kpiCovSub">Cards estudados</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">Cards Maduros</div>
      <div class="kpi-value" id="kpiMature">0</div>
      <div class="kpi-sub" id="kpiMatureSub">Intervalo &ge; 21d</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">Tempo M&eacute;dio</div>
      <div class="kpi-value" id="kpiTime">&mdash;</div>
      <div class="kpi-sub" id="kpiTimeSub">Por revis&atilde;o respondida</div>
    </div>
  </section>

  <section class="charts-grid">
    <div class="card">
      <div class="card-head">
        <div class="card-title">Evolu&ccedil;&atilde;o da Taxa de Acerto</div>
        <div class="card-hint" id="accChartHint">&Uacute;ltimos 30 dias</div>
      </div>
      <div class="chart-box" id="accChartBox"></div>
    </div>
    <div class="card">
      <div class="card-head">
        <div class="card-title">Volume de Revis&otilde;es (Acertos x Erros)</div>
        <div class="card-hint" id="volChartHint">0 pontos</div>
      </div>
      <div class="chart-box" id="volChartBox"></div>
    </div>
  </section>

  <section class="card" id="dailyXrayCard">
    <div class="card-head">
      <div>
        <div class="card-title">An&aacute;lise Di&aacute;ria &bull; Raio-X do Dia</div>
        <div class="card-hint" id="xrayDateLabel">&mdash;</div>
      </div>
      <div class="xray-controls">
        <button class="icon-btn" id="dayPrevBtn" title="Dia anterior" aria-label="Dia anterior">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
            <polyline points="15 18 9 12 15 6"/>
          </svg>
        </button>
        <select class="cb-select xray-select" id="daySelect" title="Selecionar data"></select>
        <button class="icon-btn" id="dayNextBtn" title="Pr&oacute;ximo dia" aria-label="Pr&oacute;ximo dia">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
            <polyline points="9 18 15 12 9 6"/>
          </svg>
        </button>
        <button class="seg-btn" id="dayTodayBtn" title="Ir para o dia de hoje">Hoje</button>
      </div>
    </div>

    <div class="xray-kpis">
      <div class="mini-kpi">
        <div class="mini-kpi-label">Revis&otilde;es no dia</div>
        <div class="mini-kpi-val" id="xrayRevs">0</div>
        <div class="mini-kpi-sub" id="xrayRevsSub">&mdash;</div>
      </div>
      <div class="mini-kpi">
        <div class="mini-kpi-label">Acerto do dia</div>
        <div class="mini-kpi-val" id="xrayAcc">&mdash;</div>
        <div class="mini-kpi-sub" id="xrayAccSub">&mdash;</div>
      </div>
      <div class="mini-kpi">
        <div class="mini-kpi-label">Tempo focado</div>
        <div class="mini-kpi-val" id="xrayTime">0s</div>
        <div class="mini-kpi-sub" id="xrayTimeSub">&mdash;</div>
      </div>
      <div class="mini-kpi">
        <div class="mini-kpi-label">Foco principal</div>
        <div class="mini-kpi-val" id="xrayFocus" style="font-size:14.5px;line-height:1.35;">&mdash;</div>
        <div class="mini-kpi-sub" id="xrayFocusSub">&mdash;</div>
      </div>
    </div>

    <div class="xray-subcard">
      <div class="card-head">
        <div class="xray-subcard-title">Ritmo por Hora (00h &ndash; 23h)</div>
        <div class="card-hint">Passe o mouse para detalhes &bull; Verde: acertos / Vermelho: erros</div>
      </div>
      <div id="xrayHourChart"></div>
    </div>

    <div class="xray-split">
      <div class="xray-subcard">
        <div class="card-head">
          <div class="xray-subcard-title">Disciplinas no Dia</div>
          <div class="card-hint">Clique para filtrar</div>
        </div>
        <div class="table-wrap table-wrap-sm">
          <table class="cb-table">
            <thead>
              <tr>
                <th>Disciplina</th>
                <th class="num">Rev.</th>
                <th class="num">Acerto</th>
                <th class="num">Tempo</th>
              </tr>
            </thead>
            <tbody id="xrayDiscBody"></tbody>
          </table>
        </div>
      </div>
      <div class="xray-subcard">
        <div class="card-head">
          <div class="xray-subcard-title">Assuntos Estudados no Dia</div>
          <div class="card-hint">Top assuntos do filtro</div>
        </div>
        <div class="table-wrap table-wrap-sm">
          <table class="cb-table">
            <thead>
              <tr>
                <th>Assunto</th>
                <th class="num">Rev.</th>
                <th class="num">Acerto</th>
                <th class="num">Tempo</th>
              </tr>
            </thead>
            <tbody id="xrayTopicsBody"></tbody>
          </table>
        </div>
      </div>
    </div>
  </section>

  <section class="card">
    <div class="card-head">
      <div class="card-title">Desempenho por Disciplina</div>
      <div class="card-hint" id="discTableHint">Clique em uma disciplina para filtrar gr&aacute;ficos e assuntos</div>
    </div>
    <div class="table-wrap">
      <table class="cb-table">
        <thead>
          <tr>
            <th>Disciplina</th>
            <th class="num">Revis&otilde;es</th>
            <th class="num">Acerto</th>
            <th class="num">Varia&ccedil;&atilde;o</th>
            <th class="num">Cobertura</th>
            <th class="num">Tempo M&eacute;dio</th>
          </tr>
        </thead>
        <tbody id="discTableBody"></tbody>
      </table>
    </div>
  </section>

  <section class="bottom-grid">
    <div class="card">
      <div class="card-head">
        <div class="card-title">Pontos de Aten&ccedil;&atilde;o</div>
        <div class="card-hint">Menor acerto (3+ rev.)</div>
      </div>
      <div class="weak-list" id="weakList"></div>
    </div>

    <div class="card">
      <div class="card-head">
        <div>
          <div class="card-title">Desempenho por Assunto</div>
          <div class="card-hint" id="topicsCountLabel">0 assunto(s)</div>
        </div>
        <input type="search" class="search-input" id="topicSearch" placeholder="Buscar assunto ou disciplina..."/>
      </div>
      <div class="table-wrap">
        <table class="cb-table">
          <thead>
            <tr>
              <th>Assunto</th>
              <th>Disciplina</th>
              <th class="num">Revis&otilde;es</th>
              <th class="num">Acerto</th>
              <th class="num">Varia&ccedil;&atilde;o</th>
              <th class="num">Cobertura</th>
            </tr>
          </thead>
          <tbody id="topicsTableBody"></tbody>
        </table>
      </div>
    </div>
  </section>
</div>

<div class="chart-tooltip" id="chartTooltip"></div>
<script>window.__CEREBRUM_INIT_DATA__ = {payload};</script>
<script>{_JS}</script>"""
    return head_html, body_html
