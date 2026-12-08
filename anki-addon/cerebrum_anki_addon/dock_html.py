"""HTML/CSS/JS baseado no Design System do Cerebrum.IA para o painel lateral AnkiWebView."""

from __future__ import annotations

import html
import json


def build_dock_page(
    models: tuple[tuple[str, str], ...] | list[tuple[str, str]],
    default_model: str,
    dark: bool,
) -> tuple[str, str]:
    """Retorna (head_html, body_html) para AnkiWebView.stdHtml com tema Cerebrum.IA e ZERO emojis."""
    model_options_html = "\n".join(
        f'<option value="{html.escape(mid)}"{" selected" if mid == default_model else ""}>{html.escape(label)}</option>'
        for mid, label in models
    )
    model_labels_json = json.dumps({mid: label for mid, label in models}, ensure_ascii=False)
    default_model_json = json.dumps(default_model, ensure_ascii=False)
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
    --color-success-soft: rgba(46, 204, 113, 0.12);
    --color-warning: hsl(25, 90%, 45%);
    --color-danger: hsl(350, 80%, 50%);
    --color-danger-soft: rgba(239, 68, 68, 0.10);
    --color-info: hsl(195, 80%, 40%);
    --text-main: hsl(222, 47%, 11%);
    --text-muted: hsl(215, 20%, 40%);
    --border-color: rgba(0, 0, 0, 0.10);
    --shadow-card: 0 8px 24px -6px rgba(0, 0, 0, 0.10);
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
    --color-success-soft: rgba(46, 204, 113, 0.14);
    --color-warning: hsl(25, 95%, 53%);
    --color-danger: hsl(350, 89%, 60%);
    --color-danger-soft: rgba(239, 68, 68, 0.15);
    --color-info: hsl(195, 89%, 55%);
    --text-main: hsl(210, 40%, 98%);
    --text-muted: hsl(215, 25%, 72%);
    --border-color: rgba(255, 255, 255, 0.08);
    --shadow-card: 0 15px 30px -10px rgba(0, 0, 0, 0.5);
}
*, *::before, *::after {
    box-sizing: border-box;
}
html, body {
    margin: 0;
    padding: 0;
    height: 100%;
    background: var(--bg-base);
    color: var(--text-main);
    font-family: var(--font-primary);
    font-size: 13px;
    -webkit-font-smoothing: antialiased;
    overflow: hidden;
}
::-webkit-scrollbar {
    width: 6px;
    height: 6px;
}
::-webkit-scrollbar-track {
    background: transparent;
}
::-webkit-scrollbar-thumb {
    background: var(--border-color);
    border-radius: 999px;
}
::-webkit-scrollbar-thumb:hover {
    background: var(--text-muted);
}

.app {
    height: 100vh;
    display: flex;
    flex-direction: column;
    overflow: hidden;
    background: var(--bg-base);
}

/* Header Cerebrum.IA */
.header {
    height: 48px;
    min-height: 48px;
    padding: 0 12px;
    background: var(--bg-surface);
    border-bottom: 1px solid var(--border-color);
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
}
.brand {
    display: flex;
    align-items: center;
    gap: 8px;
    min-width: 0;
}
.brand-icon {
    width: 24px;
    height: 24px;
    border-radius: 7px;
    background: var(--color-primary-soft);
    color: var(--color-primary);
    display: inline-flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
    filter: drop-shadow(0 0 6px rgba(139, 92, 246, 0.35));
}
.brand-title {
    font-size: 14.5px;
    font-weight: 700;
    letter-spacing: -0.015em;
    color: var(--text-main);
    white-space: nowrap;
}
.logo-accent {
    color: var(--color-primary);
}
.brand-pill {
    font-size: 10.5px;
    font-weight: 600;
    color: var(--color-primary);
    background: var(--color-primary-soft);
    padding: 2px 7px;
    border-radius: 999px;
    flex-shrink: 0;
}
.status-dot {
    width: 7px;
    height: 7px;
    border-radius: 999px;
    background: var(--color-success);
    flex-shrink: 0;
    transition: transform 150ms ease, background-color 150ms ease;
}
.status-dot.busy {
    background: var(--color-primary);
    animation: pulse 1.1s infinite ease-in-out;
}
@keyframes pulse {
    0%, 100% { transform: scale(0.85); opacity: 0.55; }
    50% { transform: scale(1.28); opacity: 1; }
}
.header-actions {
    display: flex;
    align-items: center;
    gap: 2px;
    flex-shrink: 0;
}
.icon-btn {
    width: 28px;
    height: 28px;
    border: none;
    background: transparent;
    color: var(--text-muted);
    border-radius: 7px;
    cursor: pointer;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    transition: background-color 120ms ease, color 120ms ease;
}
.icon-btn:hover {
    background: var(--bg-card-row-hover);
    color: var(--text-main);
}
.icon-btn.active {
    background: var(--color-primary-soft);
    color: var(--color-primary);
}
.icon-btn:disabled {
    opacity: 0.4;
    cursor: default;
}

/* Settings drawer */
.drawer {
    display: none;
    padding: 10px 14px;
    background: var(--bg-surface);
    border-bottom: 1px solid var(--border-color);
    gap: 8px;
    flex-direction: column;
}
.drawer.open {
    display: flex;
}
.drawer-row {
    display: flex;
    align-items: center;
    gap: 10px;
}
.drawer-row label {
    width: 54px;
    font-size: 12px;
    font-weight: 500;
    color: var(--text-muted);
    flex-shrink: 0;
}
.drawer-select {
    flex: 1;
    min-width: 0;
    height: 30px;
    padding: 0 8px;
    font-family: inherit;
    font-size: 12.5px;
    color: var(--text-main);
    background: var(--bg-base);
    border: 1px solid var(--border-color);
    border-radius: 8px;
    outline: none;
}
.drawer-select:focus {
    border-color: var(--color-primary);
}

/* Active card context bar */
.card-bar {
    display: none;
    padding: 8px 14px;
    background: var(--bg-card-row);
    border-bottom: 1px solid var(--border-color);
    align-items: center;
    justify-content: space-between;
    gap: 8px;
}
.card-bar.visible {
    display: flex;
}
.card-meta {
    min-width: 0;
    flex: 1;
}
.card-deck {
    font-size: 11px;
    font-weight: 600;
    color: var(--color-primary);
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
}
.card-preview {
    font-size: 12px;
    color: var(--text-muted);
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
    margin-top: 1px;
}
.card-pills {
    display: flex;
    align-items: center;
    gap: 5px;
    flex-shrink: 0;
}
.pill-btn {
    border: 1px solid var(--border-color);
    background: var(--bg-surface);
    color: var(--text-main);
    font-family: inherit;
    font-size: 11.5px;
    font-weight: 500;
    padding: 4px 10px;
    border-radius: 999px;
    cursor: pointer;
    white-space: nowrap;
    transition: border-color 120ms ease, background-color 120ms ease, color 120ms ease;
}
.pill-btn:hover {
    border-color: var(--color-primary);
    color: var(--color-primary);
}
.pill-btn.primary {
    background: var(--color-primary-soft);
    border-color: rgba(139, 92, 246, 0.25);
    color: var(--color-primary);
    font-weight: 600;
}
.pill-btn.primary:hover {
    background: var(--color-primary);
    color: #ffffff;
}

