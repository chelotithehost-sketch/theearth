"""Themes + tiny HTML chart helpers. No JavaScript, no images, no chart library: bars, columns and ranges are
plain CSS so the app stays light and every chart follows the active theme."""
from __future__ import annotations

import html

THEMES = {
    "Light": dict(bg="#f4f6fb", card="#ffffff", tx="#18202e", dim="#5f6d84", scheme="light", ac="#1f6feb", bd="#dde3ee", ok="#16875a", warn="#a86a00", bad="#cc3a3a"),
    "Midmorning": dict(bg="#fbf2e1", card="#fffaf0", tx="#392d1a", dim="#7a6746", scheme="light", ac="#c0661a", bd="#ead9b8", ok="#3e7f3a", warn="#a86a00", bad="#b5412b"),
    "Night": dict(bg="#0a1020", card="#121b30", tx="#dce6f7", dim="#8b9cba", scheme="dark", ac="#6aa9ff", bd="#22304f", ok="#3ddc97", warn="#f2c55c", bad="#ff7a6b"),
    "Dark": dict(bg="#0f0f10", card="#1a1a1c", tx="#ececee", dim="#9b9ba1", scheme="dark", ac="#3ddc97", bd="#2b2b2f", ok="#3ddc97", warn="#f2c55c", bad="#ff6b5e"),
}

