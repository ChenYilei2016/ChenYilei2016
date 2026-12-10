"""Build the profile README and its illustrations from one public GitHub snapshot."""

import argparse
import json
import re
from collections import Counter
from html import escape
from itertools import groupby
from pathlib import Path

from contributions import CalendarParser
from contributions import render as snake

ASSETS = Path("assets")
PROJECTS = {
    "console": ("JVM CONSOLE", "远程运行 Groovy 脚本，查看 Java 服务的运行状态。"),
    "gateway": ("API GATEWAY", "从接口配置到租户授权，跟踪 API 的每一次调用。"),
    "plugin": ("IDEA PLUGIN", "在 IntelliJ IDEA 中把 MySQL 建表语句转换为 H2。"),
    "game": ("NETWORK GAME", "用 C++ 和 Qt 构建的多人联网坦克游戏。"),
    "replay": ("VIDEO TOOLS", "将 B 站录像回放按两小时分片并投稿。"),
    "context": ("BROWSER TOOLS", "在 X 的通知和回复中查看对话上下文。"),
}
COLORS = {"Java": "#f39963", "C++": "#75a4ff", "JavaScript": "#f3ce61"}
STYLE = """
:root{--bg:#0a1221;--ink:#eef6ff;--sub:#c0cfe4;--muted:#95a8c3;--line:#2b405d;--grid:#20344b;
--panel:#101d31;--accent:#6bd4ff;--teal:#6ef5cb;--warm:#ffb878;--tint:#163448;--glow:#244981}
text{font-family:system-ui,-apple-system,'Segoe UI','PingFang SC','Microsoft YaHei',sans-serif;fill:var(--ink)}
.mono{font-family:ui-monospace,'SFMono-Regular',Consolas,'Liberation Mono',monospace}.cap{letter-spacing:1.2px}
"""


def label(x, y, value, size=14, color="ink", weight=400, css="", end=False):
    return (
        f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" class="{css}" '
        f'text-anchor="{"end" if end else "start"}" style="fill:var(--{color})">{escape(str(value))}</text>'
    )


def rect(x, y, w, h, fill="bg", radius=0, border=None):
    stroke = f' stroke="var(--{border})"' if border else ""
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" fill="var(--{fill})"{stroke}/>'


def frame(w, h):
    return (
        rect(1, 1, w - 2, h - 2, "bg", 10, "line")
        + f'<path d="M16 1h40 M{w - 1} {h - 27}v12l-7 7" fill="none" stroke="var(--accent)" opacity=".65"/>'
    )


def rule(x, y, x2, y2):
    return f'<path d="M{x} {y}L{x2} {y2}" stroke="var(--line)"/>'


def dot(x, y, color, radius=3):
    return f'<circle cx="{x}" cy="{y}" r="{radius}" fill="{color}"/>'


def save(name, w, h, title, shapes):
    markup = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img">'
        f"<title>{escape(title)}</title><style>{STYLE}</style>\n"
        + "\n".join(shapes)
        + "\n</svg>\n"
    )

    # Inline the palette so static SVG previews and browsers render identical colors.
    for key, color in re.findall(r"--([a-z]+):(#[a-f0-9]+)", STYLE):
        markup = markup.replace(f"var(--{key})", color)
    (ASSETS / f"{name}.svg").write_text(markup)


