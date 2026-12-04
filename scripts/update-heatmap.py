"""Render the profile's rolling GitHub Heat data with fixed contribution bands."""

import json
from collections import Counter
from datetime import date, timedelta
from pathlib import Path
from urllib.request import Request, urlopen

API = "https://gh-heat.anishroy.com/api/Mxster-dll"
ASSETS = Path(__file__).resolve().parents[1] / "assets"
# Minimum daily count for each successive blue. Busy days do not rescale it.
THRESHOLDS = (1, 3, 6, 12)
THEMES = {
    "light": ("59636e", ("eaeef2", "b6d7fa", "70aff6", "2188ff", "005cc5")),
    "dark": ("9198a1", ("1c2128", "244c80", "316db7", "4493f8", "6cb6ff")),
}
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
DAY = timedelta(days=1)

def level(count):
    return sum(count >= threshold for threshold in THRESHOLDS)

def recent_days(payload):
    counts = {}
    for entry in payload["contributions"]:
        when = date.fromisoformat(entry["date"])
        count = entry["count"]
        if type(count) is not int or count < 0 or when in counts:
            raise ValueError("Invalid or duplicate daily contribution data")
        counts[when] = count

    end = max(counts)
    if end != date.fromisoformat(payload["range"]["end"][:10]):
        raise ValueError("Contribution data does not reach the end of its reported range")
    start = end - 364 * DAY
    # Require every day; a missing record is not a zero-contribution day.
    return [(start + i * DAY, counts[start + i * DAY]) for i in range(365)]

def render(days, ink, palette):
    start, end = days[0][0], days[-1][0]
    sunday = start - ((start.weekday() + 1) % 7) * DAY
    start_x, start_y, step = 38, 28, 15
    total = sum(count for _, count in days)
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="840" height="162" '
        'viewBox="0 0 840 162" role="img" aria-labelledby="title">',
        f'  <title id="title">{total:,} GitHub contributions from {start} to {end}</title>',
        f'  <g fill="#{ink}" font-family="-apple-system, BlinkMacSystemFont, Segoe UI, sans-serif" font-size="11">',
    ]
    for day, count in days:
        week, weekday = divmod((day - sunday).days, 7)
        x, y = start_x + step * week, start_y + step * weekday
        if day.day == 1:
            svg.append(f'    <text x="{x}" y="20">{MONTHS[day.month - 1]}</text>')
        svg.append(
            f'    <rect x="{x}" y="{y}" width="12" height="12" rx="2" '
            f'fill="#{palette[level(count)]}"><title>{day}: {count} contributions</title></rect>'
        )
    for row, name in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        svg.append(f'    <text x="32" y="{start_y + step * row + 9}" text-anchor="end">{name}</text>')
    labels = ["0"] + [f"{a}–{b - 1}" for a, b in zip(THRESHOLDS, THRESHOLDS[1:])]
    labels.append(f"{THRESHOLDS[-1]}+")
    for i, (label, color) in enumerate(zip(labels, palette)):
        x = 607 + 46 * i
        svg.append(
            f'    <rect x="{x}" y="140" width="12" height="12" rx="2" fill="#{color}" />'
            f'<text x="{x + 16}" y="150">{label}</text>'
        )
    return "\n".join([*svg, "  </g>", "</svg>", ""])

def main():
    request = Request(API, headers={"User-Agent": "Mxster-dll-profile-heatmap"})
    with urlopen(request, timeout=30) as response:
        days = recent_days(json.load(response))
    ASSETS.mkdir(exist_ok=True)
    for theme, (ink, palette) in THEMES.items():
        (ASSETS / f"heatmap-{theme}.svg").write_text(render(days, ink, palette), encoding="utf-8", newline="\n")
    counts = Counter(level(count) for _, count in days)
    print(f"{days[0][0]} to {days[-1][0]}: " + ", ".join(f"level {i}: {counts[i]}" for i in range(5)))

if __name__ == "__main__":
    main()