_CSS = """<style>
.stApp{/*VARS*/}
:root{/*VARS*/color-scheme:var(--scheme)}
html,body,.stApp,[data-testid="stApp"],[data-testid="stAppViewContainer"],[data-testid="stMain"],[data-testid="stMainBlockContainer"],.main,section.main,[data-testid="stBottom"],[data-testid="stBottomBlockContainer"]{background:var(--bg) !important;color:var(--tx)}
[data-testid="stHeader"],[data-testid="stToolbar"]{background:transparent !important}
[data-testid="stHeader"]{pointer-events:none}[data-testid="stToolbar"],[data-testid="stToolbar"] *{pointer-events:auto}
[data-testid="stAlert"]{background:var(--card) !important;border:1px solid var(--bd);border-radius:12px}[data-testid="stAlert"] *{color:var(--tx) !important}
[data-testid="stCode"],[data-testid="stCodeBlock"],.stApp pre{background:var(--card) !important;border:1px solid var(--bd);border-radius:10px}.stApp pre *,.stApp code{color:var(--tx) !important;background:transparent !important}
[data-testid="stSpinner"] *{color:var(--dim) !important}
.block-container{max-width:1180px;padding-top:4rem !important;padding-bottom:3rem}
.stApp h1,.stApp h2,.stApp h3,.stApp h4,.stApp h5,.stApp label,.stApp [data-testid="stMarkdownContainer"] p,.stApp [data-testid="stMarkdownContainer"] li{color:var(--tx) !important}
.stApp [data-testid="stCaptionContainer"],.stApp [data-testid="stCaptionContainer"] *{color:var(--dim) !important}
.stApp a{color:var(--ac)}
.stTextInput input,.stTextArea textarea,.stNumberInput input,[data-baseweb="select"]>div,[data-baseweb="input"],[data-baseweb="base-input"]{background:var(--card) !important;color:var(--tx) !important;border-color:var(--bd) !important}
[data-baseweb="select"] *,[data-baseweb="tag"] *{color:var(--tx) !important}
[data-baseweb="popover"] ul,[data-baseweb="menu"]{background:var(--card) !important}
[data-baseweb="popover"] li,[data-baseweb="popover"] li *{color:var(--tx) !important}
.stButton>button,.stDownloadButton>button,[data-testid="stBaseLinkButton-secondary"]{background:var(--card);color:var(--tx) !important;border:1px solid var(--bd);border-radius:10px}
.stButton>button:hover,[data-testid="stBaseLinkButton-secondary"]:hover{border-color:var(--ac);color:var(--ac) !important}
.stFormSubmitButton>button{background:var(--ac) !important;color:#fff !important;border:1px solid var(--ac) !important;border-radius:10px}
[data-testid="stForm"]{background:var(--card);border:1px solid var(--bd);border-radius:14px}
[data-testid="stExpander"]{background:var(--card);border:1px solid var(--bd);border-radius:12px}
[data-testid="stExpander"] summary *{color:var(--tx) !important}
[data-testid="stMetricValue"]{color:var(--tx) !important}[data-testid="stMetricLabel"] *{color:var(--dim) !important}
div[role="radiogroup"]{gap:6px;flex-wrap:wrap}
div[role="radiogroup"]>label{background:var(--card);border:1px solid var(--bd);border-radius:999px;padding:3px 14px;margin:0 !important;cursor:pointer}
div[role="radiogroup"]>label>div:first-child:not(:has([data-testid="stMarkdownContainer"])){display:none}
div[role="radiogroup"]>label:has(input:checked){background:var(--ac);border-color:var(--ac)}
div[role="radiogroup"]>label:has(input:checked) *{color:#fff !important}
.tl-card{background:var(--card);border:1px solid var(--bd);border-radius:14px;padding:14px 16px;margin:0 0 14px}
.tl-card h4{margin:0 0 8px;font:700 14px/1.25 sans-serif;color:var(--tx)}
.tl-brand{font:800 26px/1.1 sans-serif;color:var(--tx);letter-spacing:-.02em}.tl-brand span{color:var(--ac)}
.tl-chip{display:inline-block;font:600 11px sans-serif;padding:2px 8px;border-radius:999px;background:color-mix(in srgb,var(--ac) 14%,transparent);color:var(--ac);margin-right:6px}
.tl-item{padding:10px 0;border-top:1px solid var(--bd)}.tl-item:first-of-type{border-top:0}
.tl-item a{color:var(--tx);text-decoration:none;font-weight:600;line-height:1.4}.tl-item a:hover{color:var(--ac)}
.tl-sub{color:var(--dim);font-size:12px}
.tl-bar{display:flex;align-items:center;gap:8px;margin:6px 0;font-size:12.5px}
.tl-bar .lb{flex:0 0 40%;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;color:var(--tx)}.tl-bar .lb a{color:var(--tx);text-decoration:none}.tl-bar .lb a:hover{color:var(--ac)}
.tl-bar .tr{flex:1;height:14px;border-radius:7px;overflow:hidden;background:color-mix(in srgb,var(--ac) 10%,transparent)}
.tl-bar .fi{display:block;height:100%;border-radius:7px;background:var(--ac)}
.tl-bar .vl{flex:0 0 auto;min-width:46px;text-align:right;color:var(--dim);font-variant-numeric:tabular-nums}
.tl-cols{display:flex;gap:8px;align-items:flex-end}.tl-cols .c{flex:1;text-align:center;font-size:11px;color:var(--dim)}
.tl-cols .tk{position:relative;margin:4px auto;width:70%;max-width:34px;background:color-mix(in srgb,var(--ac) 9%,transparent);border-radius:8px}
.tl-cols .tk i{position:absolute;left:0;right:0;border-radius:8px;background:var(--ac)}
.tl-cols b{display:block;color:var(--tx);font-weight:600;font-size:12px}
.tl-stack{display:flex;height:16px;border-radius:8px;overflow:hidden;margin:8px 0}.tl-stack i{display:block;height:100%}
.tl-leg{display:flex;flex-wrap:wrap;gap:4px 14px;font-size:12px;color:var(--dim)}.tl-leg b{color:var(--tx)}
.tl-leg span:before{content:"";display:inline-block;width:9px;height:9px;border-radius:3px;background:var(--c);margin-right:5px}
table.tl{width:100%;border-collapse:collapse;font-size:13px}table.tl td{padding:6px 8px;border-top:1px solid var(--bd);vertical-align:top;color:var(--tx);word-break:break-word}
table.tl td:first-child{color:var(--dim);width:32%}table.tl tr:first-child td{border-top:0}
.tl-hrs{display:flex;gap:2px;margin:6px 0 2px}.tl-hrs i{flex:1;height:14px;border-radius:3px;background:color-mix(in srgb,var(--dim) 22%,transparent)}.tl-hrs i.w{background:var(--ac)}.tl-hrs i.n{outline:2px solid var(--tx)}
</style>"""


