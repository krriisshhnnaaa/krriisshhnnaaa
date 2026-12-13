"""Run 'python3 refresh.py' with GitHub CLI signed in to refresh the two data illustrations."""

import json
import random
import re
import subprocess
from pathlib import Path
from xml.etree import ElementTree
from xml.sax.saxutils import escape

ASSETS = Path(__file__).resolve().parent / "assets"
USER = "krriisshhnnaaa"
FISH = {
    "Python": ("tropical", "#ff9638", "#ff5141"),
    "HTML": ("tropical", "#ff8da1", "#ee4a77"),
    "C++": ("tang", "#41e8f8", "#1e89ef"),
    "JavaScript": ("tang", "#f9e458", "#ffa018"),
}


def school(repos):
    # Alternate currents. Keep the middle of the tank clear for the lettering.
    lanes = [(374, 26, 1), (65, 39, -1), (329, 34, 1),
             (403, 17, 1), (353, 26, -1), (32, 33, -1)]
    rng = random.Random(187)
    repos = sorted(repos, key=lambda r: (-r["stargazers_count"], r["name"]))
    for i, repo in enumerate(repos):
        column, row = divmod(i, len(lanes))
        y, seconds, direction = lanes[row]
        count = len(repos[row::len(lanes)])
        x = (column + 0.5 + rng.uniform(-0.22, 0.22)) * 1200 / count
        offset = 120 + (x if direction == 1 else 1200 - x)
        delay = offset / 1440 * seconds
        origin = -120 if direction == 1 else 1320
        stars = repo["stargazers_count"]
        size = min(1.65, 0.47 + 0.16 * stars)
        kind, body, fins = FISH.get(repo["language"], ("angel", "#c29afc", "#8551f5"))
        name = escape(repo["name"])
        yield (
            f'<g transform="translate({origin} {y + rng.randint(-5, 5)}) scale({direction} 1)">'
            f'<title>{name} · {stars} {"star" if stars == 1 else "stars"}</title>\n'
            f'<g transform="translate({offset:.1f} 0)" style="animation:drift {seconds}s linear -{delay:.2f}s infinite">'
            f'<g style="animation:bob {rng.uniform(3, 6):.1f}s ease-in-out -{i}s infinite">'
            f'<use xlink:href="#{kind}" fill="{body}" color="{fins}" transform="scale({size:.2f})"/></g></g></g>'
        )


def calendar(weeks):
    days = [w["contributionDays"] for w in weeks[-26:]]
    total = sum(day["contributionCount"] for week in days for day in week)
    dates = f'{days[0][0]["date"]} – {days[-1][-1]["date"]}'
    yield f'<text x="44" y="53" fill="#eeffff" font-family="sans-serif" font-size="32" font-weight="bold">{total} contributions</text>'
    yield f'<text x="414" y="52" fill="#a6c7e6" font-family="monospace" font-size="23">{dates}</text>'
    colors = ["#143354", "#096e86", "#0eb5bc", "#37e3cd", "#b5ffe6"]
    for x, week in enumerate(days):
        for y, day in enumerate(week):
            count = day["contributionCount"]
            level = min(4, count.bit_length())
            pulse = f' style="animation:glimmer 3s ease-in-out -{x * 0.12:.2f}s infinite"' if count else ""
            yield (
                f'<rect x="{45 + 28*x}" y="{80 + 28*y}" width="22" height="22" rx="6" '
                f'fill="{colors[level]}"{pulse}><title>{day["date"]} · {count}</title></rect>'
            )


def update(filename, key, lines):
    path = ASSETS / filename
    prefix, rest = path.read_text().split(f"<!-- {key}:start -->")
    _, suffix = rest.split(f"<!-- {key}:end -->")
    result = "\n".join([prefix + f"<!-- {key}:start -->", *lines, f"<!-- {key}:end -->" + suffix])
    ElementTree.fromstring(result)
    path.write_text(result)


if __name__ == "__main__":
    pages = json.loads(subprocess.check_output([
        "gh", "api", "--paginate", "--slurp", f"users/{USER}/repos?per_page=100"
    ]))
    query = """query($user:String!) { user(login:$user) { contributionsCollection {
      contributionCalendar { weeks { contributionDays { date contributionCount } } }
    } } }"""
    data = json.loads(subprocess.check_output([
        "gh", "api", "graphql", "-f", f"query={query}", "-f", f"user={USER}"
    ]))
    weeks = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    update("reef.svg", "fish", school([repo for page in pages for repo in page]))
    update("abyss.svg", "activity", calendar(weeks))

    # Browser motion preferences don't always propagate to embedded SVGs.
    stills = ASSETS / "still"
    stills.mkdir(exist_ok=True)
    for svg in ASSETS.glob("*.svg"):
        still = re.sub(r"<style>.*?</style>", "", svg.read_text(), flags=re.S)
        still = re.sub(r' style="animation:[^"]+"', "", still)
        ElementTree.fromstring(still)
        (stills / svg.name).write_text(still)
