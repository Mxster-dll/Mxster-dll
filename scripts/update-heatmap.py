"""Render the profile heatmap from GitHub's authenticated contribution calendar."""

import json
import os
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.request import Request, urlopen

API = "https://api.github.com/graphql"
LOGIN = "Mxster-dll"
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


def fetch_calendar(token, today=None):
    """Fetch the owner's native calendar; authentication is required for private activity."""
    if not token:
        raise RuntimeError(
            "GH_TOKEN is required. Configure the GH_PROFILE_TOKEN Actions secret "
            "with a token authorized for the Mxster-dll account."
        )

    today = today or datetime.now(timezone.utc).date()
    try:
        start = today.replace(year=today.year - 1)
    except ValueError:  # Feb 29 -> Feb 28 in the preceding non-leap year.
        start = today.replace(year=today.year - 1, day=28)

    query = """
    query($login: String!, $from: DateTime!, $to: DateTime!) {
      viewer { login }
      user(login: $login) {
        contributionsCollection(from: $from, to: $to) {
          contributionCalendar {
            totalContributions
            weeks { contributionDays { date contributionCount } }
          }
        }
      }
    }
    """
    payload = json.dumps({
        "query": query,
        "variables": {
            "login": LOGIN,
            "from": f"{start.isoformat()}T00:00:00Z",
            "to": f"{today.isoformat()}T23:59:59Z",
        },
    }).encode("utf-8")
    request = Request(
        API,
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "Content-Type": "application/json",
            "User-Agent": "Mxster-dll-profile-heatmap",
        },
    )
    with urlopen(request, timeout=30) as response:
        result = json.load(response)

    if result.get("errors"):
        raise RuntimeError(f"GitHub GraphQL error: {result['errors']}")
    data = result.get("data") or {}
    viewer = (data.get("viewer") or {}).get("login")
    if viewer != LOGIN:
        raise RuntimeError(f"GH_TOKEN must authenticate as {LOGIN}; got {viewer!r}")

    user = data.get("user")
    if not user:
        raise RuntimeError(f"GitHub user {LOGIN} was not found")
    calendar = user["contributionsCollection"]["contributionCalendar"]
    counts = {}
    for week in calendar["weeks"]:
        for entry in week["contributionDays"]:
            when = date.fromisoformat(entry["date"])
            count = entry["contributionCount"]
            if type(count) is not int or count < 0 or when in counts:
                raise ValueError("Invalid or duplicate daily contribution data")
            counts[when] = count

    days = []
    current = start
    while current <= today:
        if current not in counts:
            raise ValueError(f"GitHub contribution calendar is missing {current}")
        days.append((current, counts[current]))
        current += DAY

    total = sum(count for _, count in days)
    if total != calendar["totalContributions"]:
        raise ValueError(
            "Daily contribution sum does not match GitHub's native calendar total: "
            f"{total} != {calendar['totalContributions']}"
        )
    return days, total


def render(days, ink, palette, total):
    start, end = days[0][0], days[-1][0]
    sunday = start - ((start.weekday() + 1) % 7) * DAY
    start_x, start_y, step = 38, 28, 15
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
    return chr(10).join([*svg, "  </g>", "</svg>", ""])


def main():
    days, total = fetch_calendar(os.environ.get("GH_TOKEN"))
    ASSETS.mkdir(exist_ok=True)
    for theme, (ink, palette) in THEMES.items():
        (ASSETS / f"heatmap-{theme}.svg").write_text(
            render(days, ink, palette, total), encoding="utf-8", newline=chr(10)
        )
    counts = Counter(level(count) for _, count in days)
    print(
        f"{days[0][0]} to {days[-1][0]}: {total:,} contributions "
        + ", ".join(f"level {i}: {counts[i]}" for i in range(5))
    )


if __name__ == "__main__":
    main()