/* Feed */
.feed {
    flex: 1;
    overflow-y: auto;
    padding: 14px 12px;
    display: flex;
    flex-direction: column;
    gap: 14px;
}
.empty-state {
    margin: auto 0;
    padding: 24px 12px;
    text-align: center;
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 10px;
}
.empty-badge {
    width: 42px;
    height: 42px;
    border-radius: 12px;
    background: var(--color-primary-soft);
    color: var(--color-primary);
    display: flex;
    align-items: center;
    justify-content: center;
}
.empty-title {
    font-size: 15px;
    font-weight: 700;
    color: var(--text-main);
    letter-spacing: -0.01em;
}
.empty-sub {
    font-size: 12.5px;
    color: var(--text-muted);
    max-width: 265px;
    line-height: 1.48;
}
.empty-chips {
    display: flex;
    flex-wrap: wrap;
    justify-content: center;
    gap: 6px;
    margin-top: 6px;
}
.empty-chip {
    border: 1px solid var(--border-color);
    background: var(--bg-surface);
    color: var(--text-main);
    font-family: inherit;
    font-size: 12px;
    font-weight: 500;
    padding: 6px 12px;
    border-radius: 999px;
    cursor: pointer;
    transition: border-color 120ms ease, background-color 120ms ease, color 120ms ease;
}
.empty-chip:hover {
    border-color: var(--color-primary);
    background: var(--color-primary-soft);
    color: var(--color-primary);
}

/* Chat messages */
.msg-user-wrap {
    display: flex;
    justify-content: flex-end;
}
.msg-user {
    background: var(--color-primary);
    color: #ffffff;
    padding: 9px 13px;
    border-radius: 14px 14px 4px 14px;
    max-width: 86%;
    font-size: 13px;
    font-weight: 500;
    line-height: 1.48;
    white-space: pre-wrap;
    word-break: break-word;
    box-shadow: var(--shadow-card);
}
.msg-assistant {
    display: flex;
    flex-direction: column;
    gap: 10px;
    width: 100%;
    background: var(--bg-surface);
    border: 1px solid var(--border-color);
    border-radius: 12px;
    padding: 12px 14px;
    box-shadow: var(--shadow-card);
}
.msg-body {
    font-size: 13.5px;
    line-height: 1.62;
    color: var(--text-main);
    word-break: break-word;
}
.msg-body p {
    margin: 0 0 8px 0;
}
.msg-body p:last-child {
    margin-bottom: 0;
}
.msg-body h3 {
    margin: 12px 0 5px 0;
    font-size: 14px;
    font-weight: 700;
    color: var(--color-primary);
}
.msg-body h4 {
    margin: 10px 0 4px 0;
    font-size: 13.5px;
    font-weight: 600;
    color: var(--color-primary);
}
.msg-body ul,
.msg-body ol {
    margin: 4px 0 8px 18px;
    padding: 0;
}
.msg-body li {
    margin: 3px 0;
}
.msg-body blockquote {
    margin: 6px 0;
    padding: 4px 10px;
    border-left: 2.5px solid var(--color-primary);
    color: var(--text-muted);
}
.msg-body code {
    background: var(--bg-base);
    padding: 1px 5px;
    border-radius: 4px;
    font-family: Consolas, "Cascadia Mono", monospace;
    font-size: 12px;
}

.thinking {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    color: var(--text-muted);
    font-size: 12.5px;
}
.thinking-dots {
    display: inline-flex;
    gap: 3px;
}
.thinking-dots span {
    width: 5px;
    height: 5px;
    border-radius: 999px;
    background: var(--color-primary);
    animation: bounce 1.2s infinite ease-in-out;
}
.thinking-dots span:nth-child(2) { animation-delay: 0.15s; }
.thinking-dots span:nth-child(3) { animation-delay: 0.30s; }
@keyframes bounce {
    0%, 80%, 100% { opacity: 0.25; transform: translateY(0); }
    40% { opacity: 1; transform: translateY(-2px); }
}

.msg-error {
    padding: 9px 11px;
    border-radius: 8px;
    background: var(--color-danger-soft);
    color: var(--color-danger);
    font-size: 12.5px;
    line-height: 1.45;
}

/* Sources (btn-pdf-link Cerebrum emerald style) */
.sources-wrap {
    display: flex;
    flex-direction: column;
    gap: 6px;
    padding-top: 8px;
    border-top: 1px dashed var(--border-color);
}
.sources-title {
    font-size: 11px;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    color: var(--text-muted);
}
.source-card {
    border: 1px solid var(--border-color);
    background: var(--bg-card-row);
    border-radius: 10px;
    padding: 8px 10px;
    cursor: pointer;
    text-align: left;
    font-family: inherit;
    color: inherit;
    width: 100%;
    transition: border-color 140ms ease, background-color 140ms ease, transform 140ms ease;
}
.source-card:hover {
    border-color: var(--color-success);
    background: var(--bg-card-row-hover);
    transform: translateY(-1px);
}
.source-top {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
}
.source-name-wrap {
    display: flex;
    align-items: center;
    gap: 6px;
    min-width: 0;
    color: var(--text-main);
    font-size: 12px;
    font-weight: 600;
}
.source-name-wrap svg {
    color: var(--color-success);
    flex-shrink: 0;
}
.source-name {
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
}
.source-page {
    font-size: 11px;
    font-weight: 600;
    color: var(--color-success);
    background: var(--color-success-soft);
    padding: 2px 8px;
    border-radius: 999px;
    flex-shrink: 0;
}
.source-meta {
    font-size: 11px;
    color: var(--text-muted);
    margin-top: 2px;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
}
.source-snip {
    font-size: 11.5px;
    color: var(--text-muted);
    margin-top: 4px;
    line-height: 1.4;
    display: -webkit-box;
    -webkit-line-clamp: 2;
    -webkit-box-orient: vertical;
    overflow: hidden;
}

/* Assistant footer actions */
.msg-footer {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    padding-top: 4px;
}
.msg-actions {
    display: flex;
    align-items: center;
    gap: 6px;
}
.act-btn {
    border: 1px solid var(--border-color);
    background: transparent;
    color: var(--text-muted);
    font-family: inherit;
    font-size: 11.5px;
    font-weight: 500;
    padding: 4px 9px;
    border-radius: 7px;
    cursor: pointer;
    display: inline-flex;
    align-items: center;
    gap: 5px;
    transition: border-color 120ms ease, color 120ms ease, background-color 120ms ease;
}
.act-btn:hover:not(:disabled) {
    border-color: var(--color-primary);
    color: var(--color-primary);
    background: var(--color-primary-soft);
}
.act-btn.saved {
    border-color: var(--color-success);
    color: var(--color-success);
    background: var(--color-success-soft);
}
.act-btn:disabled {
    opacity: 0.4;
    cursor: default;
}
.model-tag {
    font-size: 11px;
    color: var(--text-muted);
    white-space: nowrap;
}

