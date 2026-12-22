"""The star pond: visitors open an issue called "Leave a star" and get a star in the picture.

How it works
1. "draw" looks for open issues with that title and adds each author to stars.json.
2. It places the newest stars on template.svg and saves the result as assets/pond.svg.
3. "close" closes each issue once its star is saved.

Only the author's username is used. Whatever they type in the issue is ignored.
To remove a star, delete the name from stars.json.
"""
import json
import os
import re
import sys
import urllib.request
from pathlib import Path

HERE = Path(__file__).parent
STARS = HERE / "stars.json"
OUT = HERE.parent / "assets" / "pond.svg"
TITLE = "leave a star"

COLORS = ["#5effb1", "#7df9ff", "#c3a6ff", "#ff9fe3", "#ffc59e"]
# Where the newest stars float: x, y. The picture is 800 wide and 460 tall.
SPOTS = [(400, 70), (190, 120), (610, 120), (130, 212), (670, 212), (230, 300), (570, 300), (400, 355)]
SPARKLE = "M0-20C2-4 4-2 20 0C4 2 2 4 0 20C-2 4-4 2-20 0C-4-2-2-4 0-20Z"
USERNAME = re.compile(r"[A-Za-z0-9-]{1,39}")


def github(path, method="GET", data=None):
    request = urllib.request.Request(
        f"https://api.github.com/repos/{os.environ['GITHUB_REPOSITORY']}/{path}",
        data=json.dumps(data).encode() if data else None,
        method=method,
        headers={
            "Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}",
            "Accept": "application/vnd.github+json",
        },
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def requests():
    """Open "Leave a star" issues, oldest first. Pull requests and other issues are skipped."""
    issues = github("issues?state=open&sort=created&direction=asc&per_page=100")
    return [i for i in issues if "pull_request" not in i and i["title"].strip().lower() == TITLE]


def add(stars, names):
    """Add new names to the end. Everyone gets one star."""
    for name in names:
        if USERNAME.fullmatch(name) and name not in stars:
            stars.append(name)
    return stars


def picture(stars):
    newest = stars[-len(SPOTS):]
    first = len(stars) - len(newest)
    drawn = ""
    for i, name in enumerate(newest):
        number = first + i  # a star keeps its spot and colour until a newer one takes the spot
        x, y = SPOTS[number % len(SPOTS)]
        label = name if len(name) <= 18 else name[:17] + "…"  # long names would run off the edge
        drawn += (
            f'<g transform="translate({x} {y})"><g class="fo" style="--d:{5 + i % 4}s">'
            f'<path d="{SPARKLE}" fill="{COLORS[number % len(COLORS)]}"/>'
            f'<text y="44">{label}</text></g></g>'
        )
    count = f"{len(stars)} star{'' if len(stars) == 1 else 's'} so far"
    svg = (HERE / "template.svg").read_text(encoding="utf-8")
    return svg.replace("<!--STARS-->", f'<g class="names">{drawn}<text x="400" y="442">{count}</text></g>')


if __name__ == "__main__":
    stars = json.loads(STARS.read_text())
    if sys.argv[1] == "draw":
        stars = add(stars, [issue["user"]["login"] for issue in requests()])
        STARS.write_text(json.dumps(stars, indent=2) + "\n")
        OUT.write_text(picture(stars), encoding="utf-8")
    elif sys.argv[1] == "close":
        for issue in requests():
            if issue["user"]["login"] in stars:
                github(f"issues/{issue['number']}", "PATCH", {"state": "closed", "state_reason": "completed"})
