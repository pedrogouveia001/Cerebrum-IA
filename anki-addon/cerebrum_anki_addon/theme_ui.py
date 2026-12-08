"""Tema baseado no Design System do Cerebrum.IA (claro/escuro) e Markdown para Desktop e Verso."""

from __future__ import annotations

import html
import re


def is_night_mode() -> bool:
    """Detecta de forma segura se o Anki esta com tema escuro ativo."""
    try:
        from aqt.theme import theme_manager

        return bool(getattr(theme_manager, "night_mode", False))
    except Exception:
        return False


def build_minimal_dock_qss(dark: bool) -> str:
    """QSS minimo escopado ao QDockWidget seguindo o Design System Cerebrum.IA."""
    border = "rgba(255, 255, 255, 0.08)" if dark else "rgba(0, 0, 0, 0.10)"
    bg = "hsl(222, 47%, 9%)" if dark else "hsl(210, 30%, 96%)"
    return f"""
#CerebrumRagTutorDock {{
    background: {bg};
    border-left: 1px solid {border};
}}
"""


_INLINE_MATH_RE = re.compile(
    r"(?<![A-Za-z0-9\\$R])\$(?!\s)([^$\n]+?)(?<!\s)\$(?!\d)"
)
_BLOCK_MATH_RE = re.compile(r"\$\$([\s\S]+?)\$\$")


def _looks_like_currency(expr: str) -> bool:
    s = expr.strip()
    if not s:
        return True
    has_math_signal = any(ch in s for ch in ("\\", "^", "_", "=", "{", "}", "+", "<", ">", "/"))
    if not has_math_signal and re.match(r"^\d", s):
        return True
    if not has_math_signal and len(s.split()) >= 4:
        return True
    return False


def _protect_math_for_anki(raw: str) -> tuple[str, list[str]]:
    """Extrai $$...$$ e $...$ (nao monetario) convertendo para \\[...\\] e \\(...\\) do MathJax do Anki."""
    slots: list[str] = []

    def stash(mj_text: str) -> str:
        idx = len(slots)
        slots.append(mj_text)
        return f"@@CBMATH{idx}@@"

    def repl_block(m: re.Match[str]) -> str:
        inner = m.group(1).strip()
        if not inner:
            return m.group(0)
        return stash(f'<div style="margin:6px 0;text-align:center;">\\[{inner}\\]</div>')

    text = _BLOCK_MATH_RE.sub(repl_block, raw or "")

    def repl_bracket_block(m: re.Match[str]) -> str:
        inner = m.group(1).strip()
        if not inner:
            return m.group(0)
        return stash(f'<div style="margin:6px 0;text-align:center;">\\[{inner}\\]</div>')

    text = re.sub(r"\\\[([\s\S]+?)\\\]", repl_bracket_block, text)

    def repl_paren_inline(m: re.Match[str]) -> str:
        inner = m.group(1).strip()
        if not inner:
            return m.group(0)
        return stash(f"\\({inner}\\)")

    text = re.sub(r"\\\(([^)\n]+?)\\\)", repl_paren_inline, text)

    def repl_inline(m: re.Match[str]) -> str:
        inner = m.group(1).strip()
        if _looks_like_currency(inner):
            return m.group(0)
        return stash(f"\\({inner}\\)")

    text = _INLINE_MATH_RE.sub(repl_inline, text)
    return text, slots


def _format_inline_markdown(escaped_line: str, code_bg: str) -> str:
    text = re.sub(
        r"`([^`]+)`",
        lambda m: (
            f'<code style="background:{code_bg};padding:1px 5px;border-radius:4px;'
            f'font-family:Consolas,monospace;font-size:12px;">{m.group(1)}</code>'
        ),
        escaped_line,
    )
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)", r"<i>\1</i>", text)
    return text


