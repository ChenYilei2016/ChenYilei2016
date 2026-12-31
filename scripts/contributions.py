"""Render GitHub's public contribution calendar as an animated SVG."""

import sys
from datetime import date, timedelta
from html.parser import HTMLParser
from itertools import groupby
from pathlib import Path

from visuals import svg, text


class CalendarParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.days = {}

    def handle_starttag(self, tag, attrs):
        fields = dict(attrs)
        if tag == "td" and "data-date" in fields and "data-level" in fields:
            self.days[date.fromisoformat(fields["data-date"])] = int(
                fields["data-level"]
            )


def weekly_trend(dates, days):
    weeks = [
        sum(bool(days[day]) for day in group)
        for _, group in groupby(dates, key=lambda d: d.isocalendar()[:2])
    ]
    points = " ".join(
        f"{530 + i * 355 / (len(weeks) - 1):.1f},{48 - value * 4}"
        for i, value in enumerate(weeks)
    )
    return (
        "<g><title>每周活跃天数</title>"
        f'<polygon points="530,48 {points} 885,48" fill="var(--blue)" opacity=".09"/>'
        f'<polyline points="{points}" stroke="var(--blue)" stroke-width="1.7" '
        'stroke-linejoin="round" fill="none"/></g>'
    )


def render(days, dark=False, mobile=False):
    dates = sorted(days)
    if not (350 <= len(dates) <= 380) or (dates[-1] - dates[0]).days + 1 != len(dates):
        raise ValueError("Expected a complete yearly GitHub contribution calendar")
    sunday = dates[0] - timedelta(days=(dates[0].weekday() + 1) % 7)
    empty, head = ("#293647", "#aae0ff") if dark else ("#e8eef6", "#152e62")
    colors = (
        [empty, "#234d82", "#306cba", "#549ef6", "#a6dfff"]
        if dark
        else [empty, "#b5d5ff", "#71adff", "#3778e4", "#1a4be0"]
    )
    active = [bool(days[d]) for d in dates]
    runs = [len(list(group)) for flag, group in groupby(active) if flag]
    stats = [
        ("活跃天数", sum(active)),
        ("最长连续", max(runs, default=0)),
        ("当前连续", runs[-1] if active[-1] else 0),
    ]
    width, margin, top = (372, 7, 83) if mobile else (900, 12, 80)
    cols = (dates[-1] - sunday).days // 7 + 1
    step = (width - 2 * margin) / cols
    height = round(top + 7 * step + margin)
    parts = [
        "<style>@media(prefers-reduced-motion:reduce){.snake{display:none}.day{opacity:1!important}}</style>"
    ]
    for i, (title, n) in enumerate(stats):
        x = margin + (width // 3 if mobile else 167) * i
        parts.append(text(x, 20, title, 14, "muted"))
        parts.append(text(x, 49, f"{n} 天", 21 if mobile else 23, weight=550))
    if not mobile:
        parts.append(weekly_trend(dates, days))
    route = [(0, top + step / 2)]
    length = 0
    arrivals = {}
    cells = []

    def visit(x, y):
        nonlocal length
        px, py = route[-1]
        if px != x or py != y:
            length += abs(x - px) + abs(y - py)
            route.append((x, y))

    for day in dates:
        column, row = divmod((day - sunday).days, 7)
        x = margin + (column + 0.5) * step
        y = top + (row + 0.5) * step
        if (
            day.day == 1
            and column < cols - (3 if mobile else 2)
            and (not mobile or day.month % 2)
        ):
            parts.append(
                text(round(x - step / 2), top - 7, f"{day.month}月", 13, "muted")
            )
        level = days[day]
        if not 0 <= level < len(colors):
            raise ValueError(f"Unexpected contribution level {level}")
        cells.append((day, x, y, colors[level]))
        if level:
            visit(x, route[-1][1])
            visit(x, y)
            arrivals[day] = length
    visit(width + step, route[-1][1])
    side = step * 0.82
    for day, x, y, color in cells:
        parts.append(
            f'<rect class="day" x="{x - side / 2:.2f}" y="{y - side / 2:.2f}" width="{side:.2f}" height="{side:.2f}" rx="{side / 5:.2f}" fill="{color}">'
        )
        if day in arrivals and not mobile:
            fraction = arrivals[day] / length
            parts.append(
                f'<animate attributeName="opacity" calcMode="discrete" values="1;0.32;1" keyTimes="0;{fraction:.6f};1" dur="5s"/>'
            )
        parts.append("</rect>")
    if arrivals and not mobile:
        path = "M" + " L".join(f"{x:.2f} {y:.2f}" for x, y in route)
        parts.append(
            f'<g class="snake" visibility="hidden"><set attributeName="visibility" to="visible" dur="5s"/>'
            f'<path d="{path}" fill="none" stroke="{head}" stroke-width="8" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="23 {length + 32}">'
            f'<animate attributeName="stroke-dashoffset" from="23" to="{23 - length}" dur="5s"/></path>'
            f'<g><animateMotion path="{path}" rotate="auto" dur="5s"/><ellipse rx="6" ry="5" fill="{head}"/><circle cx="2" cy="-2" r="1.1" fill="#fff"/></g></g>'
        )
    return svg(width, height, "近一年公开贡献日历", parts, "dark" if dark else "light")


if __name__ == "__main__":
    parser = CalendarParser()
    parser.feed(Path(sys.argv[1]).read_text())
    Path(sys.argv[2]).write_text(render(parser.days))