.msg-body hr {
    border: none;
    border-top: 1px solid var(--border-color);
    margin: 10px 0;
}
.msg-body pre {
    margin: 6px 0 8px;
    padding: 8px 10px;
    border-radius: 8px;
    background: var(--bg-base);
    border: 1px solid var(--border-color);
    overflow-x: auto;
    font-family: Consolas, "Cascadia Mono", monospace;
    font-size: 12px;
    line-height: 1.45;
}
.msg-body pre code {
    background: transparent;
    padding: 0;
}

/* Math / LaTeX inline + block */
.math-block {
    margin: 8px 0;
    padding: 9px 12px;
    border-radius: 10px;
    background: var(--bg-card-row);
    border: 1px solid var(--border-color);
    text-align: center;
    font-family: "Cambria Math", "STIX Two Math", "Times New Roman", serif;
    font-size: 15px;
    line-height: 1.45;
    overflow-x: auto;
}
.math-inline {
    font-family: "Cambria Math", "STIX Two Math", "Times New Roman", serif;
    font-size: 1.04em;
    padding: 0 2px;
}
.m-frac {
    display: inline-flex;
    flex-direction: column;
    align-items: center;
    vertical-align: middle;
    margin: 0 2px;
    font-size: 0.88em;
    line-height: 1.15;
}
.m-num {
    border-bottom: 1px solid currentColor;
    padding: 0 3px 1px;
}
.m-den {
    padding: 1px 3px 0;
}
.m-sqrt {
    display: inline-flex;
    align-items: baseline;
}
.m-sqrt-body {
    border-top: 1px solid currentColor;
    padding: 0 3px;
    margin-left: 1px;
}
.m-sup, .m-sub {
    font-size: 0.74em;
    line-height: 0;
}

/* Card fix patch proposal */
.patch-card {
    border: 1px solid rgba(139, 92, 246, 0.35);
    background: var(--bg-card-row);
    border-radius: 11px;
    padding: 10px 11px;
    display: flex;
    flex-direction: column;
    gap: 8px;
}
.patch-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
}
.patch-badge {
    font-size: 11px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    color: var(--color-primary);
    background: var(--color-primary-soft);
    padding: 2px 8px;
    border-radius: 999px;
}
.patch-meta {
    font-size: 11px;
    color: var(--text-muted);
}
.patch-summary {
    font-size: 12.5px;
    font-weight: 500;
    color: var(--text-main);
    line-height: 1.45;
}
.patch-section {
    border: 1px solid var(--border-color);
    background: var(--bg-surface);
    border-radius: 8px;
    padding: 7px 9px;
}
.patch-sec-label {
    font-size: 10.5px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    color: var(--text-muted);
    margin-bottom: 4px;
}
.patch-preview {
    font-size: 12px;
    line-height: 1.5;
    color: var(--text-main);
    max-height: 130px;
    overflow-y: auto;
    word-break: break-word;
}
.patch-actions {
    display: flex;
    align-items: center;
    gap: 6px;
    flex-wrap: wrap;
}
.patch-btn-apply {
    border: 1px solid var(--color-primary);
    background: var(--color-primary);
    color: #ffffff;
    font-family: inherit;
    font-size: 11.5px;
    font-weight: 600;
    padding: 5px 11px;
    border-radius: 8px;
    cursor: pointer;
    display: inline-flex;
    align-items: center;
    gap: 5px;
    transition: background-color 120ms ease, opacity 120ms ease;
}
.patch-btn-apply:hover:not(:disabled) {
    background: var(--color-primary-hover);
}
.patch-btn-apply.applied {
    border-color: var(--color-success);
    background: var(--color-success-soft);
    color: var(--color-success);
    cursor: default;
}
.patch-btn-revert {
    border: 1px solid var(--border-color);
    background: transparent;
    color: var(--text-muted);
    font-family: inherit;
    font-size: 11.5px;
    font-weight: 500;
    padding: 5px 10px;
    border-radius: 8px;
    cursor: pointer;
    display: inline-flex;
    align-items: center;
    gap: 4px;
}
.patch-btn-revert:hover {
    border-color: var(--color-warning);
    color: var(--color-warning);
}
.patch-streaming {
    display: inline-block;
    margin-top: 6px;
    font-size: 11px;
    font-weight: 600;
    color: var(--color-primary);
    background: var(--color-primary-soft);
    padding: 3px 9px;
    border-radius: 999px;
}

/* Composer */
.composer-wrap {
    padding: 10px 12px 12px;
    border-top: 1px solid var(--border-color);
    background: var(--bg-base);
}
.composer {
    border: 1px solid var(--border-color);
    background: var(--bg-surface);
    border-radius: 14px;
    padding: 8px 10px 7px;
    box-shadow: var(--shadow-card);
    transition: border-color 120ms ease;
}
.composer:focus-within {
    border-color: var(--color-primary);
}
.composer textarea {
    width: 100%;
    border: none;
    background: transparent;
    color: var(--text-main);
    font-family: inherit;
    font-size: 13px;
    line-height: 1.45;
    resize: none;
    outline: none;
    min-height: 22px;
    max-height: 110px;
    padding: 2px 2px 6px 2px;
}
.composer textarea::placeholder {
    color: var(--text-muted);
}
.composer-bar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
}
.composer-left {
    display: flex;
    align-items: center;
    gap: 6px;
    min-width: 0;
}
.seg {
    display: inline-flex;
    background: var(--bg-base);
    border: 1px solid var(--border-color);
    border-radius: 8px;
    padding: 2px;
    flex-shrink: 0;
}
.seg-btn {
    border: none;
    background: transparent;
    color: var(--text-muted);
    font-family: inherit;
    font-size: 11px;
    font-weight: 500;
    padding: 3px 8px;
    border-radius: 6px;
    cursor: pointer;
    transition: background-color 120ms ease, color 120ms ease;
}
.seg-btn.active {
    background: var(--color-primary-soft);
    color: var(--color-primary);
    font-weight: 600;
}
.model-chip {
    border: none;
    background: transparent;
    color: var(--text-muted);
    font-family: inherit;
    font-size: 11px;
    padding: 3px 6px;
    border-radius: 6px;
    cursor: pointer;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
}
.model-chip:hover {
    background: var(--bg-card-row-hover);
    color: var(--text-main);
}
.send-btn {
    width: 28px;
    height: 28px;
    border: none;
    border-radius: 8px;
    background: var(--color-primary);
    color: #ffffff;
    cursor: pointer;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
    transition: background-color 120ms ease, opacity 120ms ease;
}
.send-btn:hover:not(:disabled) {
    background: var(--color-primary-hover);
}
.send-btn:disabled {
    opacity: 0.45;
    cursor: default;
}
</style>
"""

    body_html = f"""