def render_markdown_html(text: str, dark: bool = False) -> str:
    """Converte Markdown + LaTeX para HTML seguro com MathJax nativo \\[...\\]/\\(...\\) para salvar no Verso."""
    accent = "#8b5cf6" if dark else "#6d4aff"
    border = "rgba(255, 255, 255, 0.12)" if dark else "rgba(0, 0, 0, 0.12)"
    muted = "#a1a1aa" if dark else "#4b5563"
    code_bg = "rgba(255, 255, 255, 0.08)" if dark else "rgba(139, 92, 246, 0.08)"

    cleaned = re.sub(r"```anki_card_patch\s*[\s\S]*?```", "", text or "", flags=re.I)
    escaped = html.escape(cleaned)
    protected, math_slots = _protect_math_for_anki(escaped)

    code_blocks: list[str] = []

    def stash_code(m: re.Match[str]) -> str:
        idx = len(code_blocks)
        body = m.group(1).strip("\r\n")
        code_blocks.append(
            f'<pre style="margin:6px 0;padding:8px 10px;border-radius:6px;background:{code_bg};'
            f'overflow-x:auto;font-family:Consolas,monospace;font-size:12px;"><code>{body}</code></pre>'
        )
        return f"@@CBCODE{idx}@@"

    protected = re.sub(r"```[A-Za-z0-9_-]*\r?\n([\s\S]*?)```", stash_code, protected)

    lines = protected.splitlines()
    out: list[str] = []
    list_tag: str | None = None
    para_lines: list[str] = []

    def flush_para() -> None:
        if para_lines:
            out.append(f'<p style="margin:4px 0 8px 0;">{"<br>".join(para_lines)}</p>')
            para_lines.clear()

    def close_list() -> None:
        nonlocal list_tag
        if list_tag:
            out.append(f"</{list_tag}>")
            list_tag = None

    for raw in lines:
        stripped = raw.strip()
        if not stripped:
            flush_para()
            close_list()
            continue

        if re.match(r"^(?:-{3,}|\*{3,}|_{3,})$", stripped):
            flush_para()
            close_list()
            out.append(f'<hr style="border:none;border-top:1px solid {border};margin:8px 0;">')
            continue

        if re.match(r"^@@CBCODE\d+@@$", stripped):
            flush_para()
            close_list()
            out.append(stripped)
            continue

        if stripped.startswith("### "):
            flush_para()
            close_list()
            out.append(
                f'<h4 style="margin:10px 0 4px 0;font-size:13px;font-weight:700;color:{accent};">'
                f"{_format_inline_markdown(stripped[4:], code_bg)}</h4>"
            )
            continue

        if stripped.startswith("## ") or stripped.startswith("# "):
            flush_para()
            close_list()
            title_txt = stripped[3:] if stripped.startswith("## ") else stripped[2:]
            out.append(
                f'<h3 style="margin:10px 0 5px 0;font-size:14px;font-weight:700;color:{accent};">'
                f"{_format_inline_markdown(title_txt, code_bg)}</h3>"
            )
            continue

        if stripped.startswith("&gt; "):
            flush_para()
            close_list()
            out.append(
                f'<blockquote style="margin:6px 0;padding:4px 8px;border-left:3px solid {border};'
                f'color:{muted};">{_format_inline_markdown(stripped[5:], code_bg)}</blockquote>'
            )
            continue

        m_ul = re.match(r"^[-*]\s+(.+)$", stripped)
        if m_ul:
            flush_para()
            if list_tag != "ul":
                close_list()
                list_tag = "ul"
                out.append('<ul style="margin:4px 0 8px 18px;padding:0;">')
            out.append(f'<li style="margin:2px 0;">{_format_inline_markdown(m_ul.group(1), code_bg)}</li>')
            continue

        m_ol = re.match(r"^\d+\.\s+(.+)$", stripped)
        if m_ol:
            flush_para()
            if list_tag != "ol":
                close_list()
                list_tag = "ol"
                out.append('<ol style="margin:4px 0 8px 18px;padding:0;">')
            out.append(f'<li style="margin:2px 0;">{_format_inline_markdown(m_ol.group(1), code_bg)}</li>')
            continue

        close_list()
        para_lines.append(_format_inline_markdown(stripped, code_bg))

    flush_para()
    close_list()

    joined = "".join(out)
    for idx, block in enumerate(code_blocks):
        joined = joined.replace(f"@@CBCODE{idx}@@", block)
    for idx, mj in enumerate(math_slots):
        joined = joined.replace(f"@@CBMATH{idx}@@", mj)
    return joined


