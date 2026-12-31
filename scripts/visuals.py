"""Self-contained SVGs for GitHub, where images cannot fetch fonts or nested icons."""

from base64 import b64encode
from functools import lru_cache
from html import escape
from pathlib import Path

ASSETS = Path("assets")
SOURCES = Path(__file__).resolve().parent.parent / ASSETS
PALETTES = {
    "light": {
        "ink": "#131c2c",
        "sub": "#41516a",
        "muted": "#58667a",
        "line": "#dce3ed",
        "blue": "#1a4be0",
        "teal": "#007a71",
        "orange": "#b65716",
        "green": "#227445",
        "pink": "#c73c52",
    },
    "dark": {
        "ink": "#f0f5fb",
        "sub": "#c0ccdc",
        "muted": "#a3b2c6",
        "line": "#303d4c",
        "blue": "#85b5ff",
        "teal": "#58d9c2",
        "orange": "#ffb476",
        "green": "#80dca9",
        "pink": "#ff99aa",
    },
}


@lru_cache
def typography():
    font = b64encode((SOURCES / "fonts/geist-latin.woff2").read_bytes()).decode()
    return (
        f'@font-face{{font-family:Geist;src:url(data:font/woff2;base64,{font}) format("woff2");'
        'font-weight:400 700}text{font-family:Geist,"Helvetica Neue","Segoe UI",'
        '"PingFang SC","Microsoft YaHei","Noto Sans CJK SC",sans-serif;'
        "font-variant-numeric:tabular-nums}"
    )


def text(x, y, value, size=15, color="ink", weight=400, anchor="start", spacing=0):
    return (
        f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" '
        f'text-anchor="{anchor}" letter-spacing="{spacing}" fill="var(--{color})">'
        f"{escape(str(value))}</text>"
    )


def line(x1, y1, x2, y2):
    return f'<path d="M{x1} {y1} L{x2} {y2}" stroke="var(--line)"/>'


@lru_cache
def icon_source(name):
    return (SOURCES / "icons" / f"{name}.svg").read_text()


def icon(name, x, y, size, color="muted"):
    source = icon_source(name)
    # Only the viewport changes. Keep the original artwork and brand colours.
    body = source[source.index(">") + 1 : source.rindex("</svg>")]
    box = source.split('viewBox="')[1].split('"')[0]
    return (
        f'<svg x="{x}" y="{y}" width="{size}" height="{size}" viewBox="{box}" '
        f'color="var(--{color})">{body}</svg>'
    )


def svg(width, height, title, shapes, theme):
    body = "\n".join(shapes)
    tokens = ";".join(f"--{name}:{color}" for name, color in PALETTES[theme].items())
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-label="{escape(title, quote=True)}">\n'
        f"<title>{escape(title)}</title><style>:root{{{tokens}}}{typography()}</style>\n{body}\n</svg>\n"
    )


def save(name, width, height, title, shapes, mobile):
    for theme in PALETTES:
        dest = ASSETS / theme / f"{name}{'-mobile' if mobile else ''}.svg"
        dest.write_text(svg(width, height, title, shapes, theme))