<div id="cbRoot" class="app {dark_class}">
  <header class="header">
    <div class="brand">
      <span class="brand-icon" aria-hidden="true">
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.85" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3l1.9 4.7L18.5 9.5l-4.6 1.8L12 16l-1.9-4.7L5.5 9.5l4.6-1.8L12 3z"/><path d="M19 15l.9 2.1L22 18l-2.1.9L19 21l-.9-2.1L16 18l2.1-.9L19 15z"/></svg>
      </span>
      <span class="brand-title">Cerebrum<span class="logo-accent">.IA</span></span>
      <span class="brand-pill">Tutor</span>
      <span id="statusDot" class="status-dot" title="Pronto"></span>
    </div>
    <div class="header-actions">
      <button id="btnReset" class="icon-btn" type="button" title="Nova conversa">
        <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M3 12a9 9 0 1 0 3-6.7L3 8"/><path d="M3 3v5h5"/></svg>
      </button>
      <button id="btnSettings" class="icon-btn" type="button" title="Escopo e modelo">
        <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><line x1="4" y1="21" x2="4" y2="14"/><line x1="4" y1="10" x2="4" y2="3"/><line x1="12" y1="21" x2="12" y2="12"/><line x1="12" y1="8" x2="12" y2="3"/><line x1="20" y1="21" x2="20" y2="16"/><line x1="20" y1="12" x2="20" y2="3"/><line x1="1" y1="14" x2="7" y2="14"/><line x1="9" y1="8" x2="15" y2="8"/><line x1="17" y1="16" x2="23" y2="16"/></svg>
      </button>
      <button id="btnClose" class="icon-btn" type="button" title="Fechar painel (Ctrl+Shift+R)">
        <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
      </button>
    </div>
  </header>

  <section id="settingsDrawer" class="drawer">
    <div class="drawer-row">
      <label for="scopeSelect">Escopo</label>
      <select id="scopeSelect" class="drawer-select">
        <option value="bancarios">Bancários (BB / BNB / Caixa)</option>
        <option value="cpa">CPA (ANBIMA 2026)</option>
        <option value="ti">Tecnologia da Informação</option>
        <option value="todos">Todos os PDFs (RAG)</option>
      </select>
    </div>
    <div class="drawer-row">
      <label for="modelSelect">Modelo</label>
      <select id="modelSelect" class="drawer-select">
        {model_options_html}
      </select>
    </div>
  </section>

  <section id="cardBar" class="card-bar">
    <div class="card-meta">
      <div id="cardDeck" class="card-deck"></div>
      <div id="cardPreview" class="card-preview"></div>
    </div>
    <div class="card-pills">
      <button id="pillExplain" class="pill-btn primary" type="button">Explicar</button>
      <button id="pillFix" class="pill-btn" type="button" title="Corrigir formatação, alternativas ou LaTeX deste card">Corrigir</button>
      <button id="pillSearch" class="pill-btn" type="button">PDFs</button>
    </div>
  </section>

  <main id="feed" class="feed"></main>

  <footer class="composer-wrap">
    <div class="composer">
      <textarea id="promptInput" rows="1" placeholder="Pergunte sobre a questão, lei ou conceito..."></textarea>
      <div class="composer-bar">
        <div class="composer-left">
          <div class="seg" role="tablist" aria-label="Modo de consulta">
            <button id="modeTutor" class="seg-btn active" type="button">Tutor IA</button>
            <button id="modePdf" class="seg-btn" type="button">Só PDFs</button>
          </div>
          <button id="modelChip" class="model-chip" type="button" title="Alterar modelo ou escopo"></button>
        </div>
        <button id="btnSend" class="send-btn" type="button" title="Enviar (Enter)">
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="12" y1="19" x2="12" y2="5"/><polyline points="5 12 12 5 19 12"/></svg>
        </button>
      </div>
    </div>
  </footer>
</div>