_CLEAN_VARS_CSS = """
@import url('https://fonts.googleapis.com/css2?family=Outfit:wght@400;500;600;700&display=swap');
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
    --color-info: hsl(195, 80%, 40%);
    --text-main: hsl(222, 47%, 11%);
    --text-muted: hsl(215, 20%, 40%);
    --border-color: rgba(15, 23, 42, 0.08);
    --shadow-card: 0 10px 30px -10px rgba(15, 23, 42, 0.09);
    --canvas: var(--bg-base);
    --canvas-elevated: var(--bg-surface);
}
:root.night-mode,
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
    --color-info: hsl(195, 89%, 55%);
    --text-main: hsl(210, 40%, 98%);
    --text-muted: hsl(215, 25%, 72%);
    --border-color: rgba(255, 255, 255, 0.08);
    --shadow-card: 0 15px 34px -10px rgba(0, 0, 0, 0.45);
    --canvas: var(--bg-base);
    --canvas-elevated: var(--bg-surface);
}
"""

_TOOLBAR_CSS = _CLEAN_VARS_CSS + """
html, body {
    background: var(--bg-base) !important;
    margin: 0 !important;
    padding: 0 !important;
    overflow: hidden !important;
}
body.fancy {
    margin: 0 !important;
    padding: 0 !important;
}
.header {
    display: grid !important;
    grid-template-columns: 1fr auto 1fr !important;
    align-items: center !important;
    width: 100% !important;
    padding: 0 !important;
    margin: 0 !important;
    background: var(--bg-base) !important;
    border-bottom: none !important;
}
.header .left-tray {
    grid-column: 1 !important;
    justify-self: start !important;
    min-width: 0 !important;
    width: auto !important;
    padding: 0 !important;
    margin: 0 !important;
}
.header .right-tray {
    grid-column: 3 !important;
    justify-self: end !important;
    min-width: 0 !important;
    width: auto !important;
    padding: 0 !important;
    margin: 0 !important;
}
body.fancy .toolbar,
body.fancy:not(.flat) .toolbar {
    grid-column: 2 !important;
    justify-self: center !important;
    display: inline-flex !important;
    align-items: center !important;
    justify-content: center !important;
    width: fit-content !important;
    margin: 6px 0 2px 0 !important;
    padding: 3px 6px !important;
    border-radius: 999px !important;
    background: var(--bg-surface) !important;
    border: 1px solid var(--border-color) !important;
    box-shadow: 0 4px 16px -4px rgba(15, 23, 42, 0.10) !important;
    backdrop-filter: none !important;
}
:root.night-mode body.fancy .toolbar,
:root.night-mode body.fancy:not(.flat) .toolbar,
body.nightMode.fancy .toolbar,
body.nightMode.fancy:not(.flat) .toolbar {
    box-shadow: 0 8px 24px -4px rgba(0, 0, 0, 0.45) !important;
}
body.fancy .hitem,
body.fancy:not(.flat) .hitem {
    font-family: var(--font-primary) !important;
    font-size: 13.5px !important;
    font-weight: 500 !important;
    color: var(--text-muted) !important;
    background: transparent !important;
    border: none !important;
    border-radius: 999px !important;
    padding: 5px 14px !important;
    margin: 0 1px !important;
    box-shadow: none !important;
    text-decoration: none !important;
    transition: background-color 140ms ease, color 140ms ease;
}
body.fancy .hitem:first-child,
body.fancy:not(.flat) .hitem:first-child {
    padding-left: 14px !important;
}
body.fancy .hitem:last-child,
body.fancy:not(.flat) .hitem:last-child {
    padding-right: 14px !important;
}
body.fancy .hitem:hover,
body.fancy:not(.flat) .hitem:hover {
    background: var(--bg-card-row-hover) !important;
    color: var(--text-main) !important;
    border: none !important;
    text-decoration: none !important;
}
body.fancy .hitem#cerebrum_rag,
body.fancy:not(.flat) .hitem#cerebrum_rag,
#cerebrum_rag {
    background: var(--color-primary-soft) !important;
    color: var(--color-primary) !important;
    font-weight: 600 !important;
    margin-left: 4px !important;
    padding: 5px 15px !important;
}
body.fancy .hitem#cerebrum_rag:hover,
body.fancy:not(.flat) .hitem#cerebrum_rag:hover,
#cerebrum_rag:hover {
    background: var(--color-primary) !important;
    color: #ffffff !important;
}
body.fancy .hitem#cerebrum_analytics,
body.fancy:not(.flat) .hitem#cerebrum_analytics,
#cerebrum_analytics {
    color: var(--color-info) !important;
    font-weight: 600 !important;
}
body.fancy .hitem#cerebrum_analytics:hover,
body.fancy:not(.flat) .hitem#cerebrum_analytics:hover,
#cerebrum_analytics:hover {
    background: rgba(56, 189, 248, 0.14) !important;
    color: var(--color-info) !important;
}
body.fancy .hitem#cerebrum_simulados,
body.fancy:not(.flat) .hitem#cerebrum_simulados,
#cerebrum_simulados {
    color: var(--color-success) !important;
    font-weight: 600 !important;
}
body.fancy .hitem#cerebrum_simulados:hover,
body.fancy:not(.flat) .hitem#cerebrum_simulados:hover,
#cerebrum_simulados:hover {
    background: var(--color-success-soft) !important;
    color: var(--color-success) !important;
}
body.fancy .hitem#cerebrum_theme,
body.fancy:not(.flat) .hitem#cerebrum_theme,
#cerebrum_theme {
    display: inline-flex !important;
    align-items: center !important;
    justify-content: center !important;
    width: 30px !important;
    height: 30px !important;
    padding: 0 !important;
    margin-left: 4px !important;
    border-radius: 999px !important;
    color: var(--text-muted) !important;
}
body.fancy .hitem#cerebrum_theme:hover,
body.fancy:not(.flat) .hitem#cerebrum_theme:hover,
#cerebrum_theme:hover {
    background: var(--bg-card-row-hover) !important;
    color: var(--color-primary) !important;
}
#cerebrum_theme svg {
    display: block !important;
}
"""