def processor():
    """Draw an exploded processor package in isometric projection."""
    shapes = [
        '<g transform="translate(206 107)">',
        '<ellipse cx="0" cy="27" rx="190" ry="114" fill="url(#aura)"/>',
        '<ellipse cx="0" cy="58" rx="177" ry="72" fill="none" stroke="#497a91" stroke-dasharray="2 8"/>',
        '<path d="M-167 34l20-11m259-30 25 12m-312 72 30 14m270-5 20-11" fill="none" stroke="#e8af66" stroke-width="2"/>',
    ]
    for level, width, depth in [
        (58, 146, 69),
        (34, 125, 59),
        (12, 103, 49),
        (-9, 81, 39),
    ]:
        points = f"0,{level - depth} {width},{level} 0,{level + depth} {-width},{level}"
        shapes.append(
            f'<path d="M{-width} {level}l{width} {depth} {width} {-depth}v8l{-width} {depth} {-width} {-depth}z" fill="#102f53" stroke="#39749b"/>'
        )
        shapes.append(
            f'<polygon points="{points}" fill="url(#die)" stroke="#74ddfa" stroke-width="1.2"/>'
        )
        for i in range(-3, 4):
            dx = i * width / 5
            dy = i * depth / 5
            shapes.append(
                f'<path d="M{dx - width * 0.28:.1f} {level + dy + depth * 0.28:.1f}l{width * 0.56:.1f} {-depth * 0.56:.1f}" stroke="#63cbea" opacity=".48"/>'
            )
    shapes += [
        '<path d="M0 -32l44 21-44 21-44-21z" fill="#87f8ea" stroke="#c5fff8"/>',
        '<path d="M0 -25l28 14-28 14-28-14z" fill="#164b6e"/>',
        '<path d="M-7 -16l-8 5 8 5m14-10 8 5-8 5m-5-11-4 13" fill="none" stroke="#adfff2" stroke-width="1.8"/>',
    ]
    for direction in (-1, 1):
        for i in range(6):
            x = direction * (49 + i * 14)
            y = 122 - i * 6.6
            route = f"M{x} {y}v12l{direction * 26} 13h{direction * (21 + i * 4)}"
            shapes += [
                f'<path d="{route}" fill="none" stroke="#386a8c"/>',
                f'<path class="signal" d="{route}" fill="none" stroke="#7af8ea" stroke-width="2" stroke-dasharray="8 102" style="animation-delay:-{i * 0.39:.2f}s"/>',
            ]
    return "".join(shapes) + "</g>"


def cover(user, active, end, mobile=False):
    w, h = (440, 306) if mobile else (900, 326)
    shapes = [
        '<defs><linearGradient id="sky" x2="1" y2=".7"><stop stop-color="#091020"/><stop offset=".5" stop-color="#10223d"/><stop offset="1" stop-color="#113449"/></linearGradient>'
        '<radialGradient id="aura"><stop stop-color="#3489a4" stop-opacity=".85"/><stop offset="1" stop-color="#153952" stop-opacity="0"/></radialGradient>'
        '<linearGradient id="die" x2="1" y2=".9"><stop stop-color="#366690"/><stop offset=".45" stop-color="#143550"/><stop offset="1" stop-color="#194970"/></linearGradient>'
        '<pattern id="grid" width="22" height="22" patternUnits="userSpaceOnUse"><path d="M22 0H0V22" fill="none" stroke="#548caa" opacity=".15"/></pattern></defs>',
        "<style>@keyframes pulse{to{stroke-dashoffset:-110}}.signal{animation:pulse 3s linear infinite}@media(prefers-reduced-motion:reduce){.signal{animation:none}}</style>",
        f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="13" fill="url(#sky)" stroke="#324861"/>',
        f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="13" fill="url(#grid)"/>',
    ]
    transform = (
        "translate(263 56) scale(.44)" if mobile else "translate(491 0) scale(1)"
    )
    shapes.append(f'<g transform="{transform}">{processor()}</g>')
    x = 23 if mobile else 36
    shapes += [
        dot(x + 2, 30, "#78f5d5"),
        label(
            x + 14,
            34,
            f"ENGINEERING LAB   /   EST. {user['createdAt'][:4]}",
            11,
            "teal",
            650,
            "mono cap",
        ),
        label(
            x, 91 if mobile else 125, user["login"], 42 if mobile else 60, weight=720
        ),
        label(
            x,
            139 if mobile else 174,
            "后端工程 · 开发工具 · 联网游戏",
            16 if mobile else 22,
            "sub",
            560,
        ),
        label(
            x,
            169 if mobile else 205,
            "JAVA   /   API   /   C++",
            12,
            "accent",
            600,
            "mono cap",
        ),
    ]
    line_y = 197 if mobile else 235
    shapes += [
        rule(x, line_y, w - x, line_y),
        label(
            x,
            line_y + 20,
            f"PUBLIC METRICS   /   {end.isoformat()}",
            10,
            "muted",
            600,
            "mono cap",
        ),
    ]
    for i, (v, title) in enumerate(
        [
            (user["repositories"]["totalCount"], "公开仓库"),
            (active, "年度活跃日"),
            (user["followers"]["totalCount"], "关注者"),
        ]
    ):
        cx = x + i * (136 if mobile else 272)
        shapes.extend(
            [
                label(cx, line_y + (56 if mobile else 59), v, 30, "ink", 700, "mono"),
                label(cx, line_y + (78 if mobile else 79), title, 13, "sub"),
            ]
        )
    save(
        "cover-mobile" if mobile else "cover",
        w,
        h,
        user["login"] + " · 工程实验室",
        shapes,
    )


