"""Build the GitHub profile and a local preview from the same public snapshot."""

import argparse
import json
from collections import Counter
from hashlib import sha256
from html import escape
from pathlib import Path

from contributions import CalendarParser
from contributions import render as snake
from visuals import ASSETS, PALETTES, icon, line, save, text

PROFILE_BIO = "前阿里 Java 开发，AI 重度病友。"
PROJECTS = {
    "console": (
        "Maintain Console",
        "远程运行 Groovy 脚本，查看 Java 服务状态。",
        "terminal",
        "blue",
    ),
    "gateway": (
        "CYL Open Platform",
        "配置、发布 API，管理租户权限并追踪调用。",
        "blocks",
        "teal",
    ),
    "plugin": (
        "MySQL2H2 Plus",
        "在 IDEA 里将 MySQL 建表语句转换为 H2。",
        "database",
        "orange",
    ),
    "game": ("MyTankWar", "用 C++ 和 Qt 实现多人联网坦克对战。", "gamepad-2", "green"),
    "replay": (
        "Bili Replay Submit",
        "把 B 站直播回放按两小时切片并自动投稿。",
        "video",
        "pink",
    ),
    "context": (
        "X Reply Context",
        "在 X 的通知和回复里查看对话上下文。",
        "messages-square",
        "blue",
    ),
}
LANGUAGES = {"Java": "#c67a43", "C++": "#3178c6", "JavaScript": "#e7b530"}
TOOLS = [
    ("java", "Java"),
    ("spring", "Spring Boot"),
    ("mysql", "MySQL"),
    ("redis", "Redis"),
    ("intellij-idea", "IDEA"),
    ("javascript", "JavaScript"),
    ("c-plusplus", "C++"),
    ("qt", "Qt"),
]
ASSET_URL = "https://raw.githubusercontent.com/ChenYilei2016/ChenYilei2016/main/assets"


def skyline(days):
    """Project the last 15 weeks of activity into seven rows of isometric tiles."""
    fills = [
        ("#1c345d", "#12284b", "#142042", 3),
        ("#3565db", "#234cb9", "#1d3888", 12),
        ("#459fff", "#2563e0", "#2249aa", 24),
        ("#50d9f2", "#1f9de8", "#1861ce", 39),
        ("#aeffed", "#38dccf", "#1699ca", 57),
    ]
    parts = ["<defs>"]
    for level, (top, left, right, h) in enumerate(fills):
        parts.append(
            f'<g id="level{level}" stroke="#87c8ff" stroke-opacity=".2" stroke-width=".6">'
            f'<path d="M-18 {-h}l18 7.5V7.5l-18 -7.5Z" fill="{left}"/>'
            f'<path d="M18 {-h}l-18 7.5V7.5l18 -7.5Z" fill="{right}"/>'
            f'<path d="M-18 {-h}l18 -7.5 18 7.5 -18 7.5Z" fill="{top}"/></g>'
        )
    parts.append("</defs>")
    dates = sorted(days)
    # Render the back row first; align the current week to Sunday like GitHub's grid.
    last = dates[-1]
    for col in reversed(range(15)):
        for row in range(7):
            offset = (14 - col) * 7 + (last.weekday() + 1) % 7 - row
            if offset < 0:
                continue
            level = days[dates[-offset - 1]]
            x, y = 444 + (col + row) * 20, 155 + (row - col) * 8.5
            parts.append(f'<use href="#level{level}" x="{x}" y="{y}"/>')
    return "".join(parts)