_DECK_BROWSER_CSS = _CLEAN_VARS_CSS + """
html, body {
    background: var(--bg-base) !important;
    color: var(--text-main) !important;
    font-family: var(--font-primary) !important;
    margin: 14px 16px 20px 16px !important;
}
.fancy table,
table {
    border-collapse: separate !important;
    border-spacing: 0 !important;
    width: min(860px, 94vw) !important;
    max-width: 860px !important;
    background: var(--bg-surface) !important;
    border: 1px solid var(--border-color) !important;
    border-radius: 18px !important;
    padding: 14px 16px !important;
    box-shadow: 0 10px 30px -10px rgba(15, 23, 42, 0.08) !important;
}
:root.night-mode .fancy table,
:root.night-mode table,
body.nightMode .fancy table,
body.nightMode table {
    box-shadow: 0 15px 30px -10px rgba(0, 0, 0, 0.45) !important;
}
th {
    font-size: 11.5px !important;
    font-weight: 600 !important;
    text-transform: uppercase !important;
    letter-spacing: 0.05em !important;
    color: var(--text-muted) !important;
    padding: 4px 14px 10px 14px !important;
    border-bottom: 1px solid var(--border-color) !important;
}
tr.top-level-drag-row td {
    height: 6px !important;
    padding: 0 !important;
    border: none !important;
    background: transparent !important;
}
.fancy tr.deck td,
tr.deck td {
    padding: 10px 14px !important;
    border-bottom: none !important;
    vertical-align: middle !important;
    transition: background-color 120ms ease;
}
.current td {
    background: var(--color-primary-soft) !important;
}
tr.deck:hover:not(.top-level-drag-row) td {
    background: var(--bg-card-row-hover) !important;
}
.current td:first-child,
tr.deck:hover:not(.top-level-drag-row) td:first-child {
    border-top-left-radius: 11px !important;
    border-bottom-left-radius: 11px !important;
}
.current td:last-child,
tr.deck:hover:not(.top-level-drag-row) td:last-child {
    border-top-right-radius: 11px !important;
    border-bottom-right-radius: 11px !important;
}
a.deck {
    font-weight: 500 !important;
    color: var(--text-main) !important;
    text-decoration: none !important;
}
a.deck:hover {
    color: var(--color-primary) !important;
    text-decoration: none !important;
}
.zero-count {
    opacity: 0.32 !important;
}
.new-count {
    color: var(--color-info) !important;
    font-weight: 600 !important;
}
.learn-count {
    color: var(--color-warning) !important;
    font-weight: 600 !important;
}
.review-count {
    color: var(--color-success) !important;
    font-weight: 600 !important;
}
.gears {
    opacity: 0.5 !important;
}
.gears:hover {
    opacity: 1 !important;
}
"""

