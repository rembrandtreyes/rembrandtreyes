#!/usr/bin/env python3
"""Rebuild "Lately": one small card per repo I was recently active in.

Reads my public event feed (the last 90 days, newest 100 events), skips this
profile repo, and keeps the most recently active repos. Each gets a card in
assets/lately/<n>-{light,dark}.svg, n counting from 1, showing how long ago,
the repo's language, what happened (releases, a new repo, pushes, PRs), and a
strip of its activity over the last 14 days. The block between
<!-- RECENT:START --> and <!-- RECENT:END --> in README.md is rewritten to link
each card to its repo. Days are counted in Phoenix time.

The daily refresh workflow runs it. Needs an authenticated gh, or pass
--events with a saved feed (the JSON from users/<owner>/events/public).

    OWNER=rembrandtreyes LIMIT=5 python3 scripts/build-lately.py [--events feed.json]
"""

from __future__ import annotations

import html
import importlib.util
import json
import math
import os
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "lately"

# Share the palette with the hero and the cards.
_spec = importlib.util.spec_from_file_location("cards", Path(__file__).with_name("build-cards.py"))
cards = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cards)
THEMES, EXTRA, num, PAD = cards.hero.THEMES, cards.EXTRA, cards.num, cards.PAD

# GitHub's language colors: the cards' set plus the ones a new repo is likely to be.
LANG = {**cards.LANG, "JavaScript": "#f1e05a", "Swift": "#F05138", "Kotlin": "#A97BFF", "HTML": "#e34c26",
        "CSS": "#663399", "Java": "#b07219", "Ruby": "#701516", "C++": "#f34b7d", "C": "#555555",
        "Lua": "#000080", "Svelte": "#ff3e00", "Vue": "#41b883", "Astro": "#ff5a03", "Dockerfile": "#384d54"}

PHOENIX = timezone(timedelta(hours=-7))  # Arizona keeps standard time all year
DAYS = 14
LW, LH = 340, 168  # shown at 272px wide, like the other cards
MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"
SERIF = '"Iowan Old Style", "Palatino Linotype", Palatino, Georgia, serif'


def gh(path: str):
    out = subprocess.run(["gh", "api", path], capture_output=True, text=True)
    return json.loads(out.stdout) if out.returncode == 0 else None


def day(stamp: str):
    return datetime.fromisoformat(stamp.replace("Z", "+00:00")).astimezone(PHOENIX).date()


def summarize(events: list, owner: str, limit: int, today) -> list[dict]:
    repos: dict[str, list] = {}
    for e in events:
        if e["repo"]["name"] != f"{owner}/{owner}":
            repos.setdefault(e["repo"]["name"], []).append(e)
    items = []
    for repo, evs in repos.items():
        pushes = sum(e["type"] == "PushEvent" for e in evs)
        prs = sum(e["type"] == "PullRequestEvent" and e["payload"].get("action") == "opened" for e in evs)
        releases = sorted((e for e in evs if e["type"] == "ReleaseEvent"), key=lambda e: e["created_at"])
        created = any(e["type"] == "CreateEvent" and e["payload"].get("ref_type") == "repository" for e in evs)
        did = []
        if releases:
            did.append(f'released {releases[-1]["payload"].get("release", {}).get("tag_name", "")}'.strip())
        if created:
            did.append("created it")
        if pushes:
            did.append(f'{pushes} push{"es" if pushes > 1 else ""}')
        if prs:
            did.append(f'opened {prs} PR{"s" if prs > 1 else ""}')
        strip = [0] * DAYS
        for e in evs:
            ago = (today - day(e["created_at"])).days
            if 0 <= ago < DAYS:
                strip[DAYS - 1 - ago] += 1
        last = max(e["created_at"] for e in evs)
        items.append({"repo": repo, "name": repo.split("/", 1)[1] if repo.startswith(owner + "/") else repo,
                      "last": last, "ago": (today - day(last)).days, "did": did or ["active"], "strip": strip})
    items.sort(key=lambda i: i["last"], reverse=True)
    return items[:limit]


def when(ago: int) -> str:
    return "today" if ago == 0 else "yesterday" if ago == 1 else f"{ago} days ago"


def fit(text: str, size: float, width: float, per_char: float) -> str:
    room = int(width / (size * per_char))
    return text if len(text) <= room else text[:room - 1].rstrip() + "…"