def cover(user, repos, days, mobile):
    width, height = (372, 172) if mobile else (900, 188)
    x = 19 if mobile else 32
    art = (
        "translate(79 17) scale(.33 .35)" if mobile else "translate(24 33) scale(1 .68)"
    )
    shapes = [
        f"""<defs>
<linearGradient id="sky"><stop stop-color="#0b172c"/><stop offset="1" stop-color="#102c56"/></linearGradient>
<linearGradient id="fade"><stop offset="{".61" if mobile else ".32"}" stop-color="#0b172c"/><stop offset="{".75" if mobile else ".57"}" stop-color="#0b172c" stop-opacity="0"/></linearGradient>
<pattern id="grid" width="40" height="17" patternUnits="userSpaceOnUse"><path d="M0 0L40 17M0 17L40 0" fill="none" stroke="#7dbbff" stroke-opacity=".15" stroke-width=".7"/></pattern>
<clipPath id="bounds"><rect width="{width}" height="{height}" rx="12"/></clipPath></defs>
<g clip-path="url(#bounds)"><rect width="100%" height="100%" fill="url(#sky)"/>
<rect width="100%" height="100%" fill="url(#grid)"/>
<g transform="{art}">{skyline(days)}</g>
<rect width="100%" height="100%" fill="url(#fade)"/></g>""",
        '<g style="--ink:#f9fbff;--sub:#d5e4fa;--muted:#b1c7e4">',
        text(
            x,
            47 if mobile else 64,
            user["login"],
            30 if mobile else 45,
            weight=600,
            spacing=-1.25,
        ),
        text(x, 79 if mobile else 103, PROFILE_BIO, 16 if mobile else 19, "sub"),
    ]
    stats = [
        (user["repositories"]["totalCount"], "公开仓库"),
        (sum(r["stargazerCount"] for r in repos), "精选项目获星"),
        (user["followers"]["totalCount"], "关注者"),
    ]
    for index, (value, name) in enumerate(stats):
        cx = x + (0, 106, 235)[index] if mobile else x + (0, 139, 308)[index]
        if mobile:
            shapes.append(text(cx, 126, value, 21, weight=550))
            shapes.append(text(cx, 151, name, 14, "muted"))
        else:
            shapes.append(
                f'<text x="{cx}" y="157" font-size="24" font-weight="550" fill="var(--ink)">{value}'
                f'<tspan dx="8" font-size="15" font-weight="400" fill="var(--muted)">{name}</tspan></text>'
            )
    shapes.append("</g>")
    mobile_columns = (0, 92, 212, 304)
    for i, (key, name) in enumerate(TOOLS):
        if mobile:
            tx, ty, size = mobile_columns[i % 4], height + 14 + (i // 4) * 34, 20
        else:
            tx = (5, 107, 266, 397, 511, 614, 765, 846)[i]
            ty, size = height + 18, 24
        if key in ("java", "mysql"):
            shapes.append(
                f'<rect x="{tx - 1}" y="{ty - 1}" width="{size + 2}" height="{size + 2}" rx="4" fill="#fff"/>'
            )
        shapes.append(icon(key, tx, ty, size))
        shapes.append(
            text(
                tx + size + 6,
                ty + (15 if mobile else 18),
                name,
                14 if mobile else 16,
                weight=500,
            )
        )
    save(
        "cover",
        width,
        height + (73 if mobile else 48),
        user["login"] + " · " + PROFILE_BIO,
        shapes,
        mobile,
    )


def language(repo):
    return (repo["primaryLanguage"] or {}).get("name", "未标注")


def project_row(key, repo, mobile):
    title, desc, glyph, color = PROJECTS[key]
    width, height = (372, 106) if mobile else (900, 82)
    lang = language(repo)
    bx, by, side = (0, 13, 34) if mobile else (4, 17, 48)
    glyph_size = 20 if mobile else 26
    inset = (side - glyph_size) // 2
    shapes = [
        line(0, 0.5, width, 0.5),
        f'<rect x="{bx}" y="{by}" width="{side}" height="{side}" rx="9" fill="var(--{color})" opacity=".11"/>',
        icon("ui-" + glyph, bx + inset, by + inset, glyph_size, color),
        text(
            45 if mobile else 69,
            36 if mobile else 34,
            title,
            18 if mobile else 20,
            weight=600,
            spacing=-0.45,
        ),
        text(
            0 if mobile else 69, 66 if mobile else 61, desc, 15 if mobile else 16, "sub"
        ),
        icon("ui-arrow-up-right", width - 23, 21 if mobile else 31, 19),
    ]
    cy = 90 if mobile else 46
    lx = 4 if mobile else 500
    shapes += [
        f'<circle cx="{lx}" cy="{cy - 5}" r="4.5" fill="{LANGUAGES.get(lang, "#7f93a8")}"/>',
        text(lx + 12, cy, lang, 13 if mobile else 15, "sub"),
    ]
    for symbol, field, x in [
        ("star", "stargazerCount", 120 if mobile else 630),
        ("git-fork", "forkCount", 187 if mobile else 710),
    ]:
        shapes += [
            icon("ui-" + symbol, x, cy - 13, 16),
            text(x + 22, cy, repo[field], 14 if mobile else 15, "sub", 500),
        ]
    shapes.append(
        text(
            368 if mobile else 849,
            cy,
            repo["pushedAt"][:7],
            13 if mobile else 14,
            "muted",
            anchor="end",
        )
    )
    save("repo-" + key, width, height, title + " · " + desc, shapes, mobile)


def picture(name, alt):
    def url(theme, variant=""):
        path = f"{theme}/{name}{variant}.svg"
        version = sha256((ASSETS / path).read_bytes()).hexdigest()[:10]
        return f"{ASSET_URL}/{path}?v={version}"

    loading = ' loading="lazy"' if name == "contributions" else ""
    return (
        "<picture>"
        f'<source media="(max-width: 620px) and (prefers-color-scheme: dark)" srcset="{url("dark", "-mobile")}">'
        f'<source media="(max-width: 620px)" srcset="{url("light", "-mobile")}">'
        f'<source media="(prefers-color-scheme: dark)" srcset="{url("dark")}">'
        f'<img width="100%"{loading} alt="{escape(alt, quote=True)}" src="{url("light")}"></picture>'
    )


def profile_html(user, repos, days):
    rows = []
    for key, repo in repos.items():
        title, desc, _, _ = PROJECTS[key]
        alt = f"{title} · {desc} {language(repo)} · {repo['stargazerCount']} Stars · {repo['forkCount']} Forks"
        image = picture("repo-" + key, alt)
        rows.append(f'<a href="https://github.com/{repo["nameWithOwner"]}">{image}</a>')

    counts = Counter(language(r) for r in repos.values())
    summary = "、".join(f"{lang} {n} 个" for lang, n in counts.most_common())
    forks = sum(repo["forkCount"] for repo in repos.values())
    base = f"https://github.com/{user['login']}"
    cover_alt = (
        f"{user['login']} · {PROFILE_BIO} "
        + "、".join(name for _, name in TOOLS)
        + "，右图为近 15 周的 GitHub 贡献。"
    )
    return (
        "\n\n".join(
            [
                f'<p id="stack">{picture("cover", cover_alt)}</p>',
                '<h3 id="projects">精选开源项目</h3>',
                "<p>" + "\n".join(rows) + "</p>",
                (
                    "<details><summary>更多项目与统计</summary>\n"
                    f"<p>精选项目按主语言统计，{summary}，共 {forks} 次 Fork。</p>\n"
                    f'<ul><li><a href="{base}/extension-spi">extension-spi</a> · Java SPI 扩展工具</li>\n'
                    f'<li><a href="{base}/amazon-advertiser-client-sdk-java">amazon-advertiser-client-sdk-java</a> · Amazon Ads Java SDK</li></ul>\n'
                    "</details>"
                ),
                '<h3 id="activity">年度贡献</h3>',
                f'<p id="calendar">{picture("contributions", "近一年公开贡献日历")}</p>',
                (
                    f"<p><sub>{user['createdAt'][:4]} 年加入 GitHub · "
                    f'<a href="{base}/{user["login"]}/actions/workflows/contributions.yml">更新于 {max(days)}</a>'
                    ' · <a href="assets/icons/NOTICE.md">素材说明</a></sub></p>'
                ),
            ]
        )
        + "\n"
    )


def build(user, days):
    repos = {
        key: user[key]
        for key in PROJECTS
        if user.get(key) and not user[key]["isPrivate"] and not user[key]["isFork"]
    }
    for mobile in (False, True):
        for theme in PALETTES:
            path = (
                ASSETS
                / theme
                / ("contributions-mobile.svg" if mobile else "contributions.svg")
            )
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_text(snake(days, dark=theme == "dark", mobile=mobile))
        cover(user, repos.values(), days, mobile)
        for key, repo in repos.items():
            project_row(key, repo, mobile)
    markup = profile_html(user, repos, days)
    Path("README.md").write_text(markup)
    template = Path(__file__).with_name("preview.html").read_text()
    Path("preview.html").write_text(
        template.replace("<!-- profile -->", markup.replace(ASSET_URL, "./assets"))
    )


if __name__ == "__main__":
    args = argparse.ArgumentParser()
    args.add_argument("snapshot", type=Path)
    args.add_argument("calendar", type=Path)
    files = args.parse_args()
    parser = CalendarParser()
    parser.feed(files.calendar.read_text())
    build(json.loads(files.snapshot.read_text())["data"]["user"], parser.days)