_DECK_BOTTOM_CSS = _CLEAN_VARS_CSS + """
html, body {
    background: var(--bg-base) !important;
    color: var(--text-main) !important;
    font-family: var(--font-primary) !important;
}
#outer {
    border-top: none !important;
    background: transparent !important;
}
#header {
    padding: 8px 12px 14px 12px !important;
    border-bottom: 0 !important;
}
.fancy button,
button {
    font-family: var(--font-primary) !important;
    font-size: 13px !important;
    font-weight: 500 !important;
    background: var(--bg-surface) !important;
    color: var(--text-main) !important;
    border: 1px solid var(--border-color) !important;
    border-radius: 999px !important;
    padding: 7px 18px !important;
    margin: 0 5px !important;
    box-shadow: 0 2px 8px -2px rgba(15, 23, 42, 0.07) !important;
    transition: all 140ms ease;
}
.fancy button:hover,
button:hover {
    background: var(--bg-card-row-hover) !important;
    border-color: var(--color-primary) !important;
    color: var(--color-primary) !important;
    box-shadow: 0 4px 12px -3px rgba(139, 92, 246, 0.18) !important;
}
"""

_OVERVIEW_CSS = _CLEAN_VARS_CSS + """
html, body {
    font-family: var(--font-primary) !important;
    background: var(--bg-base) !important;
    color: var(--text-main) !important;
}
button#study {
    background: var(--color-primary) !important;
    color: #ffffff !important;
    border: none !important;
    border-radius: 999px !important;
    padding: 10px 28px !important;
    font-size: 14px !important;
    font-weight: 600 !important;
    cursor: pointer !important;
    box-shadow: 0 6px 18px -4px rgba(139, 92, 246, 0.40) !important;
    transition: background-color 140ms ease, box-shadow 140ms ease;
}
button#study:hover {
    background: var(--color-primary-hover) !important;
}
"""