def panel(heading, title, value, unit):
    return [
        frame(438, 210),
        dot(22, 24, "var(--accent)"),
        label(32, 28, heading, 11, "muted", 650, "mono cap"),
        label(417, 28, title, 13, "sub", 550, end=True),
        label(20, 75, value, 39, weight=700, css="mono"),
        label(24 + 25 * len(str(value)), 72, unit, 14, "sub"),
    ]


def activity_chart(days):
    active = sum(bool(v) for v in days.values())
    shapes = panel("ACTIVITY", "近一年公开记录", active, "个活跃日")
    ordered = sorted(days)
    months = [
        (m, sum(bool(days[d]) for d in dates))
        for m, dates in groupby(ordered, key=lambda d: d.strftime("%Y-%m"))
    ]
    left, baseline, width = 23, 151, 390
    shapes.extend(
        [
            rect(19, 89, 400, 81, "panel", 8),
            rule(left, baseline, left + width, baseline),
        ]
    )
    step = width / len(months)
    peak = max(1, max(count for _, count in months))
    for i, (_, count) in enumerate(months):
        size = max(2, 51 * count / peak)
        shapes.append(
            rect(
                round(left + i * step + 5, 1),
                round(baseline - size, 1),
                round(step - 10, 1),
                round(size, 1),
                "accent" if count else "line",
                2,
            )
        )
        if count == peak and sum(n == peak for _, n in months) == 1:
            bar_right = left + (i + 1) * step
            anchor = bar_right + 2 if bar_right < 340 else left + i * step - 62
            shapes.append(
                label(
                    round(anchor),
                    108,
                    f"{months[i][0][5:]} 月 · {count} 天",
                    11,
                    "sub",
                    600,
                )
            )
    shapes.extend(
        [
            label(22, 190, months[0][0], 12, "muted", 500, "mono"),
            label(207, 190, "逐月活跃天数", 13, "sub", 500, end=True),
            label(416, 190, months[-1][0], 12, "muted", 500, "mono", True),
        ]
    )
    save("activity", 438, 210, "近一年公开活跃日，按月统计", shapes)


