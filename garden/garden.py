"""Draws the contribution garden.

1. Ask GitHub for the public contribution calendar.
2. Turn each week into a plant. Busier weeks get taller, brighter flowers.
3. Put the plants into template.svg and save the result as assets/garden.svg.

It uses only Python's standard library, so there is nothing to install.
"""
import json
import os
import random
import urllib.request
from pathlib import Path

HERE = Path(__file__).parent
OUT = HERE.parent / "assets" / "garden.svg"
ROWS, COLUMNS = 4, 13
WEEKS = ROWS * COLUMNS  # one year

GREEN, PINK, STEM, TEXT = "#39ff14", "#ff2f92", "#0f5c24", "#8fe6a3"

# A week needs at least this many contributions to reach levels 1, 2, 3 and 4.
STEPS = [1, 3, 8, 16]

# level: (stem height, petal length, petal angles, outline, fill)
FLOWERS = {
    2: (20, 18, [-34, 34, 0], PINK, "#7a1547"),
    3: (32, 23, [-62, 62, -30, 30, 0], PINK, "#7a1547"),
    4: (44, 30, [-84, 84, -54, 54, -26, 26, 0], GREEN, "#0c4a1a"),
}

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        weeks { contributionDays { contributionCount } }
      }
    }
  }
}
"""


def fetch_weeks(login, token):
    """Return the last WEEKS weeks of the calendar, oldest first."""
    body = json.dumps({"query": QUERY, "variables": {"login": login}}).encode()
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=body,
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        data = json.load(response)
    if data.get("errors"):
        raise SystemExit(f"GitHub returned an error: {data['errors']}")
    calendar = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    return calendar["weeks"][-WEEKS:]


def count(week):
    return sum(day["contributionCount"] for day in week["contributionDays"])


def petal(length, width):
    """One petal, pointing up from 0,0."""
    return (
        f"M0 0C{-width * .95:.0f} {-length * .28:.0f} {-width * .72:.0f} {-length * .7:.0f} 0 {-length}"
        f"C{width * .72:.0f} {-length * .7:.0f} {width * .95:.0f} {-length * .28:.0f} 0 0Z"
    )


def plant(level):
    """Draw one week. Level 0 is a seed, 1 is a bud, 2 to 4 are flowers."""
    if level == 0:
        return f'<ellipse rx="5" ry="2.5" fill="{STEM}"/>'
    if level == 1:
        return (
            f'<path d="M0 0V-10" stroke="{GREEN}" stroke-width="2.5" opacity=".8"/>'
            f'<path d="{petal(15, 8)}" transform="translate(0 -8)" fill="{STEM}" stroke="{GREEN}" stroke-width="1.6"/>'
        )
    height, length, angles, outline, fill = FLOWERS[level]
    glow = f'<circle cy="{-height - 10}" r="40" fill="url(#g2)"/>' if level == 4 else ""
    petals = "".join(f'<path d="{petal(length, length * .42)}" transform="rotate({a})"/>' for a in angles)
    return (
        f'<path d="M0 0V{-height}" stroke="{GREEN}" stroke-width="2.5" opacity=".8"/>{glow}'
        f'<g transform="translate(0 {-height + 2})" fill="{fill}" stroke="{outline}" stroke-width="1.8">{petals}</g>'
    )


def plants(weeks):
    """Lay the weeks out as a garden bed, oldest at the back left, newest at the front right."""
    rng = random.Random(1)  # fixed seed, so the file changes only when the data does
    parts = []
    for row in range(ROWS):
        y = 226 + row * 70
        spacing = 50 + row * 2
        scale = 1 + row * 0.12
        left = 400 - (COLUMNS - 1) / 2 * spacing
        line = f"M{left - 30:.0f} {y}H{left + (COLUMNS - 1) * spacing + 30:.0f}"
        parts.append(
            f'<path d="{line}" stroke="{STEM}" stroke-width="2"/>'
            f'<path class="q" pathLength="100" style="--d:{rng.uniform(5, 8):.1f}s;--w:{-rng.uniform(0, 6):.1f}s" '
            f'd="{line}" stroke="{GREEN}" stroke-width="3" stroke-linecap="round"/>'
        )
        for column, week in enumerate(weeks[row * COLUMNS : (row + 1) * COLUMNS]):
            level = sum(count(week) >= step for step in STEPS)
            delay = 0.3 + (row * COLUMNS + column) * 0.05
            parts.append(
                f'<g transform="translate({left + column * spacing:.0f} {y}) scale({scale:.2f})">'
                f'<g class="f" style="--w:{delay:.2f}s">{plant(level)}</g></g>'
            )
    return "".join(parts)


def total(weeks):
    """Write the total. The template stores each digit as a shape named n0 to n9."""
    digits = str(sum(count(week) for week in weeks))
    step = 15.6
    shapes = "".join(f'<use href="#n{d}" x="{i * step:.1f}"/>' for i, d in enumerate(digits))
    return f'<g transform="translate(34 496)" fill="{TEXT}">{shapes}<use href="#nw" x="{(len(digits) + 1) * step:.1f}"/></g>'


def draw(weeks):
    svg = (HERE / "template.svg").read_text()
    return svg.replace("<!--PLANTS-->", plants(weeks)).replace("<!--TOTAL-->", total(weeks))


if __name__ == "__main__":
    OUT.write_text(draw(fetch_weeks(os.environ["PROFILE"], os.environ["GITHUB_TOKEN"])))
    print(f"Saved {OUT}")