<script>
(function() {{
  const MODEL_LABELS = {model_labels_json};
  const state = {{
    dark: {"true" if dark else "false"},
    busy: false,
    mode: "tutor",
    scope: "bancarios",
    model: {default_model_json},
    hasCard: false,
    cardDeck: "",
    cardPreview: "",
    answers: Object.create(null),
    patches: Object.create(null),
  }};

  const root = document.getElementById("cbRoot");
  const statusDot = document.getElementById("statusDot");
  const drawer = document.getElementById("settingsDrawer");
  const btnSettings = document.getElementById("btnSettings");
  const btnReset = document.getElementById("btnReset");
  const btnClose = document.getElementById("btnClose");
  const scopeSelect = document.getElementById("scopeSelect");
  const modelSelect = document.getElementById("modelSelect");
  const modelChip = document.getElementById("modelChip");
  const cardBar = document.getElementById("cardBar");
  const cardDeck = document.getElementById("cardDeck");
  const cardPreview = document.getElementById("cardPreview");
  const pillExplain = document.getElementById("pillExplain");
  const pillFix = document.getElementById("pillFix");
  const pillSearch = document.getElementById("pillSearch");
  const feed = document.getElementById("feed");
  const promptInput = document.getElementById("promptInput");
  const modeTutor = document.getElementById("modeTutor");
  const modePdf = document.getElementById("modePdf");
  const btnSend = document.getElementById("btnSend");

  const SVG_PDF = '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/></svg>';
  const SVG_SPARK = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3l1.9 4.7L18.5 9.5l-4.6 1.8L12 16l-1.9-4.7L5.5 9.5l4.6-1.8L12 3z"/><path d="M19 15l.9 2.1L22 18l-2.1.9L19 21l-.9-2.1L16 18l2.1-.9L19 15z"/></svg>';
  const SVG_SAVE = '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M19 21l-7-5-7 5V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2z"/></svg>';
  const SVG_CHECK = '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"/></svg>';
  const SVG_COPY = '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><rect x="9" y="9" width="13" height="13" rx="2" ry="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/></svg>';

  function sendBridge(payload) {{
    if (typeof pycmd === "function") {{
      pycmd("cb|" + JSON.stringify(payload));
    }}
  }}

  function esc(str) {{
    return String(str || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }}

  function inlineMd(escapedLine) {{
    return escapedLine
      .replace(/`([^`]+)`/g, "<code>$1</code>")
      .replace(/\\*\\*(.+?)\\*\\*/g, "<b>$1</b>")
      .replace(/(^|[^*])\\*([^*]+)\\*(?=[^*]|$)/g, "$1<i>$2</i>");
  }}

  const LATEX_SYMS = {{
    neq: "\u2260", leq: "\u2264", le: "\u2264", geq: "\u2265", ge: "\u2265",
    times: "\u00d7", cdot: "\u00b7", div: "\u00f7", pm: "\u00b1", mp: "\u2213",
    approx: "\u2248", equiv: "\u2261", propto: "\u221d", infty: "\u221e",
    Rightarrow: "\u21d2", Leftarrow: "\u21d0", Leftrightarrow: "\u21d4",
    to: "\u2192", rightarrow: "\u2192", leftarrow: "\u2190", mapsto: "\u21a6",
    "in": "\u2208", notin: "\u2209", subset: "\u2282", subseteq: "\u2286",
    cup: "\u222a", cap: "\u2229", emptyset: "\u2205", forall: "\u2200", exists: "\u2203",
    sum: "\u2211", prod: "\u220f", "int": "\u222b", partial: "\u2202", nabla: "\u2207",
    circ: "\u2218", degree: "\u00b0", ldots: "\u2026", cdots: "\u22ef", dots: "\u2026",
    alpha: "\u03b1", beta: "\u03b2", gamma: "\u03b3", delta: "\u03b4",
    epsilon: "\u03b5", varepsilon: "\u03b5", zeta: "\u03b6", eta: "\u03b7",
    theta: "\u03b8", iota: "\u03b9", kappa: "\u03ba", lambda: "\u03bb",
    mu: "\u03bc", nu: "\u03bd", xi: "\u03be", pi: "\u03c0", rho: "\u03c1",
    sigma: "\u03c3", tau: "\u03c4", phi: "\u03c6", varphi: "\u03c6",
    chi: "\u03c7", psi: "\u03c8", omega: "\u03c9",
    Gamma: "\u0393", Delta: "\u0394", Theta: "\u0398", Lambda: "\u039b",
    Pi: "\u03a0", Sigma: "\u03a3", Phi: "\u03a6", Psi: "\u03a8", Omega: "\u03a9",
    sqrt: "\u221a"
  }};

  function skipWs(s, pos) {{
    while (pos < s.length && /\\s/.test(s[pos])) pos++;
    return pos;
  }}

  function readTexArg(s, pos) {{
    pos = skipWs(s, pos);
    if (pos >= s.length) return {{ val: "", next: pos }};
    if (s[pos] === "{{") {{
      let depth = 0;
      const start = pos + 1;
      for (let i = pos; i < s.length; i++) {{
        if (s[i] === "\\\\") {{ i++; continue; }}
        if (s[i] === "{{") depth++;
        else if (s[i] === "}}") {{
          depth--;
          if (depth === 0) return {{ val: s.slice(start, i), next: i + 1 }};
        }}
      }}
      return {{ val: s.slice(start), next: s.length }};
    }}
    if (s[pos] === "\\\\") {{
      const m = s.slice(pos).match(/^\\\\[A-Za-z]+/);
      if (m) return {{ val: m[0], next: pos + m[0].length }};
    }}
    return {{ val: s[pos], next: pos + 1 }};
  }}

  function texToHtml(expr) {{
    const s = String(expr || "");
    let out = "";
    let i = 0;
    while (i < s.length) {{
      const ch = s[i];
      if (ch === "{{") {{
        const inner = readTexArg(s, i);
        out += texToHtml(inner.val);
        i = inner.next;
        continue;
      }}
      if (ch === "^" || ch === "_") {{
        const tag = ch === "^" ? "sup" : "sub";
        const cls = ch === "^" ? "m-sup" : "m-sub";
        const arg = readTexArg(s, i + 1);
        out += "<" + tag + ' class="' + cls + '">' + texToHtml(arg.val) + "</" + tag + ">";
        i = arg.next;
        continue;
      }}
      if (ch === "\\\\") {{
        if (i + 1 < s.length) {{
          const nxt = s[i + 1];
          if (nxt === "\\\\") {{ out += "<br>"; i += 2; continue; }}
          if (",;:!".indexOf(nxt) !== -1) {{ out += nxt === "!" ? "" : " "; i += 2; continue; }}
          if ("%{{}}$_&#".indexOf(nxt) !== -1) {{ out += esc(nxt); i += 2; continue; }}
        }}
        const mCmd = s.slice(i).match(/^\\\\([A-Za-z]+)/);
        if (mCmd) {{
          const cmd = mCmd[1];
          i += mCmd[0].length;
          if (cmd === "frac" || cmd === "dfrac" || cmd === "tfrac") {{
            const a = readTexArg(s, i);
            const b = readTexArg(s, a.next);
            out += '<span class="m-frac"><span class="m-num">' + texToHtml(a.val) + '</span><span class="m-den">' + texToHtml(b.val) + '</span></span>';
            i = b.next;
            continue;
          }}
          if (cmd === "sqrt") {{
            let rootIdx = "";
            let pos = skipWs(s, i);
            if (s[pos] === "[") {{
              const closeIdx = s.indexOf("]", pos + 1);
              if (closeIdx !== -1) {{
                rootIdx = '<sup class="m-sup">' + texToHtml(s.slice(pos + 1, closeIdx)) + "</sup>";
                pos = closeIdx + 1;
              }}
            }}
            const body = readTexArg(s, pos);
            out += '<span class="m-sqrt">' + rootIdx + '\u221a<span class="m-sqrt-body">' + texToHtml(body.val) + "</span></span>";
            i = body.next;
            continue;
          }}
          if (cmd === "text" || cmd === "textrm" || cmd === "mathrm" || cmd === "operatorname") {{
            const body = readTexArg(s, i);
            out += '<span style="font-family:var(--font-primary);">' + esc(body.val) + "</span>";
            i = body.next;
            continue;
          }}
          if (cmd === "mathbf" || cmd === "textbf" || cmd === "boldsymbol") {{
            const body = readTexArg(s, i);
            out += "<b>" + texToHtml(body.val) + "</b>";
            i = body.next;
            continue;
          }}
          if (cmd === "textit") {{
            const body = readTexArg(s, i);
            out += "<i>" + texToHtml(body.val) + "</i>";
            i = body.next;
            continue;
          }}
          if (cmd === "overline") {{
            const body = readTexArg(s, i);
            out += '<span style="border-top:1px solid currentColor;padding:0 1px;">' + texToHtml(body.val) + "</span>";
            i = body.next;
            continue;
          }}
          if (cmd === "left" || cmd === "right" || cmd === "displaystyle") {{
            continue;
          }}
          if (cmd === "quad" || cmd === "qquad") {{
            out += " &nbsp; ";
            continue;
          }}
          if (Object.prototype.hasOwnProperty.call(LATEX_SYMS, cmd)) {{
            out += LATEX_SYMS[cmd];
            continue;
          }}
          out += esc(cmd);
          continue;
        }}
      }}
      if (ch === "&") {{ out += " "; i++; continue; }}
      out += esc(ch);
      i++;
    }}
    return out;
  }}

  function looksLikeCurrency(inner) {{
    const s = String(inner || "").trim();
    if (!s) return true;
    const hasMath = /[\\\\^_={{}}+<>/]/.test(s);
    if (!hasMath && /^\\d/.test(s)) return true;
    if (!hasMath && s.split(/\\s+/).length >= 4) return true;
    return false;
  }}

  function renderLatex(expr, isBlock) {{
    const body = texToHtml(String(expr || "").trim());
    return isBlock
      ? '<div class="math-block">' + body + "</div>"
      : '<span class="math-inline">' + body + "</span>";
  }}

  function renderMd(raw) {{
    let src = String(raw || "");
    src = src.replace(/```anki_card_patch\\s*[\\s\\S]*?```/gi, "");
    let pendingPatch = false;
    if (/```anki_card_patch\\b/i.test(src)) {{
      src = src.replace(/```anki_card_patch[\\s\\S]*$/i, "");
      pendingPatch = true;
    }}

    const codeSlots = [];
    src = src.replace(/```([A-Za-z0-9_-]*)\\r?\\n([\\s\\S]*?)```/g, function(_, _lang, body) {{
      const idx = codeSlots.length;
      codeSlots.push("<pre><code>" + esc(String(body || "").replace(/\\r?\\n$/, "")) + "</code></pre>");
      return "@@CBCODE" + idx + "@@";
    }});

    const mathSlots = [];
    function stashMath(expr, isBlock) {{
      const idx = mathSlots.length;
      mathSlots.push(renderLatex(expr, isBlock));
      return "@@CBMATH" + idx + "@@";
    }}
    src = src.replace(/\\$\\$([\\s\\S]+?)\\$\\$/g, function(m, expr) {{
      return String(expr || "").trim() ? stashMath(expr, true) : m;
    }});
    src = src.replace(/\\\\\\[([\\s\\S]+?)\\\\\\]/g, function(m, expr) {{
      return String(expr || "").trim() ? stashMath(expr, true) : m;
    }});
    src = src.replace(/\\\\\\(([^)\\n]+?)\\\\\\)/g, function(m, expr) {{
      return String(expr || "").trim() ? stashMath(expr, false) : m;
    }});
    src = src.replace(/(?<![A-Za-z0-9\\\\$R])\\$(?!\\s)([^$\\n]+?)(?<!\\s)\\$(?!\\d)/g, function(m, expr) {{
      return looksLikeCurrency(expr) ? m : stashMath(expr, false);
    }});

    const lines = esc(src).split(/\\r?\\n/);
    const out = [];
    let listTag = null;
    let para = [];

    function flushPara() {{
      if (para.length) {{
        out.push("<p>" + para.join("<br>") + "</p>");
        para = [];
      }}
    }}
    function closeList() {{
      if (listTag) {{
        out.push("</" + listTag + ">");
        listTag = null;
      }}
    }}

    for (const line of lines) {{
      const s = line.trim();
      if (!s) {{
        flushPara();
        closeList();
        continue;
      }}
      if (/^(?:-{{3,}}|\\*{{3,}}|_{{3,}})$/.test(s)) {{
        flushPara();
        closeList();
        out.push("<hr>");
        continue;
      }}
      if (/^@@CBCODE\\d+@@$/.test(s)) {{
        flushPara();
        closeList();
        out.push(s);
        continue;
      }}
      if (/^@@CBMATH\\d+@@$/.test(s)) {{
        const mIdx = Number(s.slice(8, -2));
        if (mathSlots[mIdx] && mathSlots[mIdx].indexOf('class="math-block"') !== -1) {{
          flushPara();
          closeList();
          out.push(s);
          continue;
        }}
      }}
      if (s.startsWith("### ")) {{
        flushPara();
        closeList();
        out.push("<h4>" + inlineMd(s.slice(4)) + "</h4>");
        continue;
      }}
      if (s.startsWith("## ") || s.startsWith("# ")) {{
        flushPara();
        closeList();
        const title = s.startsWith("## ") ? s.slice(3) : s.slice(2);
        out.push("<h3>" + inlineMd(title) + "</h3>");
        continue;
      }}
      if (s.startsWith("&gt; ")) {{
        flushPara();
        closeList();
        out.push("<blockquote>" + inlineMd(s.slice(5)) + "</blockquote>");
        continue;
      }}
      const mUl = s.match(/^[-*]\\s+(.+)$/);
      if (mUl) {{
        flushPara();
        if (listTag !== "ul") {{
          closeList();
          listTag = "ul";
          out.push("<ul>");
        }}
        out.push("<li>" + inlineMd(mUl[1]) + "</li>");
        continue;
      }}
      const mOl = s.match(/^\\d+\\.\\s+(.+)$/);
      if (mOl) {{
        flushPara();
        if (listTag !== "ol") {{
          closeList();
          listTag = "ol";
          out.push("<ol>");
        }}
        out.push("<li>" + inlineMd(mOl[1]) + "</li>");
        continue;
      }}
      closeList();
      para.push(inlineMd(s));
    }}
    flushPara();
    closeList();

    let resHtml = out.join("");
    resHtml = resHtml.replace(/@@CBCODE(\\d+)@@/g, function(_, idx) {{
      return codeSlots[Number(idx)] || "";
    }});
    resHtml = resHtml.replace(/@@CBMATH(\\d+)@@/g, function(_, idx) {{
      return mathSlots[Number(idx)] || "";
    }});
    if (pendingPatch) {{
      resHtml += '<div class="patch-streaming">Preparando ajuste estruturado do card...</div>';
    }}
    return resHtml;
  }}

  function formatCardPreview(rawHtml) {{
    let txt = String(rawHtml || "");
    txt = txt.replace(/<img[^>]*>/gi, " [Imagem] ").replace(/\\[\\[IMG_\\d+\\]\\]/g, " [Imagem] ");
    txt = txt.replace(new RegExp("<(?:br|/p|/div|/li|/tr|/h[1-6])[^>]*>", "gi"), "\\n");
    txt = txt.replace(/<[^>]+>/g, " ");
    txt = txt
      .replace(/&nbsp;/g, " ")
      .replace(/&amp;/g, "&")
      .replace(/&lt;/g, "<")
      .replace(/&gt;/g, ">")
      .replace(/&quot;/g, '"')
      .replace(/&#39;/g, "'");
    txt = txt.replace(/[ \\t]+/g, " ").replace(/\\n[ \\t]+/g, "\\n").replace(/\\n{{3,}}/g, "\\n\\n").trim();
    return renderMd(txt);
  }}

  function renderPatchCard(msgId, patch) {{
    if (!patch) return "";
    state.patches[msgId] = patch;
    const parts = [];
    if (patch.front_html) {{
      parts.push('<div class="patch-section"><div class="patch-sec-label">Frente proposta</div><div class="patch-preview">' + formatCardPreview(patch.front_html) + "</div></div>");
    }}
    if (patch.back_html) {{
      parts.push('<div class="patch-section"><div class="patch-sec-label">Verso proposto</div><div class="patch-preview">' + formatCardPreview(patch.back_html) + "</div></div>");
    }}
    const imgInfo = patch.restored_images ? (" (" + patch.restored_images + " imagem(ns) preservada(s))") : "";
    return '<div class="patch-card" id="patch-' + esc(msgId) + '">'
      + '<div class="patch-head">'
      +   '<span class="patch-badge">Ajuste sugerido no card</span>'
      +   '<span class="patch-meta">' + esc((patch.front_html ? "Frente" : "") + (patch.front_html && patch.back_html ? " + " : "") + (patch.back_html ? "Verso" : "") + imgInfo) + "</span>"
      + "</div>"
      + '<div class="patch-summary">' + esc(patch.summary || "Reorganizar formatação e fórmulas.") + "</div>"
      + parts.join("")
      + '<div class="patch-actions" id="patch-actions-' + esc(msgId) + '">'
      +   '<button type="button" class="patch-btn-apply" data-apply-patch="' + esc(msgId) + '">' + SVG_CHECK + "<span>Aplicar no Card</span></button>"
      + "</div>"
      + "</div>";
  }}

  function renderSources(hits) {{
    if (!hits || !hits.length) return "";
    let h = '<div class="sources-wrap"><div class="sources-title">Fontes nos PDFs (' + hits.length + ')</div>';
    for (const item of hits) {{
      h += '<button type="button" class="source-card" data-pdf-path="' + esc(item.file_path) + '" data-pdf-page="' + esc(item.page) + '">'
        + '<div class="source-top">'
        + '<span class="source-name-wrap">' + SVG_PDF + '<span class="source-name">' + esc(item.filename) + '</span></span>'
        + '<span class="source-page">p. ' + esc(item.page) + '</span>'
        + '</div>'
        + '<div class="source-meta">' + esc(item.disciplina) + (item.course_folder ? ' · ' + esc(item.course_folder) : '') + '</div>'
        + '<div class="source-snip">' + esc(item.snippet) + '...</div>'
        + '</button>';
    }}
    h += '</div>';
    return h;
  }}

  function isNearBottom() {{
    return feed.scrollHeight - feed.scrollTop - feed.clientHeight < 64;
  }}

  function scrollBottom() {{
    feed.scrollTop = feed.scrollHeight;
  }}

  function renderEmptyState() {{
    const cardChips = state.hasCard
      ? '<button type="button" class="empty-chip" data-quick="explain">Explicar questão atual</button>'
        + '<button type="button" class="empty-chip" data-quick="fix">Corrigir formatação da questão</button>'
        + '<button type="button" class="empty-chip" data-quick="search">Trechos da questão nos PDFs</button>'
      : '<button type="button" class="empty-chip" data-quick-query="O que é taxa Selic e quem define?">O que é Taxa Selic?</button>'
        + '<button type="button" class="empty-chip" data-quick-query="Diferença entre PIX e TED no SPB">PIX vs TED</button>';

    feed.innerHTML =
      '<div class="empty-state">'
      + '<div class="empty-badge">' + SVG_SPARK + '</div>'
      + '<div class="empty-title">Cerebrum.IA Tutor</div>'
      + '<div class="empty-sub">Antigravity conectado a 1.160 PDFs (Bancários e TI). Consulte a questão atual ou pergunte direto.</div>'
      + '<div class="empty-chips">' + cardChips + '</div>'
      + '</div>';
  }}

  function updateChipLabel() {{
    const full = MODEL_LABELS[state.model] || state.model;
    modelChip.textContent = String(full).replace(/\\s*\\([^)]*\\)/, "");
  }}

  function setBusy(busy) {{
    state.busy = !!busy;
    statusDot.classList.toggle("busy", state.busy);
    statusDot.title = state.busy ? "Consultando Antigravity..." : "Pronto";
    btnSend.disabled = state.busy;
    btnReset.disabled = state.busy;
    pillExplain.disabled = state.busy;
    pillFix.disabled = state.busy;
  }}

  function autoResizeInput() {{
    promptInput.style.height = "auto";
    promptInput.style.height = Math.min(promptInput.scrollHeight, 110) + "px";
  }}

  function submitPrompt() {{
    const text = promptInput.value.trim();
    if (!text) return;
    if (state.busy && state.mode === "tutor") return;
    promptInput.value = "";
    autoResizeInput();
    if (state.mode === "pdf") {{
      sendBridge({{ action: "search_query", query: text }});
    }} else {{
      sendBridge({{ action: "ask", query: text }});
    }}
  }}

  function applyTheme(dark) {{
    state.dark = !!dark;
    document.body.classList.toggle("dark", state.dark);
    root.classList.toggle("dark", state.dark);
  }}

  window.CerebrumUI = {{
    setTheme: function(dark) {{
      applyTheme(dark);
    }},
    setCard: function(info) {{
      state.hasCard = !!(info && info.hasCard);
      state.cardDeck = (info && info.deck) || "";
      state.cardPreview = (info && info.preview) || "";
      cardDeck.textContent = state.cardDeck;
      cardPreview.textContent = state.cardPreview;
      cardBar.classList.toggle("visible", state.hasCard);
      if (feed.querySelector(".empty-state")) {{
        renderEmptyState();
      }}
      document.querySelectorAll("[data-save-id]").forEach((btn) => {{
        btn.disabled = !state.hasCard;
      }});
    }},
    setConfig: function(cfg) {{
      if (cfg && cfg.scope) {{
        state.scope = cfg.scope;
        scopeSelect.value = cfg.scope;
      }}
      if (cfg && cfg.model) {{
        state.model = cfg.model;
        modelSelect.value = cfg.model;
      }}
      updateChipLabel();
    }},
    beginTurn: function(data) {{
      const empty = feed.querySelector(".empty-state");
      if (empty) empty.remove();
      setBusy(true);

      if (data.userText) {{
        const uw = document.createElement("div");
        uw.className = "msg-user-wrap";
        const ub = document.createElement("div");
        ub.className = "msg-user";
        ub.textContent = data.userText;
        uw.appendChild(ub);
        feed.appendChild(uw);
      }}

      const aw = document.createElement("div");
      aw.className = "msg-assistant";
      aw.id = "msg-" + data.msgId;
      aw.innerHTML =
        '<div class="msg-body" id="body-' + esc(data.msgId) + '">'
        + '<div class="thinking"><span class="thinking-dots"><span></span><span></span><span></span></span>'
        + '<span>Consultando RAG e Antigravity...</span></div>'
        + '</div>'
        + '<div id="extra-' + esc(data.msgId) + '"></div>';
      feed.appendChild(aw);
      scrollBottom();
    }},
    onStream: function(msgId, partialText) {{
      const el = document.getElementById("body-" + msgId);
      if (!el) return;
      const stick = isNearBottom();
      el.innerHTML = renderMd(partialText);
      if (stick) scrollBottom();
    }},
    finishTurn: function(data) {{
      setBusy(false);
      const bodyEl = document.getElementById("body-" + data.msgId);
      const extraEl = document.getElementById("extra-" + data.msgId);
      if (!bodyEl || !extraEl) return;
      const stick = isNearBottom();

      if (data.ok) {{
        state.answers[data.msgId] = data.answer || "";
        bodyEl.innerHTML = renderMd(data.answer || "");
        const saveDisabled = state.hasCard ? "" : " disabled";
        const shortModel = String(MODEL_LABELS[data.model] || data.model || "").replace(/\\s*\\([^)]*\\)/, "");
        const patchHtml = data.cardPatch ? renderPatchCard(data.msgId, data.cardPatch) : "";
        extraEl.innerHTML =
          patchHtml
          + renderSources(data.sources || [])
          + '<div class="msg-footer">'
          + '<div class="msg-actions">'
          + '<button type="button" class="act-btn" data-save-id="' + esc(data.msgId) + '"' + saveDisabled + '>' + SVG_SAVE + '<span>Salvar no Verso</span></button>'
          + '<button type="button" class="act-btn" data-copy-id="' + esc(data.msgId) + '">' + SVG_COPY + '<span>Copiar</span></button>'
          + '</div>'
          + '<span class="model-tag">' + esc(shortModel) + '</span>'
          + '</div>';
      }} else {{
        bodyEl.innerHTML = '<div class="msg-error">Falha ao consultar Antigravity: ' + esc(data.error || "Erro desconhecido") + '</div>';
        extraEl.innerHTML = renderSources(data.sources || []);
      }}
      if (stick) scrollBottom();
    }},
    showPdfSearch: function(data) {{
      const empty = feed.querySelector(".empty-state");
      if (empty) empty.remove();
      const uw = document.createElement("div");
      uw.className = "msg-user-wrap";
      const ub = document.createElement("div");
      ub.className = "msg-user";
      ub.textContent = "PDFs: " + (data.query || "");
      uw.appendChild(ub);
      feed.appendChild(uw);

      const aw = document.createElement("div");
      aw.className = "msg-assistant";
      if (data.hits && data.hits.length) {{
        aw.innerHTML = renderSources(data.hits);
      }} else {{
        aw.innerHTML = '<div class="msg-body" style="color:var(--text-muted);">Nenhum trecho encontrado no índice RAG para essa busca.</div>';
      }}
      feed.appendChild(aw);
      scrollBottom();
    }},
    clearChat: function() {{
      state.answers = Object.create(null);
      state.patches = Object.create(null);
      setBusy(false);
      renderEmptyState();
    }},
    markSaved: function(msgId) {{
      const btn = document.querySelector('[data-save-id="' + msgId + '"]');
      if (!btn) return;
      btn.classList.add("saved");
      btn.innerHTML = SVG_CHECK + "<span>Salvo</span>";
    }},
    markPatchApplied: function(patchId) {{
      const wrap = document.getElementById("patch-actions-" + patchId);
      if (!wrap) return;
      wrap.innerHTML =
        '<button type="button" class="patch-btn-apply applied" disabled>' + SVG_CHECK + "<span>Aplicado no Card</span></button>"
        + '<button type="button" class="patch-btn-revert" data-revert-patch="' + esc(patchId) + '">Desfazer</button>';
    }},
    markPatchReverted: function(patchId) {{
      const wrap = document.getElementById("patch-actions-" + patchId);
      if (!wrap) return;
      wrap.innerHTML =
        '<button type="button" class="patch-btn-apply" data-apply-patch="' + esc(patchId) + '">' + SVG_CHECK + "<span>Aplicar no Card</span></button>";
    }},
  }};

  btnSettings.addEventListener("click", () => {{
    const open = drawer.classList.toggle("open");
    btnSettings.classList.toggle("active", open);
  }});
  modelChip.addEventListener("click", () => {{
    const open = drawer.classList.toggle("open");
    btnSettings.classList.toggle("active", open);
  }});
  btnReset.addEventListener("click", () => {{
    if (!state.busy) sendBridge({{ action: "reset" }});
  }});
  btnClose.addEventListener("click", () => sendBridge({{ action: "close" }}));

  scopeSelect.addEventListener("change", () => {{
    state.scope = scopeSelect.value;
    sendBridge({{ action: "set_config", scope: state.scope, model: state.model }});
  }});
  modelSelect.addEventListener("change", () => {{
    state.model = modelSelect.value;
    updateChipLabel();
    sendBridge({{ action: "set_config", scope: state.scope, model: state.model }});
  }});

  pillExplain.addEventListener("click", () => sendBridge({{ action: "explain_card" }}));
  pillFix.addEventListener("click", () => sendBridge({{ action: "fix_card" }}));
  pillSearch.addEventListener("click", () => sendBridge({{ action: "search_card" }}));

  modeTutor.addEventListener("click", () => {{
    state.mode = "tutor";
    modeTutor.classList.add("active");
    modePdf.classList.remove("active");
    promptInput.placeholder = "Pergunte sobre a questão, lei ou conceito...";
  }});
  modePdf.addEventListener("click", () => {{
    state.mode = "pdf";
    modePdf.classList.add("active");
    modeTutor.classList.remove("active");
    promptInput.placeholder = "Buscar termo ou artigo nos PDFs...";
  }});

  promptInput.addEventListener("input", autoResizeInput);
  promptInput.addEventListener("keydown", (e) => {{
    if (e.key === "Enter" && !e.shiftKey) {{
      e.preventDefault();
      submitPrompt();
    }}
  }});
  btnSend.addEventListener("click", submitPrompt);

  feed.addEventListener("click", (e) => {{
    const src = e.target.closest(".source-card");
    if (src) {{
      sendBridge({{
        action: "open_pdf",
        path: src.getAttribute("data-pdf-path") || "",
        page: Number(src.getAttribute("data-pdf-page") || "1"),
      }});
      return;
    }}
    const saveBtn = e.target.closest("[data-save-id]");
    if (saveBtn) {{
      const msgId = saveBtn.getAttribute("data-save-id");
      sendBridge({{ action: "save_verso", msgId: msgId }});
      return;
    }}
    const copyBtn = e.target.closest("[data-copy-id]");
    if (copyBtn) {{
      const msgId = copyBtn.getAttribute("data-copy-id");
      const txt = state.answers[msgId] || "";
      if (txt && navigator.clipboard && navigator.clipboard.writeText) {{
        navigator.clipboard.writeText(txt).then(() => {{
          copyBtn.innerHTML = SVG_CHECK + "<span>Copiado</span>";
          setTimeout(() => {{
            copyBtn.innerHTML = SVG_COPY + "<span>Copiar</span>";
          }}, 1500);
        }}).catch(() => {{}});
      }}
      return;
    }}
    const applyBtn = e.target.closest("[data-apply-patch]");
    if (applyBtn) {{
      const pid = applyBtn.getAttribute("data-apply-patch");
      if (pid) sendBridge({{ action: "apply_card_patch", patchId: pid }});
      return;
    }}
    const revertBtn = e.target.closest("[data-revert-patch]");
    if (revertBtn) {{
      const pid = revertBtn.getAttribute("data-revert-patch");
      if (pid) sendBridge({{ action: "revert_card_patch", patchId: pid }});
      return;
    }}
    const qBtn = e.target.closest("[data-quick]");
    if (qBtn) {{
      const act = qBtn.getAttribute("data-quick");
      if (act === "explain") sendBridge({{ action: "explain_card" }});
      if (act === "fix") sendBridge({{ action: "fix_card" }});
      if (act === "search") sendBridge({{ action: "search_card" }});
      return;
    }}
    const qqBtn = e.target.closest("[data-quick-query]");
    if (qqBtn) {{
      const q = qqBtn.getAttribute("data-quick-query") || "";
      if (q) sendBridge({{ action: "ask", query: q }});
    }}
  }});

  applyTheme(state.dark);
  updateChipLabel();
  renderEmptyState();

  (function waitPycmd(tries) {{
    if (typeof pycmd === "function") {{
      sendBridge({{ action: "ready" }});
      return;
    }}
    if (tries > 0) {{
      setTimeout(() => waitPycmd(tries - 1), 60);
    }}
  }})(50);
}})();
</script>
"""
    return head_html, body_html