def language_chart(repos):
    counts = Counter(language(r) for r in repos)
    shapes = panel("LANGUAGES", "精选项目主语言", len(counts), "种语言")
    x = 20
    for lang, count in counts.most_common():
        width = 398 * count / len(repos)
        shapes.append(
            f'<rect x="{x:.2f}" y="91" width="{max(0, width - 2):.2f}" height="13" rx="2" fill="{COLORS.get(lang, "#718393")}"/>'
        )
        x += width
    for i, (lang, count) in enumerate(counts.most_common()):
        x, y = 24 + (i % 2) * 196, 132 + (i // 2) * 26
        shapes.extend(
            [
                dot(x, y - 4, COLORS.get(lang, "#718393"), 4),
                label(x + 10, y, lang, 14, "sub", 600, "mono"),
                label(x + 158, y, count, 14, "muted", 500, "mono", True),
            ]
        )
    save("languages", 438, 210, "精选公开项目主语言分布", shapes)


def language(repo):
    return (repo["primaryLanguage"] or {}).get("name", "未标注")


def card(key, repo):
    tag, description = PROJECTS[key]
    name = repo["nameWithOwner"].split("/")[1]
    lang = language(repo)
    shapes = [
        frame(438, 159),
        rect(19, 15, len(tag) * 7.3 + 21, 23, "tint", 11),
        label(29, 31, tag, 11, "accent", 680, "mono cap"),
        label(
            416, 32, f"☆ {repo['stargazerCount']}   ↗", 15, "muted", 550, "mono", True
        ),
        rect(20, 53, 3, 21, "teal", 1),
        label(31, 70, name, 19 if len(name) < 22 else 17, weight=680, css="mono"),
        label(21, 100, description, 14, "sub"),
        rule(20, 118, 418, 118),
        dot(24, 139, COLORS.get(lang, "#718393"), 4),
        label(35, 144, lang, 13, weight=650, css="mono"),
        label(
            415,
            144,
            repo["nameWithOwner"].split("/")[0],
            12,
            "muted",
            550,
            "mono",
            True,
        ),
    ]
    symbols = {
        "console": "M2 7h34v25H2z M8 14l6 5-6 5m10 0h9",
        "gateway": "M17 12v8M6 24v-5h23v5 M12 4h11v8H12z M1 24h10v8H1z M24 24h10v8H24z",
        "plugin": "M5 8q12-8 24 0v17q-12 9-24 0z M5 9q12 8 24 0 M5 17q12 8 24 0",
        "game": "M11 12h15q6 0 9 15t-10-1H11Q-1 38 3 23t8-11z M8 20h8m-4-4v8 M25 18h1m3 5h1",
        "replay": "M2 7h33v24H2z M2 14h33 M8 7l4 7m5-7 4 7m5-7 4 7 M15 18l7 4-7 4z",
        "context": "M3 5h26v18H13l-7 6v-6H3z M14 28h10l6 5v-5h5V13",
    }
    shapes.append(
        f'<g transform="translate(366 44)"><rect width="46" height="42" rx="7" fill="#10273b"/><path transform="translate(5 2)" d="{symbols[key]}" fill="none" stroke="#79d9df" stroke-width="1.6" stroke-linejoin="round" stroke-linecap="round"/></g>'
    )
    save("repo-" + key, 438, 159, name + " · " + description, shapes)


def section(key, title, mobile=False):
    w = 440 if mobile else 900
    prefix = {
        "activity": "METRICS",
        "projects": "PROJECTS",
        "stack": "TOOLKIT",
        "calendar": "CALENDAR",
    }[key]
    badge = 24 + len(prefix) * 7.7
    shapes = [
        rect(0, 1, w, 36, "bg", 6),
        rect(4, 6, badge - 3, 24, "tint", 6),
        label(12, 23, prefix, 11, "accent", 700, "mono cap"),
        label(badge + 13, 26, title, 20, weight=680),
        rule(
            badge + 24 + sum(20 if ord(c) > 127 else 11 for c in title), 20, w - 1, 20
        ),
    ]
    save("section-" + key + ("-mobile" if mobile else ""), w, 38, title, shapes)


def stack(mobile=False):
    w, h = (440, 240) if mobile else (900, 128)
    groups = [
        ("BACKEND", "后端服务", ["Java", "Spring Boot"]),
        ("DATA", "数据存储", ["SQL", "MySQL", "Redis"]),
        ("CLIENT", "工具与游戏", ["IDEA", "Qt", "C++"]),
    ]
    shapes = [frame(w, h)]
    for i, (tag, title, items) in enumerate(groups):
        x, y = (14, 12 + i * 73) if mobile else (15 + i * 294, 13)
        cw, ch = (412, 68) if mobile else (281, 102)
        shapes += [
            rect(x, y, cw, ch, "panel", 8, "line"),
            label(x + 13, y + 23, tag, 11, "accent", 700, "mono cap"),
            label(x + cw - 12, y + 23, title, 14, "sub", 550, end=True),
        ]
        px = x + 13
        for item in items:
            sw = len(item) * 8 + 24
            sy = y + (35 if mobile else 48)
            shapes += [
                rect(px, sy, sw, 24, "bg", 6, "line"),
                dot(px + 9, sy + 12, "var(--teal)"),
                label(px + 16, sy + 17, item, 12, weight=600, css="mono"),
            ]
            px += sw + 7
    save(
        "stack-mobile" if mobile else "stack", w, h, "Java、数据存储和开发工具", shapes
    )


ASSET_URL = "https://raw.githubusercontent.com/ChenYilei2016/ChenYilei2016/main/assets"


def picture(name, alt, mobile=False, width=900):
    img = f'<img src="{ASSET_URL}/{name}.svg" alt="{escape(alt, quote=True)}" width="{width}">'
    if width == 438:
        compact = f'<source media="(min-width: 680px) and (max-width: 920px)" srcset="{ASSET_URL}/{name}.svg 1.38x">'
        return f'<picture>{compact}<img src="{ASSET_URL}/{name}.svg" alt="{escape(alt, quote=True)}"></picture>'
    return (
        f'<picture><source media="(max-width: 600px)" srcset="{ASSET_URL}/{name}-mobile.svg">{img}</picture>'
        if mobile
        else img
    )


def build(user, days):
    # Validate the entire calendar before writing any derived assets.
    calendar = snake(days)
    end = max(days)
    projects = {
        k: user[k]
        for k in PROJECTS
        if user.get(k) and not user[k]["isPrivate"] and not user[k]["isFork"]
    }
    sections = {
        "activity": "工程数据与语言分布",
        "projects": "精选开源项目",
        "stack": "核心技术栈",
        "calendar": "年度贡献轨迹",
    }
    for mobile in (False, True):
        cover(user, sum(bool(v) for v in days.values()), end, mobile)
        stack(mobile)
        for key, title in sections.items():
            section(key, title, mobile)
    activity_chart(days)
    language_chart(projects.values())
    for key, repo in projects.items():
        card(key, repo)
    (ASSETS / "contributions.svg").write_text(calendar)

    def row(*items):
        return '<p align="center">' + " ".join(items) + "</p>"

    def heading(key):
        return f'<a name="{key}"></a>\n' + row(
            picture("section-" + key, sections[key], True)
        )

    nav = {
        "activity": "工程数据",
        "projects": "精选项目",
        "stack": "技术栈",
        "calendar": "贡献轨迹",
    }
    readme = [
        row(picture("cover", user["login"] + " · 后端工程、开发工具与联网游戏", True)),
        row(" &nbsp;·&nbsp; ".join(f'<a href="#{k}">{v}</a>' for k, v in nav.items())),
        heading("activity"),
        row(
            picture("activity", "近一年公开活跃日", width=438),
            picture("languages", "精选项目主语言", width=438),
        ),
        heading("projects"),
    ]
    cards = [
        f'<a href="https://github.com/{repo["nameWithOwner"]}">'
        + picture(
            "repo-" + k,
            repo["nameWithOwner"] + " · " + PROJECTS[k][1],
            width=438,
        )
        + "</a>"
        for k, repo in projects.items()
    ]
    readme.extend(row(*cards[i : i + 2]) for i in range(0, len(cards), 2))
    readme.extend(
        [
            heading("stack"),
            row(picture("stack", "技术栈矩阵", True)),
            heading("calendar"),
            row(picture("contributions", "年度公开贡献日历与贪吃蛇")),
        ]
    )
    Path("README.md").write_text("\n\n".join(readme) + "\n")


if __name__ == "__main__":
    args = argparse.ArgumentParser()
    args.add_argument("snapshot", type=Path)
    args.add_argument("calendar", type=Path)
    files = args.parse_args()
    parser = CalendarParser()
    parser.feed(files.calendar.read_text())
    build(json.loads(files.snapshot.read_text())["data"]["user"], parser.days)
