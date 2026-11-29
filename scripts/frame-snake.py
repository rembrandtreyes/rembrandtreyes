#!/usr/bin/env python3
"""Put Platane/snk's contribution snake inside a card that matches the README.

snk draws the year as a 53 x 7 grid and sends the snake around a lane one cell
outside it, so on its own the snake wanders off the edge of the picture. This
wraps the whole thing, lane included, in the same rounded, bordered panel the
product cards use, with a small header (what it is, plus a less-to-more
legend) and the "eaten so far" bar turned into a slim track along the bottom.
Reduced-motion settings stop the snake and show the year as it is.

The refresh workflow runs it on snk's output before publishing:

    python3 scripts/frame-snake.py --out dist raw/snake-light.svg raw/snake-dark.svg

Without --out, files are rewritten in place. The theme comes from the file
name ("dark" in it means the dark palette), and a file that is already framed
is copied through untouched.
"""

from __future__ import annotations

import importlib.util
import re
import sys
from pathlib import Path

# Share the palette with the hero and the cards.
_here = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("cards", _here / "build-cards.py")
cards = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cards)
THEMES, EXTRA, num = cards.hero.THEMES, cards.EXTRA, cards.num

MARK = 'data-framed="1"'

# snk's coordinates: cells sit at 2 + 16k, 12 units wide, so the grid covers
# x 2..846 and y 2..110. The snake's lane is one 16-unit cell outside that.
LANE = (-16, -16, 864, 128)  # x0, y0, x1, y1
PAD = 28  # panel edge to lane, left and right
HEAD = 58  # panel top to lane top: room for the header row and its rule
FOOT = 44  # lane bottom to panel bottom: room for the progress track
BAR_Y = 144  # where snk puts its progress bar (12 tall)
TRACK_H = 4


def frame(src: str, theme: str) -> str:
    t, x = THEMES[theme], EXTRA[theme]
    style = re.search(r"<style>(.*?)</style>", src, re.S).group(1)
    body = src[src.index("</style>") + len("</style>"):src.rindex("</svg>")]
    bars = "".join(re.findall(r'<rect class="u [^"]*"[^>]*/>', body))
    snake = "".join(re.findall(r'<rect class="s [^"]*"[^>]*/>', body))
    cells = re.sub(r'<rect class="[us] [^"]*"[^>]*/>', "", body)
    cells = re.sub(r"<desc>.*?</desc>", "", cells, flags=re.S)
    active = len(re.findall(r'class="c c[0-9a-z]+"', cells))

    x0, y0 = LANE[0] - PAD, LANE[1] - HEAD
    x1, y1 = LANE[2] + PAD, LANE[3] + FOOT
    w, h = x1 - x0, y1 - y0
    gx0, gx1 = 2, 846  # the grid's outer edges; header and track line up with them
    head_y = y0 + 30
    rule_y = y0 + 44
    track_y = LANE[3] + 14
    track_x0, track_x1 = gx0, gx1

    legend = []
    lx = gx1 - 30  # "MORE" is right-aligned with the grid
    for i in range(4, -1, -1):
        legend.append(f'<rect x="{num(lx - 18 - (4 - i) * 14)}" y="{head_y - 9}" width="10" height="10" rx="2"'
                      f' fill="var(--c{i})" stroke="var(--cb)"/>')
    less_x = lx - 18 - 4 * 14 - 8

    extra_css = f"""
    .mono {{ font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; }}
    .pulse {{ transform-box: fill-box; transform-origin: center; animation: pulse 2.4s ease-out infinite; }}
    @keyframes pulse {{ from {{ opacity: .7; transform: scale(1); }} to {{ opacity: 0; transform: scale(2.6); }} }}
    @media (prefers-reduced-motion: reduce) {{
      * {{ animation: none !important; }}
      .s, .track {{ display: none; }}
    }}"""

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="{num(x0)} {num(y0)} {num(w)} {num(h)}" width="{num(w)}" height="{num(h)}" role="img" aria-labelledby="t" {MARK}>
  <title id="t">A year of GitHub contributions, {active} active days, with a snake eating its way through them.</title>
  <desc>Generated with https://github.com/Platane/snk, framed by scripts/frame-snake.py</desc>
  <style>{style}{extra_css}
  </style>
  <defs>
    <clipPath id="panel"><rect x="{num(x0 + 1)}" y="{num(y0 + 1)}" width="{num(w - 2)}" height="{num(h - 2)}" rx="16"/></clipPath>
    <clipPath id="track"><rect x="{track_x0}" y="{track_y}" width="{track_x1 - track_x0}" height="{TRACK_H}" rx="{TRACK_H / 2}"/></clipPath>
  </defs>
  <g clip-path="url(#panel)">
    <rect x="{num(x0)}" y="{num(y0)}" width="{num(w)}" height="{num(h)}" fill="{x["panel"]}"/>
    <path d="M{num(x0)} {rule_y}H{num(x1)}" stroke="{t["border"]}"/>
    {cells}
    <g class="track"><rect x="{track_x0}" y="{track_y}" width="{track_x1 - track_x0}" height="{TRACK_H}" rx="{TRACK_H / 2}" fill="var(--ce)"/>
    <g clip-path="url(#track)"><g transform="translate(0 {track_y}) scale(1 {num(TRACK_H / 12)}) translate(0 -{BAR_Y})">{bars}</g></g></g>
    {snake}
  </g>
  <rect x="{num(x0 + 1)}" y="{num(y0 + 1)}" width="{num(w - 2)}" height="{num(h - 2)}" rx="16" fill="none" stroke="{t["border"]}"/>

  <g class="mono" font-size="11" letter-spacing="1.4" fill="{t["muted"]}">
    <circle class="pulse" cx="{gx0 + 3.5}" cy="{head_y - 3.5}" r="3.5" fill="var(--cs)"/>
    <circle cx="{gx0 + 3.5}" cy="{head_y - 3.5}" r="3.5" fill="var(--cs)"/>
    <text x="{gx0 + 13}" y="{head_y}">A YEAR OF CONTRIBUTIONS · {active} ACTIVE DAYS</text>
    <text x="{num(less_x)}" y="{head_y}" text-anchor="end">LESS</text>
    {"".join(legend)}
    <text x="{gx1}" y="{head_y}" text-anchor="end">MORE</text>
  </g>
</svg>
"""


def main(args: list[str]) -> None:
    out = None
    if args[:1] == ["--out"]:
        out, args = Path(args[1]), args[2:]
        out.mkdir(parents=True, exist_ok=True)
    if not args:
        sys.exit(__doc__)
    for p in map(Path, args):
        src = p.read_text()
        dst = out / p.name if out else p
        theme = "dark" if "dark" in p.name else "light"
        dst.write_text(src if MARK in src else frame(src, theme))
        print(f"{p} -> {dst}: {'already framed' if MARK in src else 'framed, ' + theme}")


if __name__ == "__main__":
    main(sys.argv[1:])