_REVIEWER_BOTTOM_CSS = _CLEAN_VARS_CSS + """
html, body {
    background: var(--bg-base) !important;
    font-family: var(--font-primary) !important;
}
#outer {
    border-top: 1px solid var(--border-color) !important;
}
td.stat {
    width: 33% !important;
    white-space: nowrap !important;
}
td#middle {
    width: 34% !important;
}
button,
.btn {
    font-family: var(--font-primary) !important;
    border-radius: 999px !important;
    font-weight: 600 !important;
    padding: 5px 16px !important;
    cursor: pointer !important;
    transition: background-color 120ms ease, border-color 120ms ease, color 120ms ease;
}
#cbExplainBtn {
    background: var(--color-primary-soft) !important;
    color: var(--color-primary) !important;
    border: 1px solid rgba(139, 92, 246, 0.30) !important;
    margin: 9px 4px !important;
}
#cbExplainBtn:hover {
    background: var(--color-primary) !important;
    color: #ffffff !important;
    border-color: var(--color-primary) !important;
}
#cbPdfBtn {
    background: rgba(46, 204, 113, 0.12) !important;
    color: var(--color-success) !important;
    border: 1px solid rgba(46, 204, 113, 0.30) !important;
    margin: 9px 4px !important;
}
#cbPdfBtn:hover {
    background: var(--color-success) !important;
    color: #ffffff !important;
    border-color: var(--color-success) !important;
}
#ansbut {
    background: var(--color-primary) !important;
    color: #ffffff !important;
    border-color: var(--color-primary) !important;
    padding: 6px 24px !important;
    box-shadow: 0 4px 14px -3px rgba(139, 92, 246, 0.35) !important;
}
#ansbut:hover {
    background: var(--color-primary-hover) !important;
}
button[onclick*="ease1"]:hover,
#ease1:hover {
    background: rgba(239, 68, 68, 0.14) !important;
    border-color: var(--color-danger) !important;
}
button[onclick*="ease2"]:hover,
#ease2:hover {
    background: rgba(249, 115, 22, 0.14) !important;
    border-color: var(--color-warning) !important;
}
button[onclick*="ease3"]:hover,
#ease3:hover {
    background: rgba(56, 189, 248, 0.14) !important;
    border-color: var(--color-info) !important;
}
button[onclick*="ease4"]:hover,
#ease4:hover {
    background: rgba(46, 204, 113, 0.14) !important;
    border-color: var(--color-success) !important;
}
"""

_REVIEWER_CSS = _CLEAN_VARS_CSS + """
html, body, .card {
    background: var(--bg-base) !important;
    color: var(--text-main) !important;
    font-family: var(--font-primary) !important;
}
#qa {
    max-width: 860px !important;
    margin: 18px auto 34px auto !important;
    padding: 26px 32px !important;
    background: var(--bg-surface) !important;
    border: 1px solid var(--border-color) !important;
    border-radius: 18px !important;
    box-shadow: var(--shadow-card) !important;
    text-align: left !important;
    font-size: 16px !important;
    line-height: 1.65 !important;
    box-sizing: border-box !important;
}
#qa div, #qa p, #qa li {
    text-align: left !important;
}
#qa img {
    max-width: 100% !important;
    max-height: 440px !important;
    height: auto !important;
    border-radius: 10px !important;
    margin: 12px auto !important;
    display: block !important;
}
#qa hr#answer {
    border: none !important;
    border-top: 1px dashed var(--border-color) !important;
    margin: 22px 0 !important;
}
.cb-card-header {
    display: flex !important;
    flex-wrap: wrap !important;
    align-items: center !important;
    gap: 8px !important;
    margin-bottom: 16px !important;
    padding-bottom: 12px !important;
    border-bottom: 1px solid var(--border-color) !important;
}
.cb-disc-pill {
    font-size: 12px !important;
    font-weight: 600 !important;
    color: var(--color-primary) !important;
    background: var(--color-primary-soft) !important;
    padding: 3px 10px !important;
    border-radius: 999px !important;
}
.cb-topic-pill {
    font-size: 12px !important;
    font-weight: 500 !important;
    color: var(--text-muted) !important;
    background: var(--bg-card-row) !important;
    border: 1px solid var(--border-color) !important;
    padding: 3px 10px !important;
    border-radius: 999px !important;
}
.cb-opt-row {
    display: flex !important;
    align-items: flex-start !important;
    gap: 12px !important;
    padding: 10px 14px !important;
    margin: 9px 0 !important;
    border-radius: 12px !important;
    background: var(--bg-card-row) !important;
    border: 1px solid var(--border-color) !important;
    transition: border-color 120ms ease, background-color 120ms ease;
}
.cb-opt-row:hover {
    background: var(--bg-card-row-hover) !important;
    border-color: rgba(139, 92, 246, 0.30) !important;
}
.cb-opt-badge {
    width: 26px !important;
    height: 26px !important;
    min-width: 26px !important;
    border-radius: 8px !important;
    background: var(--color-primary-soft) !important;
    color: var(--color-primary) !important;
    font-weight: 700 !important;
    font-size: 13.5px !important;
    display: inline-flex !important;
    align-items: center !important;
    justify-content: center !important;
    margin-top: 1px !important;
}
.cb-opt-badge * {
    color: inherit !important;
    font-weight: inherit !important;
}
.cb-opt-text {
    flex: 1 !important;
    min-width: 0 !important;
    line-height: 1.55 !important;
}
#qa .cerebrum-pdf-ref {
    margin-top: 16px !important;
    padding: 10px 14px !important;
    border: 1px solid rgba(46, 204, 113, 0.25) !important;
    border-top: 1px solid rgba(46, 204, 113, 0.25) !important;
    border-radius: 10px !important;
    background: var(--color-success-soft) !important;
    font-size: 12.5px !important;
    color: var(--text-main) !important;
}
#qa .cerebrum-pdf-ref a {
    color: var(--color-success) !important;
    font-weight: 600 !important;
    text-decoration: none !important;
}
#qa .cerebrum-pdf-ref a:hover {
    text-decoration: underline !important;
}
"""


