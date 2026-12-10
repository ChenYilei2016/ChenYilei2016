"""Render GitHub's public contribution calendar as an animated SVG."""
import sys
from datetime import date, timedelta
from html.parser import HTMLParser
from pathlib import Path


class CalendarParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.days = {}

    def handle_starttag(self, tag, attrs):
        fields = dict(attrs)
        if tag == "td" and "data-date" in fields and "data-level" in fields:
            self.days[date.fromisoformat(fields["data-date"])] = int(fields["data-level"])


def render(days):
    dates = sorted(days)
    if not (350 <= len(dates) <= 380) or (dates[-1] - dates[0]).days + 1 != len(dates):
        raise ValueError("Expected a complete yearly GitHub contribution calendar")
    sunday = dates[0] - timedelta(days=(dates[0].weekday() + 1) % 7)
    colors = ["var(--empty)", "#2e675e", "#33917a", "#55bc9d", "#7fe1bb"]
    active = sum(level > 0 for level in days.values())
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 920 205" role="img" aria-label="年度贡献轨迹">',
             '<style>:root{--bg:#0a1221;--empty:#1b2d41;--ink:#c0cfe4;--snake:#74d9ff}@media(prefers-color-scheme:dark){:root{--bg:#152536;--empty:#2c4250;--ink:#d6e6ee;--snake:#60d7de}}@media(prefers-reduced-motion:reduce){.snake{display:none}.day{opacity:1!important}}</style>',
             '<rect width="920" height="205" rx="14" fill="var(--bg)"/>',
             f'<text x="28" y="35" fill="var(--ink)" font-family="sans-serif" font-size="17">{dates[0]:%Y.%m.%d} — {dates[-1]:%Y.%m.%d}　·　{active} 个活跃日</text>']
    route = [(16, 65)]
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
        x, y = 32 + column * 16, 65 + row * 16
        level = days[day]
        if not 0 <= level < len(colors):
            raise ValueError(f"Unexpected contribution level {level}")
        cells.append((day, x, y, colors[level]))
        if level:
            visit(x, route[-1][1])
            visit(x, y)
            arrivals[day] = length
    visit(904, route[-1][1])
    for day, x, y, color in cells:
        parts.append(f'<rect class="day" x="{x-5}" y="{y-5}" width="11" height="11" rx="3" fill="{color}">')
        if day in arrivals:
            fraction = arrivals[day] / length
            parts.append(f'<animate attributeName="opacity" calcMode="discrete" values="1;0.24;1" keyTimes="0;{fraction:.6f};1" dur="15s" repeatCount="indefinite"/>')
        parts.append('</rect>')
    path = 'M' + ' L'.join(f'{x} {y}' for x, y in route)
    parts.extend([f'<g class="snake"><path d="{path}" fill="none" stroke="var(--snake)" stroke-width="8" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="23 {length + 32}"><animate attributeName="stroke-dashoffset" from="23" to="{23-length}" dur="15s" repeatCount="indefinite"/></path>',
                  f'<g><animateMotion path="{path}" rotate="auto" dur="15s" repeatCount="indefinite"/><ellipse rx="6" ry="5" fill="var(--snake)"/><circle cx="2" cy="-2" r="1.1" fill="#342818"/></g></g>',
                  '</svg>'])
    return '\n'.join(parts) + '\n'


if __name__ == '__main__':
    parser = CalendarParser()
    parser.feed(Path(sys.argv[1]).read_text())
    Path(sys.argv[2]).write_text(render(parser.days))