def esc(x) -> str:
    return html.escape("" if x is None else str(x))


def theme_css(name: str) -> str:
    t = THEMES.get(name) or THEMES["Light"]
    return _CSS.replace("/*VARS*/", ";".join(f"--{k}:{v}" for k, v in t.items()) + ";")


def card(title: str, body: str) -> str:
    return f'<div class="tl-card">{f"<h4>{esc(title)}</h4>" if title else ""}{body}</div>'


def bars(rows, unit: str = "", fmt: str = "{:,.0f}", links=None) -> str:
    """Horizontal bar chart. rows = [(label, value)], links = optional list of URLs (same order)."""
    rows = [(l, v) for l, v in rows if v is not None]
    if not rows:
        return '<div class="tl-sub">No data right now.</div>'
    top = max(v for _l, v in rows) or 1
    out = []
    for i, (l, v) in enumerate(rows):
        lab = esc(l)
        if links and i < len(links) and links[i]:
            lab = f'<a href="{esc(links[i])}" target="_blank" rel="noopener">{lab}</a>'
        out.append(f'<div class="tl-bar"><span class="lb" title="{esc(l)}">{lab}</span>'
                   f'<span class="tr"><span class="fi" style="width:{max(2, round(100 * v / top))}%"></span></span>'
                   f'<span class="vl">{fmt.format(v)}{esc(unit)}</span></div>')
    return "".join(out)


def columns(rows, height: int = 90, fmt: str = "{:,.0f}") -> str:
    """Vertical bars. rows = [(label, value)]."""
    if not rows:
        return '<div class="tl-sub">No data right now.</div>'
    top = max(v for _l, v in rows) or 1
    cells = "".join(f'<div class="c"><b>{fmt.format(v)}</b><div class="tk" style="height:{height}px"><i style="bottom:0;height:{round(100 * v / top)}%"></i></div>{esc(l)}</div>' for l, v in rows)
    return f'<div class="tl-cols">{cells}</div>'


def ranges(rows, height: int = 100) -> str:
    """Floating min–max bars (forecast). rows = [(label, lo, hi, icon)]."""
    if not rows:
        return ""
    lo = min(r[1] for r in rows)
    hi = max(r[2] for r in rows)
    span = (hi - lo) or 1
    cells = []
    for l, a, b, icon in rows:
        bottom = round(100 * (a - lo) / span)
        h = max(6, round(100 * (b - a) / span))
        cells.append(f'<div class="c"><b>{round(b)}°</b><div class="tk" style="height:{height}px"><i style="bottom:{bottom}%;height:{h}%"></i></div>{round(a)}°<br>{icon}<br>{esc(l)}</div>')
    return f'<div class="tl-cols">{"".join(cells)}</div>'


def stack(parts) -> str:
    """Share bar. parts = [(label, value, color)]."""
    tot = sum(v for _l, v, _c in parts) or 1
    segs = "".join(f'<i style="width:{100 * v / tot:.2f}%;background:{c}" title="{esc(l)}: {v}"></i>' for l, v, c in parts if v)
    leg = "".join(f'<span style="--c:{c}">{esc(l)} <b>{v}</b></span>' for l, v, c in parts)
    return f'<div class="tl-stack">{segs}</div><div class="tl-leg">{leg}</div>'


def render_obj(o) -> str:
    """Nested dict/list → themed table (replaces raw st.json)."""
    if isinstance(o, dict):
        rows = "".join(f"<tr><td>{esc(k)}</td><td>{render_obj(v)}</td></tr>" for k, v in o.items() if v not in (None, "", [], {}))
        return f'<table class="tl">{rows}</table>' if rows else '<span class="tl-sub">—</span>'
    if isinstance(o, (list, tuple)):
        if not o:
            return '<span class="tl-sub">—</span>'
        if all(not isinstance(x, (dict, list, tuple)) for x in o):
            return "<br>".join(esc(x) for x in o)
        return "".join(f'<div style="margin:4px 0">{render_obj(x)}</div>' for x in o)
    return esc(o)
