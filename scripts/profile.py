"""Build the profile README and its illustrations from one public GitHub snapshot."""

import argparse
import json
from collections import Counter
from hashlib import sha256
from html import escape
from itertools import groupby
from pathlib import Path

from contributions import CalendarParser
from contributions import render as snake

ASSETS = Path("assets")
PROFILE_BIO = "前阿里 Java 开发，AI 重度病友。"
PROJECTS = {
    "console": ("JVM CONSOLE", "远程运行 Groovy 脚本，查看 Java 服务的运行状态。"),
    "gateway": ("API GATEWAY", "从接口配置到租户授权，跟踪 API 的每一次调用。"),
    "plugin": ("IDEA PLUGIN", "在 IntelliJ IDEA 中把 MySQL 建表语句转换为 H2。"),
    "game": ("NETWORK GAME", "用 C++ 和 Qt 构建的多人联网坦克游戏。"),
    "replay": ("VIDEO TOOLS", "将 B 站录像回放按两小时分片并投稿。"),
    "context": ("BROWSER TOOLS", "在 X 的通知和回复中查看对话上下文。"),
}
COLORS = {"Java": "#b76d38", "C++": "#417bb6", "JavaScript": "#dab535"}
PALETTES = {
    "light": {
        "bg": "#ffffff",
        "ink": "#17233a",
        "sub": "#43546f",
        "muted": "#5a6e89",
        "line": "#d4dfeb",
        "panel": "#f6f9fd",
        "accent": "#147bb2",
        "teal": "#147f74",
        "warm": "#b96b0f",
        "tint": "#e8f4fb",
        "glow": "#e6f4f8",
    },
    "dark": {
        "bg": "#101925",
        "ink": "#e7eef9",
        "sub": "#bfcee1",
        "muted": "#9cacc2",
        "line": "#324258",
        "panel": "#162130",
        "accent": "#72caff",
        "teal": "#65d6bc",
        "warm": "#f7b76a",
        "tint": "#193248",
        "glow": "#183143",
    },
}
STYLE = """text{font-family:system-ui,-apple-system,'Segoe UI','PingFang SC','Microsoft YaHei',sans-serif;fill:var(--ink)}
.mono{font-family:ui-monospace,'SFMono-Regular',Consolas,'Liberation Mono',monospace}.cap{letter-spacing:1.1px}"""


def label(x, y, value, size=14, color="ink", weight=400, css="", end=False):
    return (
        f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" class="{css}" '
        f'text-anchor="{"end" if end else "start"}" style="fill:var(--{color})">{escape(str(value))}</text>'
    )


def rect(x, y, w, h, fill="bg", radius=0, border=None):
    stroke = f' stroke="var(--{border})"' if border else ""
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" fill="var(--{fill})"{stroke}/>'


def frame(w, h):
    return rect(1, 1, w - 2, h - 2, "bg", 13, "line")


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

    for theme, palette in PALETTES.items():
        themed = markup
        for token, value in palette.items():
            themed = themed.replace(f"var(--{token})", value)
        (ASSETS / theme / f"{name}.svg").write_text(themed)


def pill(x, y, name, width, color="accent", height=23):
    return rect(x, y, width, height, "tint", height / 2, "line") + label(
        x + 10, y + height - 7, name, 11, color, 650, "mono"
    )


