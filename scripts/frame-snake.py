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

Each input also gives a narrow frame for phones, named with "-narrow" before
the theme (snake-light.svg gives snake-narrow-light.svg). Without --out, files
are rewritten in place. The theme comes from the file name ("dark" in it means
the dark palette), and a file that is already framed is copied through
untouched.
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
BAR_Y = 144  # where snk puts its progress bar (12 tall)

# Two frames. The wide one sits in the README at full width. The narrow one is
# for phones, where the picture shows at about a third of its size: the same
# grid and snake, with a tighter edge, a two-line header in bigger type, and a
# thicker progress track, so the words stay legible.
WIDE = {"pad": 28, "head": 58, "foot": 44, "font": 11, "ls": 1.4, "swatch": 10, "track": 4, "rows": 1}
NARROW = {"pad": 20, "head": 120, "foot": 46, "font": 26, "ls": 2.4, "swatch": 22, "track": 8, "rows": 2}


def frame(src: str, theme: str, lay: dict = WIDE) -> str:
    t, x = THEMES[theme], EXTRA[theme]
    style = re.search(r"<style>(.*?)</style>", src, re.S).group(1)
    body = src[src.index("</style>") + len("</style>"):src.rindex("</svg>")]
    bars = "".join(re.findall(r'<rect class="u [^"]*"[^>]*/>', body))
    snake = "".join(re.findall(r'<rect class="s [^"]*"[^>]*/>', body))
    cells = re.sub(r'<rect class="[us] [^"]*"[^>]*/>', "", body)
    cells = re.sub(r"<desc>.*?</desc>", "", cells, flags=re.S)
    active = len(re.findall(r'class="c c[0-9a-z]+"', cells))

    f, ls, sw = lay["font"], lay["ls"], lay["swatch"]
    x0, y0 = LANE[0] - lay["pad"], LANE[1] - lay["head"]
    x1, y1 = LANE[2] + lay["pad"], LANE[3] + lay["foot"]
    w, h = x1 - x0, y1 - y0
    gx0, gx1 = 2, 846  # the grid's outer edges; header and track line up with them
    rule_y = LANE[1] - 14
    track_y, th = LANE[3] + 14, lay["track"]
    if lay["rows"] == 1:  # what it is, then the legend, on one line
        title_y = legend_y = y0 + 30
        title = f"A YEAR OF CONTRIBUTIONS · {active} ACTIVE DAYS"
        count = ""
    else:  # what it is on the first line; the count and legend under it
        title_y, legend_y = y0 + 48, y0 + 92
        title = "A YEAR OF CONTRIBUTIONS"
        count = f'<text x="{gx0}" y="{legend_y}">{active} ACTIVE DAYS</text>'

    # LESS, five swatches, MORE, right-aligned with the grid.
    more_w = 4 * (0.6 * f + ls)
    gap, step = f * 6 / 11, sw * 1.4
    right = gx1 - more_w - gap - sw
    sy = legend_y - f * 0.36 - sw / 2
    legend = [f'<rect x="{num(right - (4 - i) * step)}" y="{num(sy)}" width="{sw}" height="{sw}" rx="{num(sw / 5)}"'
              f' fill="var(--c{i})" stroke="var(--cb)"/>' for i in range(5)]
    less_x = right - 4 * step - gap
    r = f * 3.5 / 11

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
    <clipPath id="track"><rect x="{gx0}" y="{track_y}" width="{gx1 - gx0}" height="{th}" rx="{num(th / 2)}"/></clipPath>
  </defs>
  <g clip-path="url(#panel)">
    <rect x="{num(x0)}" y="{num(y0)}" width="{num(w)}" height="{num(h)}" fill="{x["panel"]}"/>
    <path d="M{num(x0)} {rule_y}H{num(x1)}" stroke="{t["border"]}"/>
    {cells}
    <g class="track"><rect x="{gx0}" y="{track_y}" width="{gx1 - gx0}" height="{th}" rx="{num(th / 2)}" fill="var(--ce)"/>
    <g clip-path="url(#track)"><g transform="translate(0 {track_y}) scale(1 {num(th / 12)}) translate(0 -{BAR_Y})">{bars}</g></g></g>
    {snake}
  </g>
  <rect x="{num(x0 + 1)}" y="{num(y0 + 1)}" width="{num(w - 2)}" height="{num(h - 2)}" rx="16" fill="none" stroke="{t["border"]}"/>

  <g class="mono" font-size="{f}" letter-spacing="{ls}" fill="{t["muted"]}">
    <circle class="pulse" cx="{num(gx0 + r)}" cy="{num(title_y - r)}" r="{num(r)}" fill="var(--cs)"/>
    <circle cx="{num(gx0 + r)}" cy="{num(title_y - r)}" r="{num(r)}" fill="var(--cs)"/>
    <text x="{num(gx0 + 2 * r + gap)}" y="{title_y}">{title}</text>
    {count}
    <text x="{num(less_x)}" y="{legend_y}" text-anchor="end">LESS</text>
    {"".join(legend)}
    <text x="{gx1}" y="{legend_y}" text-anchor="end">MORE</text>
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
        theme = "dark" if "dark" in p.name else "light"
        dst = out / p.name if out else p
        if MARK in src:
            dst.write_text(src)
            print(f"{p} -> {dst}: already framed")
            continue
        # snake-light.svg also gives snake-narrow-light.svg, next to it.
        base = p.stem[:-len(theme) - 1] if p.stem.endswith("-" + theme) else p.stem
        narrow = dst.with_name(f"{base}-narrow-{theme}.svg")
        narrow.write_text(frame(src, theme, NARROW))
        dst.write_text(frame(src, theme, WIDE))
        print(f"{p} -> {dst} and {narrow.name}: framed, {theme}")


if __name__ == "__main__":
    main(sys.argv[1:])