def card(item: dict, t: dict, x: dict) -> str:
    lang = item.get("lang")
    ago = item["ago"]
    dot = x["live"] if ago <= 1 else x["amber"] if ago <= 7 else t["muted"]
    pulse = (f'<circle class="pulse" cx="{PAD + 3.5}" cy="26.5" r="3.5" fill="{dot}"/>' if ago <= 1 else "")
    right = ""
    if lang:
        label = lang.upper()
        lx = LW - PAD - len(label) * (6.6 + 1.4) - 9.5  # the same dot-to-text gap as on the left
        right = (f'<circle cx="{num(lx)}" cy="26.5" r="3.5" fill="{LANG.get(lang, t["muted"])}"/>'
                 f'<text x="{LW - PAD}" y="30" text-anchor="end">{html.escape(label)}</text>')
    # Drop trailing parts of the summary until it fits on one line.
    did = list(item["did"])
    while len(did) > 1 and len(", ".join(did)) > 36:
        did.pop()
    what = fit(", ".join(did), 15, LW - 2 * PAD, 0.47)
    name = fit(item["name"], 25, LW - 2 * PAD, 0.5)

    gap, base, tall = 3, 134, 22
    bw = (LW - 2 * PAD - gap * (DAYS - 1)) / DAYS
    peak = max(item["strip"]) or 1
    bars = []
    for i, n in enumerate(item["strip"]):
        bx = PAD + i * (bw + gap)
        if n:
            h = 4 + tall * math.sqrt(n / peak)
            fill, op = t["accent"], round(0.45 + 0.55 * n / peak, 2)
        else:
            h, fill, op = 2, x["tile_edge"], 1
        bars.append(f'<rect class="grow" x="{num(bx)}" y="{num(base - h)}" width="{num(bw)}" height="{num(h)}"'
                    f' rx="{num(min(2, h / 2))}" fill="{fill}" fill-opacity="{op}"'
                    f' style="animation-delay:{num(0.1 + i * 0.03)}s"/>')
    active = sum(1 for n in item["strip"] if n)
    title = (f'{item["name"]}, {when(ago)}: {", ".join(item["did"])}.'
             + (f" Written in {lang}." if lang else "")
             + f" Active on {active} of the last {DAYS} days.")
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {LW} {LH}" width="{LW}" height="{LH}" role="img" aria-labelledby="t">
  <title id="t">{html.escape(title)}</title>
  <style>
    .mono {{ font-family: {MONO}; }}
    .serif {{ font-family: {SERIF}; }}
    .pulse {{ transform-box: fill-box; transform-origin: center; animation: pulse 2.4s ease-out infinite; }}
    @keyframes pulse {{ from {{ opacity: .7; transform: scale(1); }} to {{ opacity: 0; transform: scale(2.6); }} }}
    .grow {{ transform-box: fill-box; transform-origin: bottom; animation: grow 1s cubic-bezier(.2,.7,.2,1) backwards; }}
    @keyframes grow {{ from {{ transform: scaleY(0); }} }}{cards.REDUCED}
  </style>
  <rect x="1" y="1" width="{LW - 2}" height="{LH - 2}" rx="16" fill="{x["panel"]}" stroke="{t["border"]}"/>
  <g class="mono" font-size="11" letter-spacing="1.4" fill="{t["muted"]}">
    {pulse}<circle cx="{PAD + 3.5}" cy="26.5" r="3.5" fill="{dot}"/>
    <text x="{PAD + 13}" y="30">{when(ago).upper()}</text>
    {right}
  </g>
  <text class="serif" x="{PAD - 1}" y="66" font-size="25" fill="{t["fg"]}">{html.escape(name)}</text>
  <text class="serif" x="{PAD}" y="90" font-size="15" fill="{t["muted"]}">{html.escape(what)}</text>
  {"".join(bars)}
  <g class="mono" font-size="9" letter-spacing="1.2" fill="{t["muted"]}" fill-opacity=".8">
    <text x="{PAD}" y="152">{DAYS} DAYS</text>
    <text x="{LW - PAD}" y="152" text-anchor="end">TODAY</text>
  </g>
</svg>
"""


def readme_block(items: list[dict]) -> str:
    if not items:
        return "<sub>Quiet lately: nothing public in the last 90 days.</sub>"
    rows = []
    for n, item in enumerate(items, 1):
        alt = f'{item["name"]}, {when(item["ago"])}: {", ".join(item["did"])}.'
        rows.append(f'  <a href="https://github.com/{item["repo"]}"><picture>'
                    f'<source media="(prefers-color-scheme: dark)" srcset="assets/lately/{n}-dark.svg">'
                    f'<img alt="{html.escape(alt)}" src="assets/lately/{n}-light.svg" width="272"></picture></a>')
    return '<p align="center">\n' + "\n".join(rows) + "\n</p>"


def main(args: list[str]) -> None:
    owner = os.environ.get("OWNER", "rembrandtreyes")
    limit = int(os.environ.get("LIMIT", "5"))
    if args[:1] == ["--events"]:
        events = json.loads(Path(args[1]).read_text())
    else:
        events = gh(f"users/{owner}/events/public?per_page=100")
        if events is None:
            sys.exit("could not read the event feed; is gh signed in?")
    items = summarize(events, owner, limit, datetime.now(PHOENIX).date())
    for item in items:
        item["lang"] = (gh(f"repos/{item['repo']}") or {}).get("language")

    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob("*.svg"):
        old.unlink()
    for n, item in enumerate(items, 1):
        for theme, t in THEMES.items():
            (OUT / f"{n}-{theme}.svg").write_text(card(item, t, EXTRA[theme]))
        print(f"card {n}: {item['name']} ({when(item['ago'])}, {', '.join(item['did'])})")

    readme = ROOT / "README.md"
    src = readme.read_text()
    start, end = "<!-- RECENT:START -->", "<!-- RECENT:END -->"
    head, rest = src.split(start, 1)
    _, tail = rest.split(end, 1)
    readme.write_text(f"{head}{start}\n{readme_block(items)}\n{end}{tail}")


if __name__ == "__main__":
    main(sys.argv[1:])
