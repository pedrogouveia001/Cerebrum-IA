"""Interface HTML/CSS/JS do modulo de Simulados com IA e Dashboard (Cerebrum.IA)."""

from __future__ import annotations

import json
from typing import Any


def _safe_json(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


_CSS = r"""
:root {
  --bg-base: #f5f5f7;
  --bg-surface: #ffffff;
  --bg-surface-alt: #f0f1f6;
  --bg-elevated: #e8eaf2;
  --text-primary: #1a1d24;
  --text-secondary: #5a6070;
  --text-tertiary: #848b9c;
  --border-subtle: rgba(15, 23, 42, 0.08);
  --border-medium: rgba(15, 23, 42, 0.15);
  --color-primary: hsl(250, 75%, 56%);
  --color-primary-hover: hsl(250, 75%, 48%);
  --color-primary-soft: hsla(250, 75%, 56%, 0.12);
  --color-primary-border: hsla(250, 75%, 56%, 0.35);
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
  --border-medium: rgba(255, 255, 255, 0.15);
  --color-primary: hsl(250, 82%, 67%);
  --color-primary-hover: hsl(250, 86%, 72%);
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

* { box-sizing: border-box; margin: 0; padding: 0; }

html, body {
  width: 100%;
  min-height: 100%;
  background: var(--bg-base);
  color: var(--text-primary);
  font-family: 'Outfit', 'Segoe UI', system-ui, -apple-system, sans-serif;
  font-size: 13px;
  line-height: 1.48;
  -webkit-font-smoothing: antialiased;
}

::-webkit-scrollbar { width: 8px; height: 8px; }
::-webkit-scrollbar-track { background: transparent; }
::-webkit-scrollbar-thumb { background: var(--border-medium); border-radius: 999px; }

.cb-shell {
  max-width: 1360px;
  margin: 0 auto;
  padding: 16px 20px 30px;
  display: flex;
  flex-direction: column;
  gap: 14px;
}

/* Header + Tabs */
.cb-header {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 13px 18px;
  background: var(--bg-surface);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-card);
  box-shadow: var(--shadow-card);
}

.cb-brand { display: flex; align-items: center; gap: 11px; }

.cb-brand-mark {
  width: 34px; height: 34px; border-radius: 10px;
  background: var(--color-primary-soft);
  border: 1px solid var(--color-primary-border);
  color: var(--color-primary);
  display: inline-flex; align-items: center; justify-content: center;
  flex-shrink: 0;
}

.cb-title { font-size: 16px; font-weight: 700; letter-spacing: -0.02em; }
.cb-title span { color: var(--color-primary); }
.cb-subtitle { font-size: 11.5px; color: var(--text-secondary); margin-top: 1px; }

.nav-tabs {
  display: inline-flex; align-items: center; padding: 3px;
  background: var(--bg-surface-alt); border: 1px solid var(--border-subtle);
  border-radius: 12px; gap: 3px;
}

.tab-btn {
  appearance: none; border: none; background: transparent;
  color: var(--text-secondary); font-family: inherit;
  font-size: 12.5px; font-weight: 600; padding: 6px 14px;
  border-radius: 9px; cursor: pointer;
  display: inline-flex; align-items: center; gap: 6px;
  transition: background 140ms ease, color 140ms ease;
}
.tab-btn:hover { color: var(--text-primary); }
.tab-btn.active { background: var(--color-primary-soft); color: var(--color-primary); }

.cb-controls { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; }

.cb-select, .cb-input {
  background: var(--bg-surface-alt);
  color: var(--text-primary);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-pill);
  padding: 6px 11px;
  font-family: inherit;
  font-size: 12.5px;
  outline: none;
}
.cb-select:focus, .cb-input:focus { border-color: var(--color-primary-border); }

.cb-btn {
  appearance: none;
  border: 1px solid var(--border-subtle);
  background: var(--bg-surface-alt);
  color: var(--text-primary);
  border-radius: var(--radius-pill);
  padding: 7px 13px;
  font-family: inherit;
  font-size: 12.5px;
  font-weight: 600;
  cursor: pointer;
  display: inline-flex; align-items: center; gap: 6px;
  transition: border-color 140ms ease, background 140ms ease;
}
.cb-btn:hover:not(:disabled) { border-color: var(--color-primary-border); background: var(--color-primary-soft); }
.cb-btn:disabled { opacity: 0.45; cursor: default; }

.cb-btn.primary {
  background: var(--color-primary);
  border-color: var(--color-primary);
  color: #ffffff;
}
.cb-btn.primary:hover:not(:disabled) { background: var(--color-primary-hover); }

.cb-btn.danger:hover:not(:disabled) {
  border-color: var(--color-red);
  background: var(--color-red-soft);
  color: var(--color-red);
}

.view-panel { display: none; flex-direction: column; gap: 14px; }
.view-panel.active { display: flex; }

.card {
  background: var(--bg-surface);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-card);
  padding: 16px 18px;
  box-shadow: var(--shadow-card);
  display: flex; flex-direction: column; gap: 12px;
}

.card-head {
  display: flex; align-items: center; justify-content: space-between;
  gap: 10px; flex-wrap: wrap;
}
.card-title { font-size: 14px; font-weight: 650; }
.card-hint { font-size: 11.5px; color: var(--text-tertiary); }

/* Dashboard KPIs & Charts */
.kpi-grid { display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 12px; }
@media (max-width: 1000px) { .kpi-grid { grid-template-columns: repeat(3, minmax(0, 1fr)); } }
@media (max-width: 640px) { .kpi-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); } }

.kpi-card {
  background: var(--bg-surface);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-card);
  padding: 14px 16px;
  box-shadow: var(--shadow-card);
  display: flex; flex-direction: column; gap: 4px;
}
.kpi-label { font-size: 11px; font-weight: 600; text-transform: uppercase; letter-spacing: 0.05em; color: var(--text-secondary); }
.kpi-value-row { display: flex; align-items: baseline; gap: 8px; flex-wrap: wrap; }
.kpi-value { font-size: 24px; font-weight: 700; letter-spacing: -0.02em; }
.kpi-sub { font-size: 11.5px; color: var(--text-tertiary); }

.badge {
  display: inline-flex; align-items: center; padding: 2px 8px; border-radius: 999px;
  font-size: 11px; font-weight: 600;
}
.badge-up { background: var(--color-green-soft); color: var(--color-green); }
.badge-down { background: var(--color-red-soft); color: var(--color-red); }
.badge-flat { background: var(--bg-surface-alt); color: var(--text-secondary); }
.badge-warn { background: var(--color-amber-soft); color: var(--color-amber); }
.badge-primary { background: var(--color-primary-soft); color: var(--color-primary); }

.acc-high { color: var(--color-green); }
.acc-mid { color: var(--color-amber); }
.acc-low { color: var(--color-red); }

.charts-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
@media (max-width: 960px) { .charts-grid { grid-template-columns: 1fr; } }

.chart-svg { width: 100%; height: 205px; display: block; overflow: visible; }
.chart-empty {
  height: 185px; display: flex; align-items: center; justify-content: center;
  color: var(--text-tertiary); font-size: 12.5px;
  border: 1px dashed var(--border-subtle); border-radius: 12px; text-align: center; padding: 16px;
}

.split-2 { display: grid; grid-template-columns: 1fr 1.35fr; gap: 12px; }
@media (max-width: 980px) { .split-2 { grid-template-columns: 1fr; } }

.table-wrap { width: 100%; overflow-x: auto; max-height: 360px; overflow-y: auto; }
table.cb-table { width: 100%; border-collapse: collapse; font-size: 12.5px; }
.cb-table th {
  text-align: left; font-size: 11px; font-weight: 600; text-transform: uppercase;
  letter-spacing: 0.04em; color: var(--text-tertiary); padding: 8px 10px;
  border-bottom: 1px solid var(--border-subtle); position: sticky; top: 0; background: var(--bg-surface);
}
.cb-table th.num, .cb-table td.num { text-align: right; font-variant-numeric: tabular-nums; }
.cb-table td { padding: 8px 10px; border-bottom: 1px solid var(--border-subtle); vertical-align: middle; }
.cb-table tbody tr:hover { background: var(--bg-surface-alt); }

/* Builder */
.builder-grid { display: grid; grid-template-columns: 1.15fr 0.85fr; gap: 14px; }
@media (max-width: 980px) { .builder-grid { grid-template-columns: 1fr; } }

.disc-check-grid {
  display: grid; grid-template-columns: repeat(auto-fill, minmax(230px, 1fr));
  gap: 8px; max-height: 320px; overflow-y: auto; padding-right: 4px;
}

.disc-chip {
  display: flex; align-items: flex-start; gap: 8px;
  padding: 8px 10px; border-radius: 10px;
  background: var(--bg-surface-alt); border: 1px solid var(--border-subtle);
  cursor: pointer; transition: border-color 120ms ease, background 120ms ease;
}
.disc-chip:hover { border-color: var(--color-primary-border); }
.disc-chip input { margin-top: 2px; accent-color: var(--color-primary); }
.disc-chip-name { font-weight: 600; font-size: 12.5px; }
.disc-chip-meta { font-size: 11px; color: var(--text-tertiary); }

.form-row { display: flex; flex-direction: column; gap: 5px; }
.form-label { font-size: 11.5px; font-weight: 600; color: var(--text-secondary); }
.seg {
  display: inline-flex; flex-wrap: wrap; gap: 4px; padding: 3px;
  background: var(--bg-surface-alt); border: 1px solid var(--border-subtle); border-radius: 10px;
}
.seg-btn {
  appearance: none; border: none; background: transparent; color: var(--text-secondary);
  font-family: inherit; font-size: 12px; font-weight: 500; padding: 6px 11px;
  border-radius: 7px; cursor: pointer;
}
.seg-btn.active { background: var(--color-primary-soft); color: var(--color-primary); font-weight: 600; }

.progress-box {
  display: none; flex-direction: column; gap: 10px; padding: 14px 16px;
  border-radius: 14px; background: var(--bg-surface-alt); border: 1px solid var(--color-primary-border);
}
.progress-box.visible { display: flex; }
.progress-track { width: 100%; height: 8px; border-radius: 999px; background: var(--bg-elevated); overflow: hidden; }
.progress-fill { height: 100%; width: 0%; background: var(--color-primary); transition: width 220ms ease; }

/* Exam runner */
.exam-top {
  display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between;
  gap: 10px; padding: 12px 16px;
  background: var(--bg-surface); border: 1px solid var(--border-subtle); border-radius: var(--radius-card);
}
.exam-timer {
  font-variant-numeric: tabular-nums; font-size: 16px; font-weight: 700;
  padding: 4px 12px; border-radius: 10px; background: var(--bg-surface-alt);
  border: 1px solid var(--border-subtle);
}

.exam-layout { display: grid; grid-template-columns: 1fr 270px; gap: 14px; align-items: start; }
@media (max-width: 960px) { .exam-layout { grid-template-columns: 1fr; } }

.q-nav-grid {
  display: grid; grid-template-columns: repeat(5, 1fr); gap: 6px;
}
.q-num-btn {
  appearance: none; height: 34px; border-radius: 9px;
  border: 1px solid var(--border-subtle); background: var(--bg-surface-alt);
  color: var(--text-secondary); font-family: inherit; font-size: 12px; font-weight: 600;
  cursor: pointer; position: relative;
}
.q-num-btn.current { border-color: var(--color-primary); box-shadow: 0 0 0 2px var(--color-primary-soft); color: var(--text-primary); }
.q-num-btn.answered { background: var(--color-primary-soft); color: var(--color-primary); border-color: var(--color-primary-border); }
.q-num-btn.flagged::after {
  content: ""; position: absolute; top: 3px; right: 3px; width: 6px; height: 6px;
  border-radius: 999px; background: var(--color-amber);
}
.q-num-btn.res-ok { background: var(--color-green-soft); color: var(--color-green); border-color: rgba(34, 197, 94, 0.45); }
.q-num-btn.res-bad { background: var(--color-red-soft); color: var(--color-red); border-color: rgba(244, 63, 94, 0.45); }
.q-num-btn.res-blank { background: var(--bg-surface-alt); color: var(--text-tertiary); }

.q-stem {
  font-size: 14.5px; line-height: 1.65; color: var(--text-primary);
  padding: 4px 0 6px; word-break: break-word;
}

.opt-list { display: flex; flex-direction: column; gap: 8px; }
.opt-row {
  display: flex; align-items: flex-start; gap: 11px; padding: 11px 14px;
  border-radius: 12px; border: 1px solid var(--border-subtle); background: var(--bg-surface-alt);
  cursor: pointer; text-align: left; font-family: inherit; color: var(--text-primary); width: 100%;
  transition: border-color 130ms ease, background 130ms ease;
}
.opt-row:hover { border-color: var(--color-primary-border); }
.opt-row.selected { border-color: var(--color-primary); background: var(--color-primary-soft); }
.opt-row.res-right { border-color: var(--color-green); background: var(--color-green-soft); }
.opt-row.res-wrong { border-color: var(--color-red); background: var(--color-red-soft); }

.opt-badge {
  width: 26px; height: 26px; min-width: 26px; border-radius: 8px;
  background: var(--bg-surface); border: 1px solid var(--border-subtle);
  display: inline-flex; align-items: center; justify-content: center;
  font-weight: 700; font-size: 13px; color: var(--color-primary);
}
.opt-row.selected .opt-badge { background: var(--color-primary); color: #ffffff; border-color: var(--color-primary); }
.opt-row.res-right .opt-badge { background: var(--color-green); color: #ffffff; border-color: var(--color-green); }
.opt-row.res-wrong .opt-badge { background: var(--color-red); color: #ffffff; border-color: var(--color-red); }
.opt-txt { flex: 1; font-size: 13.5px; line-height: 1.55; word-break: break-word; }

.review-box {
  margin-top: 8px; padding: 12px 14px; border-radius: 12px;
  background: var(--bg-surface-alt); border-left: 3px solid var(--color-primary);
  display: flex; flex-direction: column; gap: 8px;
}

.result-banner {
  background: var(--bg-surface); border: 1px solid var(--color-primary-border);
  border-radius: var(--radius-card); padding: 16px 18px;
  display: flex; flex-direction: column; gap: 12px;
}

.chart-tooltip {
  position: fixed; pointer-events: none; z-index: 9999; padding: 7px 10px;
  border-radius: 9px; background: var(--bg-elevated); border: 1px solid var(--border-medium);
  color: var(--text-primary); font-size: 11.5px; box-shadow: 0 8px 24px rgba(0, 0, 0, 0.35);
  white-space: nowrap; opacity: 0; transition: opacity 100ms ease;
}

/* Offline LaTeX */
.math-block {
  margin: 8px 0; padding: 9px 12px; border-radius: 10px;
  background: var(--bg-surface-alt); border: 1px solid var(--border-subtle);
  text-align: center; font-family: "Cambria Math", "STIX Two Math", "Times New Roman", serif;
  font-size: 15px; overflow-x: auto;
}
.math-inline { font-family: "Cambria Math", "STIX Two Math", "Times New Roman", serif; font-size: 1.04em; padding: 0 2px; }
.m-frac { display: inline-flex; flex-direction: column; align-items: center; vertical-align: middle; margin: 0 2px; font-size: 0.88em; line-height: 1.15; }
.m-num { border-bottom: 1px solid currentColor; padding: 0 3px 1px; }
.m-den { padding: 1px 3px 0; }
.m-sqrt { display: inline-flex; align-items: baseline; }
.m-sqrt-body { border-top: 1px solid currentColor; padding: 0 3px; margin-left: 1px; }
.m-sup, .m-sub { font-size: 0.74em; line-height: 0; }
"""


_JS = r"""
(function() {
  const INIT = window.__CEREBRUM_SIM_INIT__ || {};
  let CATALOG = INIT.catalog || { decks: [], disciplines: [] };
  let DASH = INIT.dashboard || {};
  let MODELS = INIT.models || [];
  let DEFAULT_MODEL = INIT.default_model || "";

  const state = {
    tab: "dashboard",
    bancaFilter: "ALL",
    discFilter: "ALL",
    buildDeck: "ALL",
    selectedDiscs: {},
    buildBanca: "Cesgranrio",
    buildMode: "ia",
    buildFocus: "geral",
    buildQty: 10,
    buildModel: DEFAULT_MODEL,
    buildLimitMin: 0,
    generating: false,
    exam: null,
    qIdx: 0,
    timerSec: 0,
    timerPaused: false,
    qStartSec: 0,
    timerHandle: null,
    examError: "",
  };

  const tooltip = document.getElementById("chartTooltip");
  const dashBancaSel = document.getElementById("dashBancaFilter");
  const dashDiscSel = document.getElementById("dashDiscFilter");
  const buildDeckSel = document.getElementById("buildDeck");
  const buildModelSel = document.getElementById("buildModel");

  function sendCmd(payload) {
    if (typeof pycmd === "function") pycmd("sim|" + JSON.stringify(payload));
  }

  function esc(s) {
    return String(s == null ? "" : s)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;")
      .replace(/>/g, "&gt;").replace(/"/g, "&quot;").replace(/'/g, "&#39;");
  }

  function fmtNum(n) { return (n == null || isNaN(n)) ? "\u2014" : Number(n).toLocaleString("pt-BR"); }
  function fmtPct(v) { return (v == null || isNaN(v)) ? "\u2014" : Number(v).toFixed(1).replace(".", ",") + "%"; }
  function fmtSec(v) { return (v == null || isNaN(v)) ? "\u2014" : Number(v).toFixed(1).replace(".", ",") + "s"; }
  function fmtClock(sec) {
    const s = Math.max(0, Math.floor(sec || 0));
    const h = Math.floor(s / 3600);
    const m = Math.floor((s % 3600) / 60);
    const rem = s % 60;
    const mm = (m < 10 ? "0" : "") + m;
    const ss = (rem < 10 ? "0" : "") + rem;
    return h > 0 ? (h + ":" + mm + ":" + ss) : (mm + ":" + ss);
  }
  function accClass(v) { return v == null ? "" : (v >= 80 ? "acc-high" : (v >= 65 ? "acc-mid" : "acc-low")); }
  function deltaBadge(d) {
    if (d == null) return '<span class="badge badge-flat">\u2014</span>';
    const txt = (d > 0 ? "+" : "") + Number(d).toFixed(1).replace(".", ",") + " pp";
    if (d >= 1) return '<span class="badge badge-up">' + txt + "</span>";
    if (d <= -1) return '<span class="badge badge-down">' + txt + "</span>";
    return '<span class="badge badge-flat">' + txt + "</span>";
  }

  // ---- Offline LaTeX + Markdown ----
  const SYMS = {
    neq: "\u2260", leq: "\u2264", le: "\u2264", geq: "\u2265", ge: "\u2265",
    times: "\u00d7", cdot: "\u00b7", div: "\u00f7", pm: "\u00b1", approx: "\u2248",
    equiv: "\u2261", infty: "\u221e", Rightarrow: "\u21d2", Leftarrow: "\u21d0",
    Leftrightarrow: "\u21d4", to: "\u2192", rightarrow: "\u2192", leftarrow: "\u2190",
    "in": "\u2208", notin: "\u2209", subset: "\u2282", cup: "\u222a", cap: "\u2229",
    sum: "\u2211", prod: "\u220f", "int": "\u222b", ldots: "\u2026", cdots: "\u22ef",
    alpha: "\u03b1", beta: "\u03b2", gamma: "\u03b3", delta: "\u03b4", theta: "\u03b8",
    lambda: "\u03bb", mu: "\u03bc", pi: "\u03c0", sigma: "\u03c3", Delta: "\u0394", Sigma: "\u03a3"
  };

  function skipWs(s, pos) { while (pos < s.length && /\s/.test(s[pos])) pos++; return pos; }
  function readArg(s, pos) {
    pos = skipWs(s, pos);
    if (pos >= s.length) return { val: "", next: pos };
    if (s[pos] === "{") {
      let depth = 0, start = pos + 1;
      for (let i = pos; i < s.length; i++) {
        if (s[i] === "\\") { i++; continue; }
        if (s[i] === "{") depth++;
        else if (s[i] === "}") { depth--; if (depth === 0) return { val: s.slice(start, i), next: i + 1 }; }
      }
      return { val: s.slice(start), next: s.length };
    }
    if (s[pos] === "\\") {
      const m = s.slice(pos).match(/^\\[A-Za-z]+/);
      if (m) return { val: m[0], next: pos + m[0].length };
    }
    return { val: s[pos], next: pos + 1 };
  }

  function texToHtml(expr) {
    const s = String(expr || "");
    let out = "", i = 0;
    while (i < s.length) {
      const ch = s[i];
      if (ch === "{") { const r = readArg(s, i); out += texToHtml(r.val); i = r.next; continue; }
      if (ch === "^" || ch === "_") {
        const tag = ch === "^" ? "sup" : "sub", cls = ch === "^" ? "m-sup" : "m-sub";
        const arg = readArg(s, i + 1);
        out += "<" + tag + ' class="' + cls + '">' + texToHtml(arg.val) + "</" + tag + ">";
        i = arg.next; continue;
      }
      if (ch === "\\") {
        if (i + 1 < s.length) {
          const nxt = s[i + 1];
          if (nxt === "\\") { out += "<br>"; i += 2; continue; }
          if (",;:!".indexOf(nxt) !== -1) { out += nxt === "!" ? "" : " "; i += 2; continue; }
          if ("%{$_&#}".indexOf(nxt) !== -1) { out += esc(nxt); i += 2; continue; }
        }
        const mCmd = s.slice(i).match(/^\\([A-Za-z]+)/);
        if (mCmd) {
          const cmd = mCmd[1]; i += mCmd[0].length;
          if (cmd === "frac" || cmd === "dfrac" || cmd === "tfrac") {
            const a = readArg(s, i), b = readArg(s, a.next);
            out += '<span class="m-frac"><span class="m-num">' + texToHtml(a.val) + '</span><span class="m-den">' + texToHtml(b.val) + "</span></span>";
            i = b.next; continue;
          }
          if (cmd === "sqrt") {
            let pos = skipWs(s, i), idxH = "";
            if (s[pos] === "[") {
              const cl = s.indexOf("]", pos + 1);
              if (cl !== -1) { idxH = '<sup class="m-sup">' + texToHtml(s.slice(pos + 1, cl)) + "</sup>"; pos = cl + 1; }
            }
            const body = readArg(s, pos);
            out += '<span class="m-sqrt">' + idxH + "\u221a" + '<span class="m-sqrt-body">' + texToHtml(body.val) + "</span></span>";
            i = body.next; continue;
          }
          if (cmd === "text" || cmd === "mathrm" || cmd === "textrm") {
            const b = readArg(s, i); out += esc(b.val); i = b.next; continue;
          }
          if (cmd === "mathbf" || cmd === "textbf") {
            const b = readArg(s, i); out += "<b>" + texToHtml(b.val) + "</b>"; i = b.next; continue;
          }
          if (cmd === "left" || cmd === "right" || cmd === "displaystyle") continue;
          if (Object.prototype.hasOwnProperty.call(SYMS, cmd)) { out += SYMS[cmd]; continue; }
          out += esc(cmd); continue;
        }
      }
      out += esc(ch); i++;
    }
    return out;
  }

  function looksLikeCurrency(inner) {
    const s = String(inner || "").trim();
    if (!s) return true;
    const hasMath = /[\\^_={}+<>\/]/.test(s);
    if (!hasMath && /^\d/.test(s)) return true;
    if (!hasMath && s.split(/\s+/).length >= 4) return true;
    return false;
  }

  function renderRich(raw) {
    let src = String(raw || "");
    const mathSlots = [];
    function stash(expr, isBlock) {
      const idx = mathSlots.length;
      const body = texToHtml(String(expr || "").trim());
      mathSlots.push(isBlock ? '<div class="math-block">' + body + "</div>" : '<span class="math-inline">' + body + "</span>");
      return "@@M" + idx + "@@";
    }
    src = src.replace(/\$\$([\s\S]+?)\$\$/g, function(m, e) { return e.trim() ? stash(e, true) : m; });
    src = src.replace(/\\\[([\s\S]+?)\\\]/g, function(m, e) { return e.trim() ? stash(e, true) : m; });
    src = src.replace(/\\\(([^)\n]+?)\\\)/g, function(m, e) { return e.trim() ? stash(e, false) : m; });
    src = src.replace(/(?<![A-Za-z0-9\\$R])\$(?!\s)([^$\n]+?)(?<!\s)\$(?!\d)/g, function(m, e) { return looksLikeCurrency(e) ? m : stash(e, false); });

    let out = esc(src)
      .replace(/`([^`]+)`/g, "<code>$1</code>")
      .replace(/\*\*(.+?)\*\*/g, "<b>$1</b>")
      .replace(/(^|[^*])\*([^*]+)\*(?=[^*]|$)/g, "$1<i>$2</i>")
      .replace(/\r?\n/g, "<br>");
    out = out.replace(/@@M(\d+)@@/g, function(_, idx) { return mathSlots[Number(idx)] || ""; });
    return out;
  }

  function showTip(evt, htmlTxt) {
    tooltip.innerHTML = htmlTxt;
    tooltip.style.opacity = "1";
    tooltip.style.left = Math.min(window.innerWidth - 260, evt.clientX + 12) + "px";
    tooltip.style.top = Math.max(10, evt.clientY - 46) + "px";
  }
  function hideTip() { tooltip.style.opacity = "0"; }

  function setTab(tabName) {
    state.tab = tabName;
    document.querySelectorAll(".tab-btn").forEach(function(b) {
      b.classList.toggle("active", b.getAttribute("data-tab") === tabName);
    });
    document.getElementById("tabDashboard").classList.toggle("active", tabName === "dashboard");
    document.getElementById("tabBuilder").classList.toggle("active", tabName === "builder");
    document.getElementById("tabExam").classList.toggle("active", tabName === "exam");
    document.getElementById("dashControls").style.display = (tabName === "dashboard") ? "flex" : "none";
  }

  // ---- Dashboard ----
  function renderDashFilters() {
    const bancas = DASH.available_bancas || [];
    dashBancaSel.innerHTML = '<option value="ALL">Todas as bancas</option>';
    bancas.forEach(function(b) {
      const o = document.createElement("option");
      o.value = b; o.textContent = b;
      dashBancaSel.appendChild(o);
    });
    dashBancaSel.value = bancas.indexOf(state.bancaFilter) !== -1 ? state.bancaFilter : "ALL";

    const discs = DASH.available_disciplines || [];
    dashDiscSel.innerHTML = '<option value="ALL">Todas as disciplinas</option>';
    discs.forEach(function(d) {
      const o = document.createElement("option");
      o.value = d.key; o.textContent = d.label;
      dashDiscSel.appendChild(o);
    });
    const hasD = discs.some(function(d) { return d.key === state.discFilter; });
    dashDiscSel.value = hasD ? state.discFilter : "ALL";
  }

  function renderDashboard() {
    renderDashFilters();
    const s = DASH.summary || {};
    document.getElementById("kpiSimCount").textContent = fmtNum(s.completed_count || 0);
    document.getElementById("kpiSimSub").textContent = fmtNum(s.total_simulados || 0) + " gerado(s) no total";

    const avgEl = document.getElementById("kpiAvgAcc");
    avgEl.textContent = fmtPct(s.avg_accuracy);
    avgEl.className = "kpi-value " + accClass(s.avg_accuracy);
    document.getElementById("kpiDelta").innerHTML = deltaBadge(s.delta_last_pp);
    document.getElementById("kpiBestSub").textContent = s.best_accuracy != null ? ("Melhor nota: " + fmtPct(s.best_accuracy)) : "Complete 1 simulado";

    document.getElementById("kpiNetPct").textContent = fmtPct(s.avg_net_pct);
    document.getElementById("kpiTotalQ").textContent = fmtNum(s.total_questions || 0);
    document.getElementById("kpiTotalQSub").textContent =
      fmtNum(s.correct_count || 0) + " certas \u2022 " + fmtNum(s.wrong_count || 0) + " erradas";
    document.getElementById("kpiAvgTime").textContent = fmtSec(s.avg_time_per_q);

    // Chart 1: Timeline
    const tl = DASH.timeline || [];
    const tlHost = document.getElementById("simEvoBox");
    if (!tl.length) {
      tlHost.innerHTML = '<div class="chart-empty">Complete seu primeiro simulado para acompanhar a evolu\u00e7\u00e3o de nota e acerto.</div>';
    } else {
      const W = 560, H = 205, pL = 38, pR = 14, pT = 14, pB = 26, pw = W - pL - pR, ph = H - pT - pB;
      const xAt = function(i) { return tl.length === 1 ? (pL + pw / 2) : (pL + (i / (tl.length - 1)) * pw); };
      const yAt = function(v) { return pT + ph - (Math.max(0, Math.min(100, v)) / 100) * ph; };
      let svg = '<svg class="chart-svg" viewBox="0 0 ' + W + " " + H + '" preserveAspectRatio="none">';
      [0, 25, 50, 75, 100].forEach(function(tk) {
        const y = yAt(tk);
        svg += '<line x1="' + pL + '" y1="' + y.toFixed(1) + '" x2="' + (W - pR) + '" y2="' + y.toFixed(1) + '" stroke="var(--border-subtle)" stroke-width="1"/>';
        svg += '<text x="' + (pL - 8) + '" y="' + (y + 4).toFixed(1) + '" text-anchor="end" fill="var(--text-tertiary)" font-size="10">' + tk + "%</text>";
      });
      const pts = tl.map(function(item, i) { return { x: xAt(i), y: yAt(item.accuracy), item: item }; });
      if (pts.length > 1) {
        const dPath = pts.map(function(p, i) { return (i === 0 ? "M" : "L") + p.x.toFixed(1) + "," + p.y.toFixed(1); }).join(" ");
        svg += '<path d="' + dPath + '" fill="none" stroke="var(--color-primary)" stroke-width="2.4" stroke-linecap="round"/>';
      }
      pts.forEach(function(p, i) {
        svg += '<circle class="sim-dot" data-id="' + p.item.id + '" data-idx="' + i + '" cx="' + p.x.toFixed(1) + '" cy="' + p.y.toFixed(1)
          + '" r="5" fill="var(--bg-surface)" stroke="var(--color-primary)" stroke-width="2.5" style="cursor:pointer;"/>';
        if (i === 0 || i === pts.length - 1 || pts.length <= 6) {
          svg += '<text x="' + p.x.toFixed(1) + '" y="' + (H - 6) + '" text-anchor="middle" fill="var(--text-tertiary)" font-size="10">#' + (i + 1) + "</text>";
        }
      });
      svg += "</svg>";
      tlHost.innerHTML = svg;
      tlHost.querySelectorAll(".sim-dot").forEach(function(el) {
        const item = tl[Number(el.getAttribute("data-idx"))];
        el.addEventListener("mousemove", function(ev) {
          showTip(ev, "<strong>" + esc(item.title) + " (" + esc(item.banca) + ")</strong><div>Acerto: " + fmtPct(item.accuracy) + " | L\u00edquida: " + fmtPct(item.net_pct) + "</div>");
        });
        el.addEventListener("mouseleave", hideTip);
        el.addEventListener("click", function() { sendCmd({ action: "open_simulado", simuladoId: item.id }); });
      });
    }

    // Chart 2: Disciplines horizontal bars SVG / HTML
    const discs = (DASH.by_discipline || []).slice(0, 8);
    const dHost = document.getElementById("simDiscChart");
    if (!discs.length) {
      dHost.innerHTML = '<div class="chart-empty">Nenhuma disciplina avaliada nos simulados ainda.</div>';
    } else {
      dHost.innerHTML = discs.map(function(d) {
        const w = d.accuracy != null ? Math.max(2, Math.min(100, d.accuracy)) : 0;
        const col = d.accuracy >= 80 ? "var(--color-green)" : (d.accuracy >= 65 ? "var(--color-amber)" : "var(--color-red)");
        return '<div style="display:flex;flex-direction:column;gap:4px;margin-bottom:8px;">'
          + '<div style="display:flex;justify-content:space-between;font-size:12px;">'
          + '<span style="font-weight:600;">' + esc(d.label) + '</span>'
          + '<span class="' + accClass(d.accuracy) + '" style="font-weight:700;">' + fmtPct(d.accuracy) + " (" + fmtNum(d.correct) + "/" + fmtNum(d.questions) + ")</span>"
          + "</div>"
          + '<div style="height:7px;border-radius:999px;background:var(--bg-elevated);overflow:hidden;">'
          + '<div style="height:100%;width:' + w + "%;background:" + col + ';border-radius:999px;"></div></div></div>';
      }).join("");
    }

    // Bancas + Weak topics
    const bBody = document.getElementById("bancaTableBody");
    const byBanca = DASH.by_banca || [];
    bBody.innerHTML = byBanca.length
      ? byBanca.map(function(b) {
          return "<tr><td><strong>" + esc(b.banca) + "</strong></td><td class='num'>" + fmtNum(b.simulados)
            + "</td><td class='num'>" + fmtNum(b.questions)
            + "</td><td class='num'><strong class='" + accClass(b.accuracy) + "'>" + fmtPct(b.accuracy) + "</strong></td>"
            + "<td class='num'>" + fmtPct(b.net_pct) + "</td></tr>";
        }).join("")
      : '<tr><td colspan="5" class="card-hint">Sem simulados finalizados.</td></tr>';

    const wHost = document.getElementById("simWeakBody");
    const weak = DASH.weak_topics || [];
    wHost.innerHTML = weak.length
      ? weak.map(function(t) {
          return "<tr><td><strong>" + esc(t.topic) + '</strong><div class="card-hint">' + esc(t.discipline) + "</div></td>"
            + "<td class='num'>" + fmtNum(t.correct) + "/" + fmtNum(t.questions) + "</td>"
            + "<td class='num'><strong class='" + accClass(t.accuracy) + "'>" + fmtPct(t.accuracy) + "</strong></td></tr>";
        }).join("")
      : '<tr><td colspan="3" class="card-hint">Sem dados suficientes.</td></tr>';

    // History table
    const hBody = document.getElementById("historyBody");
    const hist = DASH.history || [];
    hBody.innerHTML = hist.length
      ? hist.map(function(h) {
          const stBadge = h.status === "completed"
            ? '<span class="badge badge-up">Conclu\u00eddo</span>'
            : '<span class="badge badge-warn">Em andamento</span>';
          const actLbl = h.status === "completed" ? "Revisar" : "Continuar";
          return "<tr>"
            + "<td><strong>" + esc(h.title) + '</strong><div class="card-hint">' + esc(String(h.created_at || "").slice(0, 16).replace("T", " ")) + "</div></td>"
            + "<td>" + esc(h.banca) + "</td>"
            + "<td>" + stBadge + "</td>"
            + "<td class='num'>" + fmtNum(h.total_questions) + "</td>"
            + "<td class='num'><strong class='" + accClass(h.accuracy) + "'>" + (h.status === "completed" ? fmtPct(h.accuracy) : "\u2014") + "</strong></td>"
            + "<td class='num'>" + (h.status === "completed" ? fmtClock(h.elapsed_sec) : "\u2014") + "</td>"
            + "<td class='num' style='white-space:nowrap;'>"
            +   '<button type="button" class="cb-btn" data-open-sim="' + h.id + '">' + actLbl + "</button> "
            +   '<button type="button" class="cb-btn danger" data-del-sim="' + h.id + '">Excluir</button>'
            + "</td></tr>";
        }).join("")
      : '<tr><td colspan="7" class="card-hint">Nenhum simulado criado ainda. Clique em "+ Novo Simulado" para come\u00e7ar.</td></tr>';

    hBody.querySelectorAll("[data-open-sim]").forEach(function(btn) {
      btn.addEventListener("click", function() { sendCmd({ action: "open_simulado", simuladoId: Number(btn.getAttribute("data-open-sim")) }); });
    });
    hBody.querySelectorAll("[data-del-sim]").forEach(function(btn) {
      btn.addEventListener("click", function() { sendCmd({ action: "delete_simulado", simuladoId: Number(btn.getAttribute("data-del-sim")) }); });
    });
  }

  // ---- Builder ----
  function renderCatalog() {
    const decks = CATALOG.decks || [];
    buildDeckSel.innerHTML = '<option value="ALL">Todos os baralhos</option>';
    decks.forEach(function(d) {
      const o = document.createElement("option");
      o.value = d.key; o.textContent = d.label + " (" + fmtNum(d.total_cards) + " cards)";
      buildDeckSel.appendChild(o);
    });
    buildDeckSel.value = state.buildDeck;

    buildModelSel.innerHTML = "";
    MODELS.forEach(function(pair) {
      const o = document.createElement("option");
      o.value = pair[0]; o.textContent = pair[1];
      buildModelSel.appendChild(o);
    });
    buildModelSel.value = state.buildModel || DEFAULT_MODEL;
    renderDiscChecklist();
  }

  function filteredCatalogDiscs() {
    return (CATALOG.disciplines || []).filter(function(d) {
      return state.buildDeck === "ALL" || d.deck === state.buildDeck;
    });
  }

  function renderDiscChecklist() {
    const list = filteredCatalogDiscs();
    if (!Object.keys(state.selectedDiscs).length && list.length) {
      list.slice(0, 4).forEach(function(d) { state.selectedDiscs[d.key] = true; });
    }
    const host = document.getElementById("discChecklist");
    host.innerHTML = list.map(function(d) {
      const chk = state.selectedDiscs[d.key] ? " checked" : "";
      const accTxt = d.accuracy != null ? (" \u2022 " + fmtPct(d.accuracy)) : "";
      return '<label class="disc-chip"><input type="checkbox" value="' + esc(d.key) + '"' + chk + ">"
        + '<div><div class="disc-chip-name">' + esc(d.label) + "</div>"
        + '<div class="disc-chip-meta">' + esc(d.deck) + " \u2022 " + fmtNum(d.total_cards) + " cards" + accTxt + "</div></div></label>";
    }).join("");
    host.querySelectorAll('input[type="checkbox"]').forEach(function(cb) {
      cb.addEventListener("change", function() {
        if (cb.checked) state.selectedDiscs[cb.value] = true;
        else delete state.selectedDiscs[cb.value];
      });
    });
  }

  // ---- Exam Runner ----
  function stopTimer() {
    if (state.timerHandle) { clearInterval(state.timerHandle); state.timerHandle = null; }
  }

  function startTimer() {
    stopTimer();
    if (!state.exam || state.exam.status === "completed") return;
    state.timerHandle = setInterval(function() {
      if (!state.timerPaused && state.exam && state.exam.status !== "completed") {
        state.timerSec += 1;
        updateTimerLabel();
      }
    }, 1000);
  }

  function updateTimerLabel() {
    const el = document.getElementById("examTimer");
    if (!el || !state.exam) return;
    const lim = Number(state.exam.time_limit_sec || 0);
    el.textContent = lim > 0
      ? (fmtClock(state.timerSec) + " / " + fmtClock(lim))
      : fmtClock(state.timerSec);
  }

  function commitQuestionTime() {
    if (!state.exam || state.exam.status === "completed") return;
    const q = (state.exam.questions || [])[state.qIdx];
    if (!q) return;
    const delta = Math.max(0, state.timerSec - state.qStartSec);
    q.time_spent_sec = (q.time_spent_sec || 0) + delta;
    state.qStartSec = state.timerSec;
  }

  function renderExam() {
    const emptyEl = document.getElementById("examEmpty");
    const contentEl = document.getElementById("examContent");
    if (!state.exam) {
      emptyEl.style.display = "flex";
      contentEl.style.display = "none";
      stopTimer();
      return;
    }
    emptyEl.style.display = "none";
    contentEl.style.display = "flex";

    const ex = state.exam;
    const qs = ex.questions || [];
    const done = ex.status === "completed";
    document.getElementById("examTitle").textContent = ex.title;
    document.getElementById("examBancaBadge").textContent = ex.banca;
    const answeredCnt = qs.filter(function(q) { return !!q.user_answer; }).length;
    document.getElementById("examCounter").textContent = fmtNum(answeredCnt) + "/" + fmtNum(qs.length) + " respondidas";

    document.getElementById("btnPauseTimer").style.display = done ? "none" : "inline-flex";
    document.getElementById("btnFinishExam").style.display = done ? "none" : "inline-flex";
    document.getElementById("btnPauseTimer").textContent = state.timerPaused ? "Retomar" : "Pausar";
    updateTimerLabel();

    // Result Banner
    const resBanner = document.getElementById("examResultBanner");
    if (done) {
      resBanner.style.display = "flex";
      const netTxt = ex.banca === "Cebraspe"
        ? ("Nota L\u00edquida: <b>" + Number(ex.net_score || 0).toFixed(1) + "</b> (" + fmtPct(ex.net_pct) + ")")
        : ("Pontua\u00e7\u00e3o: <b>" + fmtNum(ex.correct_count) + "/" + fmtNum(ex.total_questions) + "</b>");
      document.getElementById("resSummaryRow").innerHTML =
        '<div style="display:flex;flex-wrap:wrap;gap:14px;align-items:center;justify-content:space-between;">'
        + '<div style="display:flex;flex-wrap:wrap;gap:16px;align-items:baseline;">'
        + '<span style="font-size:22px;font-weight:700;" class="' + accClass(ex.accuracy) + '">' + fmtPct(ex.accuracy) + "</span>"
        + "<span>" + netTxt + "</span>"
        + '<span class="badge badge-up">' + fmtNum(ex.correct_count) + " certas</span>"
        + '<span class="badge badge-down">' + fmtNum(ex.wrong_count) + " erradas</span>"
        + '<span class="badge badge-flat">' + fmtNum(ex.blank_count) + " em branco</span>"
        + '<span class="card-hint">Tempo: ' + fmtClock(ex.elapsed_sec) + "</span>"
        + "</div>"
        + '<button type="button" class="cb-btn primary" id="btnSendWrongAnki">Enviar erradas para o Anki</button>'
        + "</div>";
      document.getElementById("btnSendWrongAnki").addEventListener("click", function() {
        sendCmd({ action: "save_wrong_anki", simuladoId: ex.id });
      });
    } else {
      resBanner.style.display = "none";
    }

    // Navigator
    const navGrid = document.getElementById("qNavGrid");
    navGrid.innerHTML = qs.map(function(q, i) {
      let cls = "q-num-btn";
      if (i === state.qIdx) cls += " current";
      if (done) {
        if (q.is_correct === 1) cls += " res-ok";
        else if (q.is_correct === 0) cls += " res-bad";
        else cls += " res-blank";
      } else if (q.user_answer) {
        cls += " answered";
      }
      if (q.flagged) cls += " flagged";
      return '<button type="button" class="' + cls + '" data-qidx="' + i + '">' + (i + 1) + "</button>";
    }).join("");
    navGrid.querySelectorAll("[data-qidx]").forEach(function(b) {
      b.addEventListener("click", function() {
        commitQuestionTime();
        state.qIdx = Number(b.getAttribute("data-qidx"));
        renderExam();
      });
    });

    // Current question card
    const q = qs[state.qIdx];
    if (!q) return;
    document.getElementById("qHeaderMeta").innerHTML =
      "<strong>Quest\u00e3o " + (state.qIdx + 1) + " de " + qs.length + "</strong>"
      + '<span class="badge badge-primary">' + esc(q.discipline_label) + "</span>"
      + '<span class="badge badge-flat">' + esc(q.topic_label || "Geral") + "</span>"
      + '<span class="card-hint">' + (q.origin === "anki" ? "Banco do Anki" : "In\u00e9dita IA + RAG") + "</span>";

    const flagBtn = document.getElementById("btnFlagQ");
    flagBtn.textContent = q.flagged ? "Marcada" : "Revisar depois";
    flagBtn.classList.toggle("badge-warn", !!q.flagged);

    document.getElementById("qStem").innerHTML = renderRich(q.stem);

    const optKeys = q.question_style === "ce" ? ["C", "E"] : (q.question_style === "mc4" ? ["A", "B", "C", "D"] : ["A", "B", "C", "D", "E"]);
    const optsHost = document.getElementById("qOptions");
    optsHost.innerHTML = optKeys.filter(function(k) { return q.options && q.options[k]; }).map(function(k) {
      const sel = q.user_answer === k;
      let cls = "opt-row";
      if (done) {
        if (k === q.correct_option) cls += " res-right";
        else if (sel && k !== q.correct_option) cls += " res-wrong";
      } else if (sel) {
        cls += " selected";
      }
      return '<button type="button" class="' + cls + '" data-opt="' + k + '">'
        + '<span class="opt-badge">' + k + "</span>"
        + '<span class="opt-txt">' + renderRich(q.options[k]) + "</span></button>";
    }).join("");

    if (!done) {
      optsHost.querySelectorAll("[data-opt]").forEach(function(b) {
        b.addEventListener("click", function() {
          const k = b.getAttribute("data-opt");
          q.user_answer = (q.user_answer === k) ? "" : k;
          commitQuestionTime();
          sendCmd({
            action: "save_answer",
            simuladoId: ex.id,
            questionId: q.id,
            userAnswer: q.user_answer,
            timeSpentSec: q.time_spent_sec || 0
          });
          renderExam();
        });
      });
    }

    const revBox = document.getElementById("qReviewBox");
    if (done) {
      revBox.style.display = "flex";
      const pdfBtn = (q.source_pdf_path && q.source_pdf_name && q.source_pdf_page)
        ? '<button type="button" class="cb-btn" id="btnOpenQPdf">Abrir PDF: ' + esc(q.source_pdf_name) + " (p. " + q.source_pdf_page + ")</button>"
        : "";
      const ankiBtn = q.sent_to_anki
        ? '<button type="button" class="cb-btn" disabled>Salvo no Anki</button>'
        : '<button type="button" class="cb-btn primary" id="btnSaveQAnki">Salvar quest\u00e3o no Anki</button>';
      revBox.innerHTML =
        '<div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;">'
        + '<div><strong>Gabarito: ' + esc(q.correct_option) + "</strong>"
        + (q.user_answer ? (" \u2022 Sua resposta: <b>" + esc(q.user_answer) + "</b>") : " \u2022 <i>Em branco</i>") + "</div>"
        + '<div style="display:flex;gap:6px;flex-wrap:wrap;">' + pdfBtn + ankiBtn + "</div>"
        + "</div>"
        + '<div style="font-size:13px;line-height:1.58;">' + renderRich(q.explanation) + "</div>";

      const pdfEl = document.getElementById("btnOpenQPdf");
      if (pdfEl) pdfEl.addEventListener("click", function() {
        sendCmd({ action: "open_pdf", path: q.source_pdf_path, page: q.source_pdf_page });
      });
      const saveEl = document.getElementById("btnSaveQAnki");
      if (saveEl) saveEl.addEventListener("click", function() {
        sendCmd({ action: "save_question_anki", questionId: q.id });
      });
    } else {
      revBox.style.display = "none";
    }

    document.getElementById("btnPrevQ").disabled = state.qIdx <= 0;
    document.getElementById("btnNextQ").disabled = state.qIdx >= qs.length - 1;
  }

  // ---- Events ----
  document.querySelectorAll(".tab-btn").forEach(function(b) {
    b.addEventListener("click", function() { setTab(b.getAttribute("data-tab")); });
  });
  document.getElementById("btnGoNew").addEventListener("click", function() { setTab("builder"); });

  dashBancaSel.addEventListener("change", function() {
    state.bancaFilter = dashBancaSel.value || "ALL";
    sendCmd({ action: "filter_dashboard", banca: state.bancaFilter, disc: state.discFilter });
  });
  dashDiscSel.addEventListener("change", function() {
    state.discFilter = dashDiscSel.value || "ALL";
    sendCmd({ action: "filter_dashboard", banca: state.bancaFilter, disc: state.discFilter });
  });

  buildDeckSel.addEventListener("change", function() {
    state.buildDeck = buildDeckSel.value || "ALL";
    state.selectedDiscs = {};
    renderDiscChecklist();
  });
  buildModelSel.addEventListener("change", function() { state.buildModel = buildModelSel.value; });

  document.getElementById("btnDiscAll").addEventListener("click", function() {
    filteredCatalogDiscs().forEach(function(d) { state.selectedDiscs[d.key] = true; });
    renderDiscChecklist();
  });
  document.getElementById("btnDiscNone").addEventListener("click", function() {
    state.selectedDiscs = {};
    renderDiscChecklist();
  });
  document.getElementById("btnDiscBB").addEventListener("click", function() {
    state.buildDeck = "Banco do Brasil";
    buildDeckSel.value = "Banco do Brasil";
    state.selectedDiscs = {};
    filteredCatalogDiscs().forEach(function(d) { state.selectedDiscs[d.key] = true; });
    renderDiscChecklist();
  });

  function bindSeg(id, prop) {
    const root = document.getElementById(id);
    root.addEventListener("click", function(ev) {
      const btn = ev.target.closest(".seg-btn");
      if (!btn) return;
      root.querySelectorAll(".seg-btn").forEach(function(x) { x.classList.remove("active"); });
      btn.classList.add("active");
      state[prop] = btn.getAttribute("data-val");
    });
  }
  bindSeg("segBanca", "buildBanca");
  bindSeg("segMode", "buildMode");
  bindSeg("segFocus", "buildFocus");

  document.getElementById("segQty").addEventListener("click", function(ev) {
    const btn = ev.target.closest(".seg-btn");
    if (!btn) return;
    document.getElementById("segQty").querySelectorAll(".seg-btn").forEach(function(x) { x.classList.remove("active"); });
    btn.classList.add("active");
    const v = Number(btn.getAttribute("data-val"));
    state.buildQty = v;
    document.getElementById("inputQty").value = String(v);
  });
  document.getElementById("inputQty").addEventListener("input", function(ev) {
    state.buildQty = Math.max(3, Math.min(70, Number(ev.target.value) || 10));
  });

  document.getElementById("btnGenerate").addEventListener("click", function() {
    if (state.generating) return;
    const discKeys = Object.keys(state.selectedDiscs);
    if (!discKeys.length) {
      document.getElementById("buildError").textContent = "Selecione ao menos uma disciplina.";
      return;
    }
    document.getElementById("buildError").textContent = "";
    state.generating = true;
    document.getElementById("btnGenerate").disabled = true;
    document.getElementById("progressBox").classList.add("visible");
    document.getElementById("progressFill").style.width = "6%";
    document.getElementById("progressText").textContent = "Preparando sementes e RAG...";
    sendCmd({
      action: "start_generate",
      title: document.getElementById("inputTitle").value.trim(),
      deck: state.buildDeck,
      discKeys: discKeys,
      banca: state.buildBanca,
      totalQuestions: Number(document.getElementById("inputQty").value) || state.buildQty,
      mode: state.buildMode,
      focus: state.buildFocus,
      modelId: state.buildModel,
      timeLimitMin: Number(document.getElementById("inputTimeLimit").value) || 0
    });
  });

  document.getElementById("btnCancelGen").addEventListener("click", function() {
    sendCmd({ action: "cancel_generate" });
  });

  document.getElementById("btnPrevQ").addEventListener("click", function() {
    if (state.qIdx > 0) { commitQuestionTime(); state.qIdx--; renderExam(); }
  });
  document.getElementById("btnNextQ").addEventListener("click", function() {
    if (state.exam && state.qIdx < state.exam.questions.length - 1) { commitQuestionTime(); state.qIdx++; renderExam(); }
  });
  document.getElementById("btnFlagQ").addEventListener("click", function() {
    if (!state.exam) return;
    const q = state.exam.questions[state.qIdx];
    if (!q) return;
    q.flagged = !q.flagged;
    sendCmd({ action: "toggle_flag", questionId: q.id, flagged: q.flagged });
    renderExam();
  });
  document.getElementById("btnPauseTimer").addEventListener("click", function() {
    state.timerPaused = !state.timerPaused;
    renderExam();
  });
  document.getElementById("btnFinishExam").addEventListener("click", function() {
    if (!state.exam) return;
    commitQuestionTime();
    stopTimer();
    const q = state.exam.questions[state.qIdx];
    if (q) {
      sendCmd({
        action: "save_answer",
        simuladoId: state.exam.id,
        questionId: q.id,
        userAnswer: q.user_answer || "",
        timeSpentSec: q.time_spent_sec || 0
      });
    }
    sendCmd({ action: "finish_simulado", simuladoId: state.exam.id, elapsedSec: state.timerSec });
  });

  document.addEventListener("keydown", function(ev) {
    if (state.tab !== "exam" || !state.exam || state.exam.status === "completed") return;
    if (ev.target && /INPUT|TEXTAREA|SELECT/.test(ev.target.tagName)) return;
    if (ev.key === "ArrowLeft" && state.qIdx > 0) { commitQuestionTime(); state.qIdx--; renderExam(); }
    else if (ev.key === "ArrowRight" && state.qIdx < state.exam.questions.length - 1) { commitQuestionTime(); state.qIdx++; renderExam(); }
  });

  window.CerebrumSimulados = {
    setTheme: function(dark) {
      document.body.classList.toggle("dark", !!dark);
      document.body.classList.toggle("nightMode", !!dark);
    },
    setDashboard: function(d) {
      DASH = d || DASH;
      renderDashboard();
    },
    setCatalog: function(c) {
      CATALOG = c || CATALOG;
      renderCatalog();
    },
    onProgress: function(done, total, msg) {
      const pct = total > 0 ? Math.max(6, Math.round((100 * done) / total)) : 10;
      document.getElementById("progressFill").style.width = pct + "%";
      document.getElementById("progressText").textContent = (msg || "Gerando...") + " (" + done + "/" + total + ")";
    },
    onGenerationError: function(msg) {
      state.generating = false;
      document.getElementById("btnGenerate").disabled = false;
      document.getElementById("progressBox").classList.remove("visible");
      document.getElementById("buildError").textContent = msg || "Falha ao gerar simulado.";
    },
    openSimulado: function(simObj) {
      state.generating = false;
      document.getElementById("btnGenerate").disabled = false;
      document.getElementById("progressBox").classList.remove("visible");
      state.exam = simObj;
      state.qIdx = 0;
      state.timerSec = Number((simObj && simObj.elapsed_sec) || 0);
      state.timerPaused = false;
      state.qStartSec = state.timerSec;
      setTab("exam");
      renderExam();
      if (simObj && simObj.status !== "completed") startTimer();
      else stopTimer();
    },
    onQuestionSavedAnki: function(qId) {
      if (!state.exam || !state.exam.questions) return;
      state.exam.questions.forEach(function(q) { if (q.id === qId) q.sent_to_anki = true; });
      renderExam();
    },
    onWrongSavedAnki: function(count) {
      if (state.exam) sendCmd({ action: "open_simulado", simuladoId: state.exam.id });
    }
  };

  renderDashboard();
  renderCatalog();
  renderExam();
  setTab("dashboard");
  (function waitReady(tries) {
    if (typeof pycmd === "function") { sendCmd({ action: "ready" }); return; }
    if (tries > 0) setTimeout(function() { waitReady(tries - 1); }, 60);
  })(50);
})();
"""


def build_simulado_page(init_payload: dict[str, Any], dark: bool) -> tuple[str, str]:
    """Gera (head_html, body_html) para AnkiWebView.stdHtml da janela Simulados."""
    payload = _safe_json(init_payload)
    dark_js = "true" if dark else "false"
    head_html = f"""<meta charset="utf-8"/>
<title>Cerebrum.IA — Simulados com IA</title>
<style>{_CSS}</style>"""
    body_html = f"""<script>
(function() {{
  if ({dark_js}) {{ document.body.classList.add("dark", "nightMode"); }}
  else {{ document.body.classList.remove("dark", "nightMode", "night_mode"); }}
}})();
</script>
<div class="cb-shell">
  <header class="cb-header">
    <div class="cb-brand">
      <div class="cb-brand-mark" aria-hidden="true">
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round">
          <path d="M9 11l3 3L22 4"/><path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11"/>
        </svg>
      </div>
      <div>
        <div class="cb-title">Cerebrum.<span>IA</span> &bull; Simulados com IA</div>
        <div class="cb-subtitle">Gera&ccedil;&atilde;o ancorada nos seus cards e PDFs &bull; Banco isolado (n&atilde;o altera seu FSRS)</div>
      </div>
    </div>

    <div class="nav-tabs">
      <button type="button" class="tab-btn active" data-tab="dashboard">Dashboard</button>
      <button type="button" class="tab-btn" data-tab="builder">Novo Simulado</button>
      <button type="button" class="tab-btn" data-tab="exam">Prova / Revis&atilde;o</button>
    </div>

    <div class="cb-controls" id="dashControls">
      <select class="cb-select" id="dashBancaFilter" title="Filtrar por banca"></select>
      <select class="cb-select" id="dashDiscFilter" title="Filtrar por disciplina"></select>
      <button type="button" class="cb-btn primary" id="btnGoNew">+ Novo Simulado</button>
    </div>
  </header>

  <!-- ABA 1: DASHBOARD -->
  <section class="view-panel active" id="tabDashboard">
    <div class="kpi-grid">
      <div class="kpi-card">
        <div class="kpi-label">Simulados Conclu&iacute;dos</div>
        <div class="kpi-value" id="kpiSimCount">0</div>
        <div class="kpi-sub" id="kpiSimSub">0 gerado(s) no total</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Acerto M&eacute;dio</div>
        <div class="kpi-value-row">
          <div class="kpi-value" id="kpiAvgAcc">&mdash;</div>
          <div id="kpiDelta"></div>
        </div>
        <div class="kpi-sub" id="kpiBestSub">Complete 1 simulado</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Nota L&iacute;quida M&eacute;dia</div>
        <div class="kpi-value" id="kpiNetPct">&mdash;</div>
        <div class="kpi-sub">Cebraspe desconta erradas</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Quest&otilde;es Resolvidas</div>
        <div class="kpi-value" id="kpiTotalQ">0</div>
        <div class="kpi-sub" id="kpiTotalQSub">0 certas &bull; 0 erradas</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Tempo M&eacute;dio / Quest&atilde;o</div>
        <div class="kpi-value" id="kpiAvgTime">&mdash;</div>
        <div class="kpi-sub">Ritmo m&eacute;dio de prova</div>
      </div>
    </div>

    <div class="charts-grid">
      <div class="card">
        <div class="card-head">
          <div class="card-title">Evolu&ccedil;&atilde;o nos Simulados</div>
          <div class="card-hint">Clique em um ponto para abrir a prova</div>
        </div>
        <div id="simEvoBox"></div>
      </div>
      <div class="card">
        <div class="card-head">
          <div class="card-title">Acerto por Disciplina nos Simulados</div>
          <div class="card-hint">Top disciplinas avaliadas</div>
        </div>
        <div id="simDiscChart"></div>
      </div>
    </div>

    <div class="split-2">
      <div class="card">
        <div class="card-head">
          <div class="card-title">Desempenho por Banca</div>
          <div class="card-hint">Bruta x L&iacute;quida</div>
        </div>
        <div class="table-wrap">
          <table class="cb-table">
            <thead>
              <tr><th>Banca</th><th class="num">Sim.</th><th class="num">Q.</th><th class="num">Acerto</th><th class="num">L&iacute;q.</th></tr>
            </thead>
            <tbody id="bancaTableBody"></tbody>
          </table>
        </div>
      </div>

      <div class="card">
        <div class="card-head">
          <div class="card-title">Pontos Cr&iacute;ticos nos Simulados</div>
          <div class="card-hint">Assuntos com menor aproveitamento</div>
        </div>
        <div class="table-wrap">
          <table class="cb-table">
            <thead>
              <tr><th>Assunto</th><th class="num">Acertos</th><th class="num">Taxa</th></tr>
            </thead>
            <tbody id="simWeakBody"></tbody>
          </table>
        </div>
      </div>
    </div>

    <div class="card">
      <div class="card-head">
        <div class="card-title">Hist&oacute;rico de Simulados</div>
        <div class="card-hint">Reabra para continuar ou revisar gabarito</div>
      </div>
      <div class="table-wrap">
        <table class="cb-table">
          <thead>
            <tr><th>T&iacute;tulo</th><th>Banca</th><th>Status</th><th class="num">Quest&otilde;es</th><th class="num">Acerto</th><th class="num">Tempo</th><th class="num">A&ccedil;&otilde;es</th></tr>
          </thead>
          <tbody id="historyBody"></tbody>
        </table>
      </div>
    </div>
  </section>

  <!-- ABA 2: NOVO SIMULADO -->
  <section class="view-panel" id="tabBuilder">
    <div class="builder-grid">
      <div class="card">
        <div class="card-head">
          <div class="card-title">Disciplinas do Simulado</div>
          <div class="cb-controls">
            <select class="cb-select" id="buildDeck"></select>
            <button type="button" class="cb-btn" id="btnDiscBB">Edital BB</button>
            <button type="button" class="cb-btn" id="btnDiscAll">Marcar todas</button>
            <button type="button" class="cb-btn" id="btnDiscNone">Limpar</button>
          </div>
        </div>
        <div class="disc-check-grid" id="discChecklist"></div>
      </div>

      <div class="card">
        <div class="card-head">
          <div class="card-title">Configura&ccedil;&atilde;o da Prova</div>
          <div class="card-hint">Gerado em lotes de 5 quest&otilde;es</div>
        </div>

        <div class="form-row">
          <label class="form-label" for="inputTitle">T&iacute;tulo (opcional)</label>
          <input type="text" class="cb-input" id="inputTitle" placeholder="Ex.: Simulado BB #1 - Conhecimentos Banc\u00e1rios e TI"/>
        </div>

        <div class="form-row">
          <div class="form-label">Banca</div>
          <div class="seg" id="segBanca">
            <button type="button" class="seg-btn active" data-val="Cesgranrio">Cesgranrio (A-E)</button>
            <button type="button" class="seg-btn" data-val="Cebraspe">Cebraspe (C/E)</button>
            <button type="button" class="seg-btn" data-val="FGV">FGV (A-E)</button>
            <button type="button" class="seg-btn" data-val="FCC">FCC (A-E)</button>
            <button type="button" class="seg-btn" data-val="ANBIMA">ANBIMA (A-D)</button>
          </div>
        </div>

        <div class="form-row">
          <div class="form-label">Modo de gera&ccedil;&atilde;o</div>
          <div class="seg" id="segMode">
            <button type="button" class="seg-btn active" data-val="ia">In\u00e9ditas IA + RAG</button>
            <button type="button" class="seg-btn" data-val="misto">Misto (IA + Anki)</button>
            <button type="button" class="seg-btn" data-val="anki">Banco do Anki</button>
          </div>
        </div>

        <div class="form-row">
          <div class="form-label">Quantidade de quest&otilde;es (3 a 70)</div>
          <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;">
            <div class="seg" id="segQty">
              <button type="button" class="seg-btn" data-val="5">5</button>
              <button type="button" class="seg-btn active" data-val="10">10</button>
              <button type="button" class="seg-btn" data-val="15">15</button>
              <button type="button" class="seg-btn" data-val="20">20</button>
              <button type="button" class="seg-btn" data-val="30">30</button>
              <button type="button" class="seg-btn" data-val="50">50</button>
            </div>
            <input type="number" class="cb-input" id="inputQty" min="3" max="70" value="10" style="width:76px;"/>
          </div>
        </div>

        <div class="form-row">
          <div class="form-label">Foco da sele&ccedil;&atilde;o</div>
          <div class="seg" id="segFocus">
            <button type="button" class="seg-btn active" data-val="geral">Geral (equilibrado)</button>
            <button type="button" class="seg-btn" data-val="fracos">Priorizar Pontos Fracos</button>
          </div>
        </div>

        <div style="display:grid;grid-template-columns:1fr 120px;gap:10px;">
          <div class="form-row">
            <label class="form-label" for="buildModel">Modelo Antigravity</label>
            <select class="cb-select" id="buildModel"></select>
          </div>
          <div class="form-row">
            <label class="form-label" for="inputTimeLimit">Tempo (min, 0=livre)</label>
            <input type="number" class="cb-input" id="inputTimeLimit" min="0" max="300" value="0"/>
          </div>
        </div>

        <div id="buildError" style="color:var(--color-red);font-size:12px;font-weight:600;"></div>

        <div class="progress-box" id="progressBox">
          <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;">
            <strong id="progressText" style="font-size:12.5px;">Gerando...</strong>
            <button type="button" class="cb-btn danger" id="btnCancelGen">Cancelar</button>
          </div>
          <div class="progress-track"><div class="progress-fill" id="progressFill"></div></div>
        </div>

        <button type="button" class="cb-btn primary" id="btnGenerate" style="justify-content:center;padding:10px;">
          Gerar Simulado Agora
        </button>
      </div>
    </div>
  </section>

  <!-- ABA 3: PROVA / REVISAO -->
  <section class="view-panel" id="tabExam">
    <div class="card" id="examEmpty" style="align-items:center;padding:34px;text-align:center;">
      <div class="card-title">Nenhum simulado aberto no momento</div>
      <div class="card-hint">Crie um novo simulado na aba "Novo Simulado" ou reabra um do hist&oacute;rico no Dashboard.</div>
    </div>

    <div id="examContent" style="display:none;flex-direction:column;gap:12px;">
      <div class="exam-top">
        <div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap;">
          <strong style="font-size:15px;" id="examTitle">Simulado</strong>
          <span class="badge badge-primary" id="examBancaBadge">Cesgranrio</span>
          <span class="card-hint" id="examCounter">0/0</span>
        </div>
        <div class="cb-controls">
          <div class="exam-timer" id="examTimer">00:00</div>
          <button type="button" class="cb-btn" id="btnPauseTimer">Pausar</button>
          <button type="button" class="cb-btn primary" id="btnFinishExam">Finalizar Simulado</button>
        </div>
      </div>

      <div class="result-banner" id="examResultBanner" style="display:none;">
        <div id="resSummaryRow"></div>
      </div>

      <div class="exam-layout">
        <div class="card">
          <div class="card-head">
            <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;" id="qHeaderMeta"></div>
            <button type="button" class="cb-btn" id="btnFlagQ">Revisar depois</button>
          </div>
          <div class="q-stem" id="qStem"></div>
          <div class="opt-list" id="qOptions"></div>
          <div class="review-box" id="qReviewBox" style="display:none;"></div>
          <div style="display:flex;justify-content:space-between;align-items:center;padding-top:6px;">
            <button type="button" class="cb-btn" id="btnPrevQ">Anterior</button>
            <span class="card-hint">Setas &larr;/&rarr; navegam entre quest&otilde;es</span>
            <button type="button" class="cb-btn" id="btnNextQ">Pr&oacute;xima</button>
          </div>
        </div>

        <div class="card">
          <div class="card-head">
            <div class="card-title">Navega&ccedil;&atilde;o</div>
            <div class="card-hint">Clique no n&uacute;mero</div>
          </div>
          <div class="q-nav-grid" id="qNavGrid"></div>
        </div>
      </div>
    </div>
  </section>
</div>

<div class="chart-tooltip" id="chartTooltip"></div>
<script>window.__CEREBRUM_SIM_INIT__ = {payload};</script>
<script>{_JS}</script>"""
    return head_html, body_html