def get_reviewer_enhancer_script() -> str:
    """Script idempotente que limpa lixo HTML de scraping e formata alternativas A-E no #qa."""
    return """
<script>
(function() {
  var _busy = false;
  function enhanceReviewerCard() {
    if (_busy) return;
    var qa = document.getElementById("qa");
    if (!qa) return;
    _busy = true;
    try {
      qa.querySelectorAll("i:empty").forEach(function(el) {
        var p = el.parentElement;
        el.remove();
        if (p && p.tagName === "DIV" && p.children.length === 0 && !p.textContent.trim()) {
          p.remove();
        }
      });

      var divs = qa.querySelectorAll("div");
      for (var k = 0; k < divs.length; k++) {
        var row = divs[k];
        if (!row || row.dataset.cbOpt === "1") continue;
        if (row.closest(".cb-card-header, .cerebrum-tutor-note, .cerebrum-pdf-ref, .cb-opt-row")) continue;
        if (row.children.length !== 2) continue;
        var c0 = row.children[0];
        var c1 = row.children[1];
        if (!c0 || !c1) continue;
        var letter = (c0.textContent || "").trim();
        if (!/^[A-E]$/.test(letter)) continue;
        if (c0.querySelector("img, table, ul, ol")) continue;
        var bodyTxt = (c1.textContent || "").trim();
        if (!bodyTxt && !c1.querySelector("img")) continue;
        if (/^[A-E]$/.test(bodyTxt)) continue;

        row.dataset.cbOpt = "1";
        row.classList.add("cb-opt-row");
        c0.className = "cb-opt-badge";
        c0.removeAttribute("style");
        c0.querySelectorAll("[style]").forEach(function(s) {
          s.style.color = "";
          s.style.backgroundColor = "";
        });
        c1.classList.add("cb-opt-text");
      }
    } finally {
      _busy = false;
    }
  }

  function initObserver() {
    enhanceReviewerCard();
    var target = document.getElementById("qa") || document.body;
    if (!target || target.dataset.cbObserved === "1") return;
    target.dataset.cbObserved = "1";
    var obs = new MutationObserver(function() {
      enhanceReviewerCard();
    });
    obs.observe(target, { childList: true, subtree: true });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initObserver);
  } else {
    initObserver();
  }
})();
</script>
"""


def get_webview_clean_css(context_name: str) -> str:
    """Retorna CSS no padrao Cerebrum.IA para as telas Desktop e Revisor."""
    if context_name in ("TopToolbar", "Toolbar"):
        return _TOOLBAR_CSS
    if context_name == "DeckBrowser":
        return _DECK_BROWSER_CSS
    if context_name in ("DeckBrowserBottomBar", "OverviewBottomBar", "BottomToolbar"):
        return _DECK_BOTTOM_CSS
    if context_name == "Overview":
        return _OVERVIEW_CSS
    if context_name == "ReviewerBottomBar":
        return _REVIEWER_BOTTOM_CSS
    if context_name == "Reviewer":
        return _REVIEWER_CSS
    return ""