def cover(user, metrics, end, mobile=False):
    w, h = (440, 290) if mobile else (900, 260)
    x = 22 if mobile else 36
    sx, sy, sw, sh = (18, 162, 404, 110) if mobile else (553, 24, 321, 212)
    shapes = [
        (
            '<defs><linearGradient id="wash" x2="1" y2=".5"><stop stop-color="var(--bg)"/><stop offset=".58" stop-color="var(--panel)"/><stop offset="1" stop-color="var(--glow)"/></linearGradient>'
            '<pattern id="dots" width="18" height="18" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r=".75" fill="var(--muted)" opacity=".22"/></pattern></defs>'
        ),
        f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="15" fill="url(#wash)" stroke="var(--line)"/>',
        f'<rect x="{w // 2}" y="5" width="{w // 2 - 8}" height="{h - 10}" rx="12" fill="url(#dots)"/>',
        dot(x + 3, 26 if mobile else 40, "var(--teal)"),
        label(
            x + 15,
            30 if mobile else 44,
            f"GITHUB   ·   SINCE {user['createdAt'][:4]}",
            11,
            "muted",
            650,
            "mono cap",
        ),
        label(
            x, 72 if mobile else 106, user["login"], 37 if mobile else 45, weight=690
        ),
        label(
            x,
            103 if mobile else 145,
            PROFILE_BIO,
            15 if mobile else 18,
            weight=650,
        ),
    ]
    if not mobile:
        shapes.append(
            label(x, 174, "后端工程 · API 开放平台 · IDE 插件 · 游戏开发", 14, "sub")
        )
    px = x
    for name, width in [("Java", 56), ("API", 47), ("IDE Tools", 90), ("C++", 51)]:
        shapes.append(pill(px, 117 if mobile else 199, name, width))
        px += width + 8
    shapes += [
        rect(sx, sy, sw, sh, "bg", 11, "line"),
        label(sx + 15, sy + 22, "GITHUB METRICS", 11, "muted", 650, "mono cap"),
        label(sx + sw - 15, sy + 22, end.isoformat(), 10, "muted", 500, "mono", True),
        rule(sx + 14, sy + 33, sx + sw - 14, sy + 33),
    ]
    for i, (num, title, color) in enumerate(metrics):
        cx = sx + 15 + (i if mobile else i % 2) * (97 if mobile else 150)
        cy = sy + 63 + (0 if mobile else i // 2 * 63)
        shapes += [
            label(cx, cy, num, 23 if mobile else 25, color, 700, "mono"),
            label(cx, cy + 19, title, 12, "sub"),
        ]
    if not mobile:
        shapes += [
            rule(sx + 155, sy + 45, sx + 155, sy + 158),
            rule(sx + 14, sy + 96, sx + sw - 14, sy + 96),
            rule(sx + 14, sy + 173, sx + sw - 14, sy + 173),
            label(
                sx + 15,
                sy + 194,
                f"{user['repositories']['totalCount']} PUBLIC REPOSITORIES",
                10,
                "muted",
                550,
                "mono",
            ),
        ]
    save(
        "cover-mobile" if mobile else "cover",
        w,
        h,
        user["login"] + " · 开发者主页",
        shapes,
    )


def stat_panel(tag, title, number, unit):
    return [
        frame(438, 244),
        dot(23, 25, "var(--accent)"),
        label(33, 29, tag, 11, "muted", 650, "mono cap"),
        label(417, 29, title, 12, "muted", 550, end=True),
        label(20, 76, number, 36, weight=700, css="mono"),
        label(26 + 22 * len(str(number)), 73, unit, 14, "sub"),
    ]


def stat_footer(values):
    shapes = [rule(20, 182, 418, 182)]
    for i, (value, title) in enumerate(values):
        x = 23 + i * 137
        if i:
            shapes.append(rule(x - 10, 195, x - 10, 229))
        shapes.extend(
            [
                label(x, 209, value, 18, "teal" if i == 1 else "ink", 650, "mono"),
                label(x, 229, title, 12, "muted"),
            ]
        )
    return shapes


def activity_chart(days):
    dates = sorted(days)
    flags = [bool(days[d]) for d in dates]
    weeks = [
        sum(bool(days[d]) for d in group)
        for _, group in groupby(dates, key=lambda d: d.isocalendar()[:2])
    ]
    runs = [sum(1 for _ in group) for active, group in groupby(flags) if active]
    streak = max(runs, default=0)
    current = next(
        (i for i, active in enumerate(reversed(flags)) if not active), len(flags)
    )
    shapes = stat_panel("ACTIVITY", "近一年公开记录", sum(flags), "个活跃日")
    shapes += [rect(20, 92, 398, 75, "panel", 8, "line")]
    for y in (114, 137):
        shapes.append(
            f'<path d="M27 {y}h382" stroke="var(--line)" stroke-dasharray="3 5"/>'
        )
    points = [
        (27 + 382 * i / max(1, len(weeks) - 1), 158 - 57 * v / 7)
        for i, v in enumerate(weeks)
    ]
    coords = " ".join(f"{x:.1f},{y:.1f}" for x, y in points)
    shapes += [
        f'<polygon points="27,158 {coords} 409,158" fill="var(--accent)" opacity=".11"/>',
        f'<polyline points="{coords}" fill="none" stroke="var(--accent)" stroke-width="2" stroke-linejoin="round"/>',
        dot(*points[-1], "var(--teal)", 3),
    ]
    shapes += stat_footer(
        [
            (f"{max(weeks)} 天", "单周峰值"),
            (f"{streak} 天", "最长连续活跃"),
            (f"{current} 天", "当前连续活跃"),
        ]
    )
    save("activity", 438, 244, "近一年活跃日，折线按周统计", shapes)
    return streak


def language(repo):
    return (repo["primaryLanguage"] or {}).get("name", "未标注")


def language_chart(repos):
    counts = Counter(language(r) for r in repos)
    shapes = stat_panel("LANGUAGES", "精选项目主语言", len(counts), "种语言")
    x = 21
    for i, (lang, count) in enumerate(counts.most_common()):
        color = COLORS.get(lang, "#8092a5")
        span = 396 * count / len(repos)
        shapes.append(
            f'<rect x="{x:.1f}" y="92" width="{max(1, span - 2):.1f}" height="11" rx="2" fill="{color}"/>'
        )
        x += span
        col, row = i % 2, i // 2
        shapes += [
            dot(24 + col * 202, 125 + row * 21, color, 4),
            label(34 + col * 202, 130 + row * 21, lang, 13, weight=600),
            label(
                202 + col * 202,
                130 + row * 21,
                f"{count / len(repos):.0%}",
                12,
                "muted",
                550,
                "mono",
                True,
            ),
        ]
    shapes += stat_footer(
        [
            (sum(r["stargazerCount"] for r in repos), "精选项目 Stars"),
            (sum(r["forkCount"] for r in repos), "精选项目 Forks"),
            (len(repos), "精选仓库"),
        ]
    )
    save("languages", 438, 244, "精选项目语言分布和仓库统计", shapes)


def card(key, repo):
    tag, desc = PROJECTS[key]
    name = repo["nameWithOwner"].split("/")[1]
    lang = language(repo)
    shapes = [
        frame(438, 164),
        pill(21, 14, tag, len(tag) * 7.6 + 22),
        label(
            415,
            30,
            f"★ {repo['stargazerCount']}    ⑂ {repo['forkCount']}",
            13,
            "sub",
            600,
            "mono",
            True,
        ),
        rect(21, 48, 3, 20, "teal", 2),
        label(32, 65, name, 18 if len(name) < 22 else 17, weight=670, css="mono"),
        label(415, 65, "↗", 18, "muted", end=True),
        label(21, 99, desc, 14, "sub"),
        rule(21, 125, 417, 125),
        dot(25, 145, COLORS.get(lang, "#8493a2"), 4),
        label(36, 149, lang, 13, weight=620, css="mono"),
        label(416, 149, "更新 " + repo["pushedAt"][:7], 12, "muted", end=True),
    ]
    save("repo-" + key, 438, 164, name + " · " + desc, shapes)


def section(key, title, tag):
    width = 24 + len(tag) * 7.6
    save(
        "section-" + key,
        900,
        33,
        title,
        [
            pill(1, 5, tag, width),
            label(width + 14, 23, title, 17, weight=660),
            rule(width + 31 + len(title) * 17, 17, 897, 17),
        ],
    )


def stack():
    groups = [
        ("BACKEND", "后端工程", ["Java", "Spring Boot"]),
        ("DATA", "数据存储", ["SQL", "MySQL", "Redis"]),
        ("TOOLING", "工具与游戏", ["IDEA", "Qt", "C++"]),
    ]
    shapes = [frame(900, 138)]
    for i, (tag, title, items) in enumerate(groups):
        x = 15 + i * 294
        shapes += [
            rect(x, 14, 282, 110, "bg", 9, "line"),
            label(x + 14, 40, tag, 12, "accent", 650, "mono cap"),
            label(x + 14, 59, title, 12, "muted"),
            rule(x + 14, 69, x + 267, 69),
        ]
        px = x + 14
        for item in items:
            width = len(item) * 8 + 24
            shapes += [
                rect(px, 81, width, 25, "panel", 6, "line"),
                dot(px + 9, 94, "var(--teal)", 2.5),
                label(px + 17, 98, item, 12, css="mono"),
            ]
            px += width + 7
    save("stack", 900, 138, "核心技术栈", shapes)


ASSET_URL = "https://raw.githubusercontent.com/ChenYilei2016/ChenYilei2016/main/assets"


def picture(name, alt, width="99%", mobile=False):
    def url(theme, variant):
        path = f"{theme}/{name}{variant}.svg"
        src = f"{ASSET_URL}/{path}"
        if name == "cover":
            digest = sha256((ASSETS / path).read_bytes()).hexdigest()[:12]
            return f"{src}?v={digest}"
        return src

    sources = ""
    if mobile:
        sources = (
            f'<source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="{url("dark", "-mobile")}">'
            f'<source media="(max-width: 600px)" srcset="{url("light", "-mobile")}">'
        )
    return (
        f'<picture>{sources}<source media="(prefers-color-scheme: dark)" srcset="{url("dark", "")}">'
        f'<img width="{width}" alt="{escape(alt, quote=True)}" src="{url("light", "")}"></picture>'
    )


def build(user, days):
    for theme in PALETTES:
        directory = ASSETS / theme
        directory.mkdir(exist_ok=True)
        (directory / "contributions.svg").write_text(snake(days, dark=theme == "dark"))
    repos = {
        k: user[k]
        for k in PROJECTS
        if user.get(k) and not user[k]["isPrivate"] and not user[k]["isFork"]
    }
    streak = activity_chart(days)
    metrics = [
        (sum(bool(v) for v in days.values()), "年度活跃日", "accent"),
        (sum(r["stargazerCount"] for r in repos.values()), "精选项目 Stars", "warm"),
        (f"{streak} 天", "最长连续活跃", "teal"),
        (user["followers"]["totalCount"], "关注者", "sub"),
    ]
    for mobile in (False, True):
        cover(user, metrics, max(days), mobile)
    language_chart(repos.values())
    for k, r in repos.items():
        card(k, r)
    stack()
    sections = [
        ("activity", "工程数据与语言分布", "METRICS"),
        ("projects", "精选开源项目", "PROJECTS"),
        ("stack", "核心技术栈", "TOOLKIT"),
        ("calendar", "年度贡献轨迹", "CALENDAR"),
    ]
    for key, title, tag in sections:
        section(key, title, tag)

    def row(*items):
        return '<p align="center">' + " ".join(items) + "</p>"

    def heading(i):
        key, title, _ = sections[i]
        return f'<a name="{key}"></a>\n' + row(picture("section-" + key, title))

    readme = [
        row(picture("cover", user["login"] + " · " + PROFILE_BIO, mobile=True)),
        row(
            " &nbsp;·&nbsp; ".join(
                f'<a href="#{key}">{title}</a>'
                for key, title in [
                    ("activity", "工程数据"),
                    ("projects", "精选项目"),
                    ("stack", "核心技术栈"),
                    ("calendar", "年度贡献轨迹"),
                ]
            )
        ),
        heading(0),
        row(
            picture("activity", "公开贡献活跃度", "49%"),
            picture("languages", "精选项目语言分布", "49%"),
        ),
        heading(1),
    ]
    cards = [
        f'<a href="https://github.com/{r["nameWithOwner"]}">'
        + picture("repo-" + k, r["nameWithOwner"] + " · " + PROJECTS[k][1], "49%")
        + "</a>"
        for k, r in repos.items()
    ]
    readme.extend(row(*cards[i : i + 2]) for i in range(0, len(cards), 2))
    readme.extend(
        [
            (
                "<details><summary>更多开源项目</summary>\n\n"
                "- [extension-spi](https://github.com/ChenYilei2016/extension-spi) · Java SPI 扩展工具\n"
                "- [amazon-advertiser-client-sdk-java](https://github.com/ChenYilei2016/amazon-advertiser-client-sdk-java) · Amazon Ads Java SDK\n\n"
                "</details>"
            ),
            heading(2),
            row(picture("stack", "Java、数据存储、工具与游戏")),
            heading(3),
            row(picture("contributions", "年度贡献贪吃蛇")),
            row(
                f'<sub>数据更新于 {max(days).isoformat()} · <a href="https://github.com/ChenYilei2016/ChenYilei2016/actions/workflows/contributions.yml">查看更新记录</a></sub>'
            ),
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
