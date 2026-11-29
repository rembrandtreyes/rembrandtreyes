#!/usr/bin/env python3
"""Render the README's cards: assets/cards/<slug>-{light,dark}.svg.

"The collection" gets tall cards. Each is a small Sedona vignette in the hero's
palette, with a motif for the product above a panel holding its name, a
two-line pitch and where to find it. Timbre's voice rings out over Cathedral
Rock as a waveform. On the Tip spells MESA one letter short over the mesa below
it, until the last letter arrives. The Queen Creek water calculator lets a drop
fall into the creek while the bill climbs toward 2032.

"In the workshop" and "Open source" get shorter cards with the same panel under
a drawing on paper. Workshop pieces are blueprints still being inked on graph
paper: Mjolnir's hammer, Magistrate's scale, and a gem under Oras's magnifier.
Open source pieces are diagrams of what the tool does: a job card moving to an
offer, a thread through a maze, and an agent weaving through its guardrails.

Motion is CSS only, and reduced-motion settings hold every card still on its
finished state. Randomness is seeded, so reruns produce identical files.

    python3 scripts/build-cards.py
"""

from __future__ import annotations

import html
import importlib.util
import math
import random
from collections import deque
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Share one palette and the drawing helpers with the hero.
_spec = importlib.util.spec_from_file_location("hero", Path(__file__).with_name("build-hero.py"))
hero = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(hero)
num, poly, Svg = hero.num, hero.poly, hero.Svg

W, H = 340, 256  # shown at 272px wide, so one unit is 0.8px
VH = 132  # height of the illustrated vignette; the text panel sits below it
GROUND = 121  # where the rocks meet the valley floor
PAD = 24

# Colors the hero doesn't need.
EXTRA = {
    "light": {"panel": "#fcf7f1", "water": "#2a8d8a", "water_hi": "#9ad8cd", "live": "#3c8c5a",
              "tile": "#fffaf3", "tile_op": 0.92, "tile_edge": "#e4cdb6",
              "paper": "#f8efe4", "grid": "#ecd9c4", "grid_major": "#e2c4a6", "amber": "#c98a1a"},
    "dark": {"panel": "#0e0c11", "water": "#4fc1b6", "water_hi": "#b4f0e6", "live": "#5cc489",
             "tile": "#1a1418", "tile_op": 0.88, "tile_edge": "#3d2e29",
             "paper": "#131016", "grid": "#211a1d", "grid_major": "#33262a", "amber": "#e8b04a"},
}

# GitHub's colors for the languages on the open source cards.
LANG = {"Go": "#00ADD8", "Rust": "#dea584", "Shell": "#89e051", "TypeScript": "#3178c6", "Python": "#3572A5",
        "C#": "#178600"}

STYLE = """
    .mono { font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; }
    .serif { font-family: "Iowan Old Style", "Palatino Linotype", Palatino, Georgia, serif; }
    .warm { animation: warm 9s ease-in-out infinite alternate; }
    @keyframes warm { from { opacity: .6; } to { opacity: 1; } }
    .star { animation: twinkle 4s ease-in-out infinite; }
    @keyframes twinkle { 50% { opacity: .15; } }
    .pulse { transform-box: fill-box; transform-origin: center; animation: pulse 2.4s ease-out infinite; }
    @keyframes pulse { from { opacity: .7; transform: scale(1); } to { opacity: 0; transform: scale(2.6); } }
    .bar { transform-box: fill-box; transform-origin: center; animation: eq 1.5s ease-in-out infinite alternate; }
    @keyframes eq { from { transform: scaleY(.3); } to { transform: scaleY(1); } }
    .tile { animation: rise 1s cubic-bezier(.2,.7,.2,1) backwards; }
    @keyframes rise { from { opacity: 0; transform: translateY(6px); } }
    .halo { animation: breathe 2.4s ease-in-out infinite alternate; }
    @keyframes breathe { from { opacity: .25; } to { opacity: .8; } }
    .caret { animation: blink 1.1s steps(1) infinite; }
    @keyframes blink { 50% { opacity: 0; } }
    .waiting { animation: waiting 7s infinite; }
    @keyframes waiting { 0%, 58% { opacity: 1; } 60%, 92% { opacity: 0; } 94%, 100% { opacity: 1; } }
    .summon { opacity: 0; animation: summon 7s infinite; }
    @keyframes summon { 0%, 58% { opacity: 0; transform: translateY(3px); } 62%, 90% { opacity: 1; transform: none; } 93%, 100% { opacity: 0; } }
    .grow { transform-box: fill-box; transform-origin: bottom; animation: grow 1.1s cubic-bezier(.2,.7,.2,1) backwards; }
    @keyframes grow { from { transform: scaleY(0); } }
    .drop { animation: fall 5s cubic-bezier(.55,0,1,.45) infinite; }
    @keyframes fall { 0% { opacity: 0; transform: none; } 6% { opacity: 1; } 30% { opacity: 1; transform: translateY(62px); } 32%, 100% { opacity: 0; transform: translateY(64px); } }
    .ripple { opacity: 0; transform-box: fill-box; transform-origin: center; animation: ripple 5s ease-out infinite; }
    .ripple.late { animation-delay: .35s; }
    @keyframes ripple { 0%, 30% { opacity: 0; transform: scale(.3); } 32% { opacity: .9; } 70%, 100% { opacity: 0; transform: scale(3.2); } }"""

REDUCED = """
    @media (prefers-reduced-motion: reduce) {
      * { animation: none !important; }
    }"""


# ---------------------------------------------------------------- scenery

def wavy(x0: float, x1: float, y: float, amp: float, rng, step: float = 18):
    pts, x = [], x0
    while x < x1:
        pts.append((x, y + rng.uniform(-amp, amp)))
        x += step
    pts.append((x1, y + rng.uniform(-amp, amp)))
    return pts


def sky(svg: Svg, t: dict, sun_x: float, rng) -> None:
    """Sky, sun, far ranges and stars: the part every card shares."""
    last = t["sky"][-1][0]
    fill = svg.grad("sky", [(round(o / last, 3), c, 1) for o, c in t["sky"]], y2=GROUND, user=True)
    svg.add(f'<rect width="{W}" height="{VH}" fill="{fill}"/>')
    if t["stars"]:
        dots = []
        for i in range(16):
            x, y = rng.uniform(8, W - 8), rng.uniform(6, 62)
            dots.append(f'<circle class="star" cx="{num(x)}" cy="{num(y)}" r="{num(rng.uniform(.45, 1))}"'
                        f' style="animation-delay:-{num(rng.uniform(0, 4))}s"/>')
        svg.add(f'<g fill="#fff" fill-opacity=".75">{"".join(dots)}</g>')
    glow = svg.radial("glow", [(0, t["glow"], t["glow_op"]), (0.5, t["glow"], round(t["glow_op"] * 0.35, 2)),
                               (1, t["glow"], 0)])
    svg.add(f'<ellipse class="warm" cx="{sun_x}" cy="{GROUND}" rx="190" ry="78" fill="{glow}"/>')
    core = svg.radial("sun", [(0, t["sun_core"], 1), (0.7, t["sun_core"], 1), (1, t["sun_edge"], 1)])
    svg.add(f'<circle cx="{sun_x}" cy="{GROUND - 6}" r="11" fill="{core}"/>')
    far = wavy(-4, W + 4, GROUND - 13, 2.5, rng, 26)
    svg.add(f'<path d="{poly(far + [(W + 4, VH), (-4, VH)])}" fill="{t["rim"]}" opacity=".9"/>')
    mid = wavy(-4, W + 4, GROUND - 6, 2, rng, 20)
    svg.add(f'<path d="{poly(mid + [(W + 4, VH), (-4, VH)])}" fill="{t["range"]}"/>')


def rock(svg: Svg, t: dict, rid: str, pts, rng, sun_x: float) -> None:
    """A sandstone formation: banded, lit along its crest, shaded away from the sun."""
    d = poly(pts)
    xs = [p[0] for p in pts]
    top = min(p[1] for p in pts)
    r = t["rock"]
    fill = svg.grad(f"rk-{rid}", [(0, r[2], 1), (0.55, r[0], 1), (1, r[5], 1)], y1=top, y2=GROUND, user=True)
    svg.defs.append(f'<clipPath id="c-{rid}"><path d="{d}"/></clipPath>')
    away = 1 if sum(xs) / len(xs) > sun_x else 0
    shade = svg.grad(f"sh-{rid}", [(0, t["shade"], 0), (1, t["shade"], t["shade_op"])],
                     x1=min(xs) if away else max(xs), x2=max(xs) if away else min(xs), y2=0, user=True)
    bands = []
    y = top + rng.uniform(4, 8)
    while y < GROUND:
        band = wavy(min(xs) - 4, max(xs) + 4, y, 0.6, rng, 12)
        bands.append(f'<path d="M{"L".join(f"{num(a)} {num(b)}" for a, b in band)}"/>')
        y += rng.uniform(4.5, 8)
    crest = "M" + "L".join(f"{num(x)} {num(y)}" for x, y in pts[1:-1])
    svg.add(f'<path d="{d}" fill="{fill}"/>'
            f'<g clip-path="url(#c-{rid})">'
            f'<g stroke="{r[3]}" stroke-width=".8" stroke-opacity=".55" fill="none">{"".join(bands)}</g>'
            f'<path d="{d}" fill="{shade}"/>'
            f'<path d="{crest}" stroke="{t["rimlight"]}" stroke-width="2.2" stroke-opacity=".7" fill="none"/></g>')


def cactus(t: dict, x: float, y: float, h: float, arms) -> str:
    """A saguaro silhouette: trunk plus arms that bend up toward the sky."""
    w = h * 0.12
    d = f"M{num(x)} {num(y)}V{num(y - h + w / 2)}"
    for side, at, reach, rise in arms:
        ya, ax = y - h * at, x + side * reach * w
        r = reach * w * 0.55
        d += (f"M{num(x)} {num(ya)}H{num(ax - side * r)}Q{num(ax)} {num(ya)} {num(ax)} {num(ya - r)}"
              f"V{num(ya - h * rise)}")
    return (f'<path d="{d}" stroke="{t["cactus"]}" stroke-width="{num(w)}" stroke-linecap="round"'
            f' stroke-linejoin="round" fill="none"/>')


def ground(svg: Svg, t: dict, rng, extra: str = "") -> None:
    floor = wavy(-4, W + 4, GROUND + 2, 1.2, rng, 30)
    svg.add(f'<path d="{poly(floor + [(W + 4, VH), (-4, VH)])}" fill="{t["near"]}"/>'
            f'<path d="M{"L".join(f"{num(a)} {num(b)}" for a, b in floor)}" stroke="{t["near_lit"]}"'
            f' stroke-opacity=".5" fill="none"/>{extra}')


# ---------------------------------------------------------------- motifs

def timbre(svg: Svg, t: dict, x: dict, rng) -> str:
    sun = 236
    sky(svg, t, sun, rng)
    rock(svg, t, "cathedral", [(28, GROUND), (40, 108), (48, 103), (54, 90), (60, 88), (65, 76), (70, 74), (74, 82),
                               (80, 94), (89, 97), (94, 84), (98, 68), (102, 64), (106, 68), (111, 88), (118, 95),
                               (127, 92), (132, 80), (136, 78), (140, 85), (146, 99), (160, 104), (176, 110),
                               (196, GROUND)], rng, sun)
    rock(svg, t, "courthouse", [(262, GROUND), (272, 108), (278, 104), (282, 95), (289, 92), (318, 92), (323, 97),
                                (328, 108), (346, 114)], rng, sun)
    ground(svg, t, rng, cactus(t, 214, GROUND + 3, 30, [(-1, .42, 2.1, .28), (1, .58, 1.8, .2)]))
    hi = svg.grad("voice", [(0, t["rimlight"], 1), (1, t["accent"], 1)], y1=18, y2=66, user=True)
    bars, n, cy = [], 31, 40
    for i in range(n):
        u = i / (n - 1)
        env = math.sin(math.pi * u) ** 0.9
        wob = 0.35 + 0.65 * abs(math.sin(i * 1.93 + 0.6) * math.cos(i * 0.71))
        h = 3 + 42 * env * wob
        bx = W / 2 + (i - (n - 1) / 2) * 9
        bars.append(f'<rect class="bar" x="{num(bx - 2)}" y="{num(cy - h / 2)}" width="4" height="{num(h)}" rx="2"'
                    f' style="animation-delay:-{num((i * 0.53) % 1.5)}s"/>')
    svg.add(f'<g fill="{hi}">{"".join(bars)}</g>')
    return ""


def on_the_tip(svg: Svg, t: dict, x: dict, rng) -> str:
    sun = 92
    sky(svg, t, sun, rng)
    rock(svg, t, "spire", [(6, GROUND), (18, 106), (24, 101), (28, 90), (32, 88), (36, 94), (40, 105), (54, 112),
                           (70, GROUND)], rng, sun)
    rock(svg, t, "mesa", [(130, GROUND), (140, 110), (148, 106), (152, 94), (158, 90), (164, 86), (238, 86),
                           (244, 90), (250, 97), (256, 109), (272, 114), (296, GROUND)], rng, sun)
    ground(svg, t, rng, cactus(t, 312, GROUND + 3, 34, [(-1, .5, 1.9, .26), (1, .38, 2.2, .3)]))
    word = "MESA"
    size, gap, top = 36, 8, 26
    left = (W - (len(word) * size + (len(word) - 1) * gap)) / 2
    tiles = []
    for i, ch in enumerate(word[:-1] + " "):
        tx = left + i * (size + gap)
        delay = f' style="animation-delay:{num(0.15 + i * 0.12)}s"'
        rect = (f'<rect x="{num(tx)}" y="{top}" width="{size}" height="{size}" rx="6" fill="{x["tile"]}"'
                f' fill-opacity="{x["tile_op"]}" stroke="{x["tile_edge"]}"/>')
        if ch != " ":
            tiles.append(f'<g class="tile"{delay}>{rect}<text class="serif" x="{num(tx + size / 2)}" y="{top + 25}"'
                         f' font-size="21" text-anchor="middle" fill="{t["fg"]}">{ch}</text></g>')
            continue
        cx = tx + size / 2
        svg.defs.append('<filter id="soft" x="-50%" y="-50%" width="200%" height="200%">'
                        '<feGaussianBlur stdDeviation="4"/></filter>')
        tiles.append(
            f'<g class="tile"{delay}>'
            f'<rect class="halo" x="{num(tx - 2)}" y="{top - 2}" width="{size + 4}" height="{size + 4}" rx="8" opacity=".5"'
            f' fill="{t["accent"]}" filter="url(#soft)"/>'
            f'<rect x="{num(tx)}" y="{top}" width="{size}" height="{size}" rx="6" fill="{x["tile"]}"'
            f' stroke="{t["accent"]}" stroke-width="1.4"/>'
            f'<g class="waiting"><path class="caret" d="M{num(cx)} {top + 9}V{top + 27}" stroke="{t["accent"]}"'
            f' stroke-width="1.6" stroke-linecap="round"/></g>'
            f'<text class="serif summon" x="{num(cx)}" y="{top + 25}" font-size="21" text-anchor="middle"'
            f' fill="{t["accent"]}">{word[-1]}</text></g>')
    svg.add("".join(tiles))
    return ""


def qc_water(svg: Svg, t: dict, x: dict, rng) -> str:
    sun = 300
    sky(svg, t, sun, rng)
    rock(svg, t, "mesa", [(112, GROUND), (122, 108), (130, 103), (135, 95), (141, 93), (300, 92), (306, 97),
                          (312, 104), (328, 108), (346, 112)], rng, sun)
    creek = (f'<path d="M6 {GROUND + 7}Q52 {GROUND + 2.5} 100 {GROUND + 6}Q56 {GROUND + 11} 6 {GROUND + 7}Z"'
             f' fill="{x["water"]}" fill-opacity=".85"/>'
             f'<path d="M24 {GROUND + 6.2}Q56 {GROUND + 4.2} 84 {GROUND + 5.8}" stroke="{x["water_hi"]}"'
             f' stroke-width=".8" fill="none" opacity=".8"/>')
    ground(svg, t, rng, creek + cactus(t, 104, GROUND + 3, 28, [(-1, .5, 1.9, .24), (1, .4, 2.1, .3)]))
    # The bill: today, then the town's new rates year by year through 2032.
    heights = [16, 22, 26, 30, 35, 40, 46]
    bw, gap, base = 12, 8, 64
    left = W - PAD - (len(heights) * bw + (len(heights) - 1) * gap) + 4
    bars = []
    for i, h in enumerate(heights):
        bx = left + i * (bw + gap)
        if i == 0:
            fill, op = t["muted"], 0.55
        else:
            fill, op = x["water"], round(0.62 + 0.38 * i / (len(heights) - 1), 2)
        bars.append(f'<rect class="grow" x="{num(bx)}" y="{base - h}" width="{bw}" height="{h}" rx="2.5"'
                    f' fill="{fill}" fill-opacity="{op}" style="animation-delay:{num(0.2 + i * 0.1)}s"/>')
    right = left + (len(heights) - 1) * (bw + gap) + bw
    svg.add(f'<path d="M{num(left - 4)} {base + .5}H{num(right + 4)}" stroke="{t["muted"]}" stroke-opacity=".5"'
            f' stroke-dasharray="2 2"/>' + "".join(bars) +
            f'<g class="mono" font-size="9" fill="{t["fg"]}" fill-opacity=".7" text-anchor="middle">'
            f'<text x="{num(left + bw / 2)}" y="{base + 12}">’26</text>'
            f'<text x="{num(right - bw / 2)}" y="{base + 12}">’32</text></g>')
    # A drop falls into the creek and rings out across it.
    dx, dy = 64, 30
    drop = (f'M{dx} {dy}C{dx - 1} {dy + 5} {dx - 9} {dy + 13} {dx - 9} {dy + 19}a9 9 0 0 0 18 0'
            f'C{dx + 9} {dy + 13} {dx + 1} {dy + 5} {dx} {dy}Z')
    svg.add(f'<g class="drop"><path d="{drop}" fill="{x["water"]}"/>'
            f'<path d="M{dx - 4} {dy + 16}q-1 4 1.5 6.5" stroke="{x["water_hi"]}" stroke-width="1.6"'
            f' stroke-linecap="round" fill="none"/></g>'
            f'<g fill="none" stroke="{x["water_hi"]}" stroke-width=".9">'
            f'<ellipse class="ripple" cx="{dx}" cy="{GROUND + 7}" rx="5" ry="1.3"/>'
            f'<ellipse class="ripple late" cx="{dx}" cy="{GROUND + 7}" rx="3.2" ry=".9"/></g>')
    return ""


CARDS = [
    {"slug": "timbre", "draw": timbre, "seed": 11, "name": "Timbre",
     "pitch": ["One idea, five platforms,", "unmistakably your voice."],
     "status": "LIVE", "where": "gettimbre.ai",
     "desc": "A waveform rings out over Cathedral Rock at sunset."},
    {"slug": "on-the-tip", "draw": on_the_tip, "seed": 23, "name": "On the Tip",
     "pitch": ["The word\u2019s on the tip of your tongue.", "A daily game built to summon it."],
     "status": "LIVE ON iOS", "where": "App Store", "live": "Live on iOS, in the App Store",
     "desc": "Letter tiles spell MES and a blinking caret waits in the last tile, over a mesa at sunset, "
             "until the A arrives."},
    {"slug": "qc-water", "draw": qc_water, "seed": 37, "name": "Queen Creek Water",
     "pitch": ["Your 2027 water bill, before it arrives.", "New town rates, projected to 2032."],
     "status": "LIVE", "where": "lorem.llc/qc-water",
     "desc": "A drop of water falls into the creek below a mesa while a bar chart climbs from 2026 to 2032."},
]


def render(card: dict, t: dict, x: dict) -> str:
    rng = random.Random(card["seed"])
    svg = Svg()
    svg.defs.append(f'<clipPath id="card"><rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="16"/></clipPath>'
                    f'<clipPath id="vignette"><rect width="{W}" height="{VH}"/></clipPath>')
    card["draw"](svg, t, x, rng)
    pitch = "".join(f'<tspan x="{PAD}" dy="{0 if i == 0 else 19}">{line}</tspan>'
                    for i, line in enumerate(card["pitch"]))
    alt = f'{card["name"]}. {" ".join(card["pitch"])} {card.get("live", "Live at " + card["where"])}.'
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-labelledby="t d">
  <title id="t">{alt.replace("'", "&#39;")}</title>
  <desc id="d">{card["desc"]}</desc>
  <style>{STYLE}{REDUCED}
  </style>
  <defs>{"".join(svg.defs)}</defs>
  <g clip-path="url(#card)">
    <rect width="{W}" height="{H}" fill="{x["panel"]}"/>
    <g clip-path="url(#vignette)">
{chr(10).join(svg.body)}
    </g>
    <path d="M0 {VH}H{W}" stroke="{t["border"]}"/>
  </g>
  <rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="16" fill="none" stroke="{t["border"]}"/>

  <text class="serif" x="{PAD - 1}" y="{VH + 37}" font-size="25" fill="{t["fg"]}">{card["name"]}</text>
  <text class="serif" x="{PAD}" y="{VH + 61}" font-size="15" fill="{t["muted"]}">{pitch}</text>
  <g class="mono" font-size="11" letter-spacing="1.4">
    <circle class="pulse" cx="{PAD + 3.5}" cy="{H - 22.5}" r="3.5" fill="{x["live"]}"/>
    <circle cx="{PAD + 3.5}" cy="{H - 22.5}" r="3.5" fill="{x["live"]}"/>
    <text x="{PAD + 13}" y="{H - 19}" fill="{t["muted"]}">{card["status"]}</text>
    <text x="{W - PAD}" y="{H - 19}" text-anchor="end" fill="{t["accent"]}" letter-spacing=".4">{card["where"]} →</text>
  </g>
</svg>
"""


# ---------------------------------------------------------------- small cards
#
# "In the workshop" and "Open source" get shorter cards with a drawing on paper
# in place of a landscape. Workshop pieces are blueprints still being inked, on
# graph paper inside a dashed edge. Open source pieces are working diagrams on
# dot paper inside a solid edge, and their footer gives the language and license.

SH = 216  # card height
SVH = 92  # height of the drawing band

SMALL_STYLE = """
    .mono { font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; }
    .serif { font-family: "Iowan Old Style", "Palatino Linotype", Palatino, Georgia, serif; }
    .star { animation: twinkle 4s ease-in-out infinite; }
    @keyframes twinkle { 50% { opacity: .15; } }
    .pulse { transform-box: fill-box; transform-origin: center; animation: pulse 2.4s ease-out infinite; }
    @keyframes pulse { from { opacity: .7; transform: scale(1); } to { opacity: 0; transform: scale(2.6); } }"""

# Each stroke draws itself in, holds, fades, and draws again. The strokes have
# pathLength="1", so one dash covers any of them; held still, they're drawn.
INK = """
    .ink { stroke-dasharray: 1; animation: ink 8s cubic-bezier(.45,0,.25,1) infinite backwards; }
    @keyframes ink { 0% { stroke-dashoffset: 1; opacity: 0; } 3% { opacity: 1; } 35%, 88% { stroke-dashoffset: 0; opacity: 1; } 96%, 100% { stroke-dashoffset: 0; opacity: 0; } }"""


def ink(d: str, delay: float, width: float = 1.6) -> str:
    return (f'<path class="ink" pathLength="1" d="{d}" stroke-width="{num(width)}"'
            f' style="animation-delay:{num(delay)}s"/>')


def inked(color: str, strokes) -> str:
    return (f'<g stroke="{color}" fill="none" stroke-linecap="round" stroke-linejoin="round">'
            + "".join(ink(*s) for s in strokes) + "</g>")


def grid_defs(x: dict) -> str:
    return (f'<pattern id="minor" width="12" height="12" patternUnits="userSpaceOnUse">'
            f'<path d="M0 .5H12M.5 0V12" stroke="{x["grid"]}" stroke-width=".6" fill="none"/></pattern>'
            f'<pattern id="major" width="48" height="48" patternUnits="userSpaceOnUse">'
            f'<path d="M0 .5H48M.5 0V48" stroke="{x["grid_major"]}" stroke-width=".8" fill="none"/></pattern>')


def paper(svg: Svg, x: dict, dots: bool) -> None:
    svg.add(f'<rect width="{W}" height="{SVH}" fill="{x["paper"]}"/>')
    if dots:
        svg.defs.append(f'<pattern id="dots" width="12" height="12" patternUnits="userSpaceOnUse">'
                        f'<circle cx="6" cy="6" r=".8" fill="{x["grid_major"]}"/></pattern>')
        svg.add(f'<rect width="{W}" height="{SVH}" fill="url(#dots)"/>')
    else:
        svg.defs.append(grid_defs(x))
        svg.add(f'<rect width="{W}" height="{SVH}" fill="url(#minor)"/>'
                f'<rect width="{W}" height="{SVH}" fill="url(#major)"/>')


def mjolnir(svg: Svg, t: dict, x: dict, rng) -> str:
    svg.add(inked(t["accent"], [
        ("M215 14H271L275 18V38L271 42H215L211 38V18Z", 0, 1.8),  # head
        ("M221 14V42M265 14V42", .25, 1.2),  # faces
        ("M243 21L250 28L243 35L236 28Z", .4, 1.2),  # rune
        ("M239 42V74M247 42V74", .45, 1.6),  # handle
        ("M239 50L247 46M239 56L247 52M239 62L247 58M239 68L247 64", .65, 1),  # grip wrap
        ("M237 74H249L251 77L249 80H237L235 77Z", .8, 1.4),  # pommel
        ("M240.5 80C238 85 240.5 88 243 88S248 85 245.5 80", .95, 1.2),  # lanyard
    ]))
    svg.add(f'<g class="flicker">{inked(x["amber"], [("M201 9L191 27H199L188 48", 1.2, 1.4), ("M285 9L295 27H287L298 48", 1.35, 1.4)])}</g>')
    return """
    .flicker { animation: flicker 8s steps(1) 1.1s infinite; }
    @keyframes flicker { 0%, 46% { opacity: 1; } 47% { opacity: .25; } 48% { opacity: 1; } 49% { opacity: .4; } 50%, 100% { opacity: 1; } }"""


def magistrate(svg: Svg, t: dict, x: dict, rng) -> str:
    svg.add(inked(t["accent"], [
        ("M225 84H261L256 80H230Z", 0, 1.4),  # base
        ("M243 80V21", .2, 1.8),  # post
        ("M240 18a3 3 0 1 0 6 0a3 3 0 1 0 -6 0", .45, 1.2),  # finial
    ]))
    svg.add(f'<g class="beam">{inked(t["accent"], [("M203 26H283", .55, 1.8)])}</g>'
            f'<g class="pan-l">{inked(t["accent"], [("M203 26L188 54M203 26L218 54", .8, .9), ("M186 54Q203 70 220 54Z", 1, 1.4)])}</g>'
            f'<g class="pan-r">{inked(t["accent"], [("M283 26L268 54M283 26L298 54", .9, .9), ("M266 54Q283 70 300 54Z", 1.1, 1.4)])}</g>')
    # A 3 degree tip lifts one end of the 80-unit beam by 40 sin 3° = 2.09 units.
    return """
    .beam { transform-origin: 243px 26px; animation: tip 4s ease-in-out infinite alternate; }
    @keyframes tip { from { transform: rotate(-3deg); } to { transform: rotate(3deg); } }
    .pan-l { animation: pan-l 4s ease-in-out infinite alternate; }
    @keyframes pan-l { from { transform: translateY(2.09px); } to { transform: translateY(-2.09px); } }
    .pan-r { animation: pan-r 4s ease-in-out infinite alternate; }
    @keyframes pan-r { from { transform: translateY(-2.09px); } to { transform: translateY(2.09px); } }"""


GEM = [
    ("M229 34H257L271 44L243 74L215 44Z", 0, 1.6),  # outline
    ("M215 44H271", .3, 1.1),  # girdle
    ("M229 34L236 44L243 34L250 44L257 34", .45, 1.1),  # crown facets
    ("M236 44L243 74M250 44L243 74", .6, 1.1),  # pavilion
]


def oras(svg: Svg, t: dict, x: dict, rng) -> str:
    svg.add(inked(t["accent"], GEM))
    svg.add(f'<g stroke="{x["amber"]}" stroke-width="1.2" stroke-linecap="round" fill="none">'
            f'<path class="star" d="M277 17V27M272 22H282"/>'
            f'<path class="star" d="M203 66V74M199 70H207" style="animation-delay:-2s"/></g>')
    # A magnifier sweeps across the gem. Inside the lens the drawing is shown 1.4x
    # around the lens center (cx, 50): translate(-1.4 cx, -20) scale(1.4) in the
    # lens's own frame, so both moves share one timing and stay locked together.
    svg.defs.append('<clipPath id="lens"><circle cy="50" r="15.2"/></clipPath>')
    svg.add(f'<g class="sweep" transform="translate(256 0)">'
            f'<g clip-path="url(#lens)"><rect x="-16" y="34" width="32" height="32" fill="{x["paper"]}"/>'
            f'<g class="zoom" transform="translate(-358.4 -20) scale(1.4)">'
            f'<rect x="180" y="30" width="130" height="40" fill="url(#minor)"/>'
            f'<rect x="180" y="30" width="130" height="40" fill="url(#major)"/>'
            f'{inked(t["accent"], GEM)}</g></g>'
            f'<path d="M-16 50a16 16 0 1 0 32 0a16 16 0 1 0 -32 0" stroke="{t["fg"]}" stroke-opacity=".75"'
            f' stroke-width="1.6" fill="none"/>'
            f'<path d="M11.3 61.3L21 71" stroke="{t["fg"]}" stroke-width="3.2" stroke-linecap="round"/>'
            f'<path d="M-10 45A11 11 0 0 1 -4 39.5" stroke="{t["muted"]}" stroke-opacity=".5"'
            f' stroke-linecap="round" fill="none"/></g>')
    return """
    .sweep { animation: sweep 6s ease-in-out infinite alternate; }
    @keyframes sweep { from { transform: translateX(200px); } to { transform: translateX(286px); } }
    .zoom { animation: zoom 6s ease-in-out infinite alternate; }
    @keyframes zoom { from { transform: translate(-280px, -20px) scale(1.4); } to { transform: translate(-400.4px, -20px) scale(1.4); } }"""


def jobhunt(svg: Svg, t: dict, x: dict, rng) -> str:
    colw, step = 90, 101

    def card(cx: float, y: float, hot: bool = False) -> str:
        edge, bar = (t["accent"], t["accent"]) if hot else (x["tile_edge"], t["muted"])
        ops = (1, .55) if hot else (.45, .3)
        return (f'<rect x="{num(cx)}" y="{y}" width="78" height="16" rx="3" fill="{x["tile"]}" stroke="{edge}"/>'
                f'<rect x="{num(cx + 6)}" y="{num(y + 4.6)}" width="36" height="2.6" rx="1.3" fill="{bar}"'
                f' fill-opacity="{ops[0]}"/>'
                f'<rect x="{num(cx + 6)}" y="{num(y + 9.4)}" width="22" height="2.6" rx="1.3" fill="{bar}"'
                f' fill-opacity="{ops[1]}"/>'
                f'<circle cx="{num(cx + 70)}" cy="{y + 8}" r="3.2" fill="{bar}" fill-opacity="{ops[1]}"/>')

    out = []
    for i, label in enumerate(["APPLIED", "SCREEN", "OFFER"]):
        cx = PAD + i * step
        out.append(f'<rect x="{cx}" y="8" width="{colw}" height="78" rx="6" fill="{x["tile"]}" fill-opacity=".55"'
                   f' stroke="{x["tile_edge"]}"/>'
                   f'<text class="mono" x="{cx + 8}" y="20" font-size="7.5" letter-spacing="1"'
                   f' fill="{t["muted"]}">{label}</text>')
    for col, row in [(0, 47), (0, 66), (1, 47)]:
        out.append(card(PAD + col * step + 6, row))
    hx = PAD + 6
    out.append(f'<g class="advance" transform="translate({2 * step} 0)">{card(hx, 28, hot=True)}'
               f'<path class="check" d="M{hx + 50} 36l2.5 2.5l5 -5" stroke="{x["live"]}" stroke-width="1.6"'
               f' stroke-linecap="round" stroke-linejoin="round" fill="none"/></g>')
    svg.add("".join(out))
    return f"""
    .advance {{ animation: advance 9s cubic-bezier(.6,0,.3,1) infinite; }}
    @keyframes advance {{ 0% {{ opacity: 0; transform: none; }} 5%, 22% {{ opacity: 1; transform: none; }} 30%, 54% {{ opacity: 1; transform: translateX({step}px); }} 62%, 88% {{ opacity: 1; transform: translateX({2 * step}px); }} 93% {{ opacity: 0; transform: translateX({2 * step}px); }} 94%, 100% {{ opacity: 0; transform: none; }} }}
    .check {{ animation: check 9s infinite; }}
    @keyframes check {{ 0%, 63% {{ opacity: 0; }} 66%, 88% {{ opacity: 1; }} 93%, 100% {{ opacity: 0; }} }}"""


def ariadne(svg: Svg, t: dict, x: dict, rng) -> str:
    cols, rows, s, x0, y0, door = 29, 7, 10, 25, 11, 3
    right = [[True] * cols for _ in range(rows)]  # wall on the right of each cell
    down = [[True] * cols for _ in range(rows)]  # wall below each cell
    seen, stack = {(door, 0)}, [(door, 0)]
    while stack:  # a depth-first maze: one way through, long winding halls
        r, c = stack[-1]
        options = [(r + dr, c + dc) for dr, dc in ((0, 1), (1, 0), (0, -1), (-1, 0))
                   if 0 <= r + dr < rows and 0 <= c + dc < cols and (r + dr, c + dc) not in seen]
        if not options:
            stack.pop()
            continue
        nr, nc = rng.choice(options)
        if nr == r:
            right[r][min(c, nc)] = False
        else:
            down[min(r, nr)][c] = False
        seen.add((nr, nc))
        stack.append((nr, nc))

    walls = []
    for k in range(rows + 1):  # horizontal walls, merged into runs
        run = None
        for c in range(cols + 1):
            on = c < cols and (k in (0, rows) or down[k - 1][c])
            if on and run is None:
                run = c
            elif not on and run is not None:
                walls.append(f"M{x0 + run * s} {y0 + k * s}H{x0 + c * s}")
                run = None
    for k in range(cols + 1):  # vertical walls, with a door in each outer side
        run = None
        for r in range(rows + 1):
            on = r < rows and (r != door if k in (0, cols) else right[r][k - 1])
            if on and run is None:
                run = r
            elif not on and run is not None:
                walls.append(f"M{x0 + k * s} {y0 + run * s}V{y0 + r * s}")
                run = None
    svg.add(f'<path d="{"".join(walls)}" stroke="{t["muted"]}" stroke-opacity=".55" stroke-width="1.2"'
            f' stroke-linecap="square" fill="none"/>')

    goal, prev, queue = (door, cols - 1), {(door, 0): None}, deque([(door, 0)])
    while queue:
        r, c = queue.popleft()
        for nr, nc in ((r, c + 1), (r + 1, c), (r, c - 1), (r - 1, c)):
            if not (0 <= nr < rows and 0 <= nc < cols) or (nr, nc) in prev:
                continue
            if (right[r][min(c, nc)] if nr == r else down[min(r, nr)][c]):
                continue
            prev[(nr, nc)] = (r, c)
            queue.append((nr, nc))
    cells, cell = [], goal
    while cell:
        cells.append(cell)
        cell = prev[cell]
    mid = y0 + door * s + s // 2
    pts = [(14, mid)] + [(x0 + c * s + s // 2, y0 + r * s + s // 2) for r, c in reversed(cells)] + [(326, mid)]
    thread = [pts[0]]
    for b, c in zip(pts[1:], pts[2:]):  # keep only the corners
        a = thread[-1]
        if (b[0] - a[0]) * (c[1] - b[1]) != (b[1] - a[1]) * (c[0] - b[0]):
            thread.append(b)
    thread.append(pts[-1])
    svg.add(f'<path class="thread" pathLength="1" d="{hero.line(thread)}" stroke="{t["accent"]}" stroke-width="2"'
            f' stroke-linecap="round" stroke-linejoin="round" fill="none"/>'
            f'<circle class="pulse" cx="14" cy="{mid}" r="3" fill="{t["accent"]}"/>'
            f'<circle cx="14" cy="{mid}" r="3" fill="{t["accent"]}"/>'
            f'<circle cx="326" cy="{mid}" r="2.6" stroke="{t["accent"]}" stroke-width="1.4" fill="{x["paper"]}"/>')
    return """
    .thread { stroke-dasharray: 1; animation: thread 8s linear infinite; }
    @keyframes thread { 0% { stroke-dashoffset: 1; opacity: 0; } 3% { opacity: 1; } 70%, 90% { stroke-dashoffset: 0; opacity: 1; } 97%, 100% { stroke-dashoffset: 0; opacity: 0; } }"""


def senna(svg: Svg, t: dict, x: dict, rng) -> str:
    top, bot, x0, x1, n = 26, 70, 24, 316, 12
    post = (x1 - x0) / n
    lane = f"M{x0} {top}H{x1}M{x0} {bot}H{x1}"
    lane += "".join(f"M{num(x0 + k * post)} {top}v-5M{num(x0 + k * post)} {bot}v5" for k in range(n + 1))
    out = [f'<path d="{lane}" stroke="{t["muted"]}" stroke-opacity=".6" stroke-width="1.2" fill="none"/>']

    # The agent runs from x 30 to 310 in the first 85% of 8 seconds, weaving
    # between the rails once a second, and lights each gate as it passes.
    run_x0, run_x1, travel = 30, 310, 6.8
    css = []

    def lit_at(gx: float) -> float:
        return round(85 * (gx - run_x0) / (run_x1 - run_x0), 1)

    label = 'class="mono" font-size="7.5" letter-spacing="1" text-anchor="middle"'
    for i, (k, name) in enumerate([(2, "GUARD"), (5, "HOOKS"), (8, "REVIEW")]):
        gx = num(x0 + k * post)
        dots = f'<circle cx="{gx}" cy="{top}" r="1.8"/><circle cx="{gx}" cy="{bot}" r="1.8"/>'
        out.append(f'<path d="M{gx} {top}V{bot}" stroke="{t["muted"]}" stroke-dasharray="3 3"/>'
                   f'<g fill="{t["muted"]}">{dots}<text {label} x="{gx}" y="14">{name}</text></g>'
                   f'<g class="lit{i}" fill="{x["live"]}"><path d="M{gx} {top}V{bot}" stroke="{x["live"]}"'
                   f' stroke-width="1.4"/>{dots}<text {label} x="{gx}" y="14">{name}</text></g>')
        p = lit_at(x0 + k * post)
        css.append(f".lit{i} {{ animation: lit{i} 8s linear infinite; }}"
                   f" @keyframes lit{i} {{ 0%, {p}% {{ opacity: 0; }} {num(p + 1)}%, 88% {{ opacity: 1; }}"
                   f" 95%, 100% {{ opacity: 0; }} }}")

    fx = x0 + 11 * post  # the finish: a checkered band and SHIP
    squares = "".join(f'<rect x="{num(fx - 4 + 4 * col)}" y="{top + 4 * row}" width="4" height="4"/>'
                      for row in range((bot - top) // 4) for col in (0, 1) if (row + col) % 2 == 0)
    p = lit_at(fx)
    out.append(f'<g fill="{t["fg"]}" fill-opacity=".55">{squares}</g>'
               f'<text {label} x="{num(fx)}" y="14" fill="{t["accent"]}">SHIP</text>'
               f'<g class="lit3"><text {label} x="{num(fx)}" y="14" fill="{x["live"]}">SHIP</text></g>')
    css.append(f".lit3 {{ animation: lit3 8s linear infinite; }}"
               f" @keyframes lit3 {{ 0%, {p}% {{ opacity: 0; }} {num(p + 1)}%, 88% {{ opacity: 1; }}"
               f" 95%, 100% {{ opacity: 0; }} }}")

    mid, amp = (top + bot) / 2, 18
    weave_end = mid + (-amp + 2 * amp * (travel % 1)) * (1 if int(travel) % 2 == 0 else -1)
    trail = [(run_x0 + (run_x1 - run_x0) * k / travel, mid - amp if k % 2 == 0 else mid + amp)
             for k in range(int(travel) + 1)] + [(run_x1, weave_end)]
    out.append(f'<path class="trail" pathLength="1" d="{hero.line(trail)}" stroke="{t["accent"]}"'
               f' stroke-opacity=".35" stroke-width="1.2" stroke-linejoin="round" fill="none"/>')
    # Each time the agent swings out to a rail, the rail flashes where it touched.
    for k in range(1, int(travel) + 1):
        hx, hy = run_x0 + (run_x1 - run_x0) * k / travel, bot if k % 2 else top
        at = 12.5 * k  # k seconds into the 8-second loop
        out.append(f'<path class="f{k}" d="M{num(hx - 7)} {hy}H{num(hx + 7)}" stroke="{x["live"]}"'
                   f' stroke-width="2.4" stroke-linecap="round" opacity="0"/>')
        css.append(f".f{k} {{ animation: f{k} 8s linear infinite; }}"
                   f" @keyframes f{k} {{ 0%, {num(at - 1)}% {{ opacity: 0; }} {num(at)}% {{ opacity: 1; }}"
                   f" {num(at + 6)}%, 100% {{ opacity: 0; }} }}")
    out.append(f'<g class="run" transform="translate({run_x1} 0)">'
               f'<g class="weave" transform="translate(0 {num(weave_end - mid)})">'
               f'<circle cy="{num(mid)}" r="8" fill="{t["accent"]}" fill-opacity=".18"/>'
               f'<circle cy="{num(mid)}" r="4" fill="{t["accent"]}"/></g></g>')
    svg.add("".join(out))
    return "\n    " + "\n    ".join(css) + f"""
    .run {{ animation: run 8s linear infinite; }}
    @keyframes run {{ 0% {{ transform: translateX({run_x0}px); opacity: 0; }} 3% {{ opacity: 1; }} 85% {{ transform: translateX({run_x1}px); opacity: 1; }} 92%, 100% {{ transform: translateX({run_x1}px); opacity: 0; }} }}
    .weave {{ animation: weave 1s linear infinite alternate; }}
    @keyframes weave {{ from {{ transform: translateY(-{amp}px); }} to {{ transform: translateY({amp}px); }} }}
    .trail {{ stroke-dasharray: 1; animation: trail 8s linear infinite; }}
    @keyframes trail {{ 0% {{ stroke-dashoffset: 1; }} 85% {{ stroke-dashoffset: 0; }} 88% {{ opacity: 1; }} 95%, 100% {{ stroke-dashoffset: 0; opacity: 0; }} }}"""


WORKSHOP = [
    {"slug": "mjolnir", "draw": mjolnir, "seed": 41, "fig": 1, "name": "Mjolnir",
     "note": ["RUST UNDERNEATH,", "THUNDER ON TOP"],
     "pitch": ["Wield your agents from a native", "desktop command center."],
     "about": "Wield your agents from a native desktop command center. Rust underneath, thunder on top.",
     "desc": "A hammer being drawn in ink on graph paper, with lightning at its sides."},
    {"slug": "magistrate", "draw": magistrate, "seed": 43, "fig": 2, "name": "Magistrate",
     "note": ["COMMAND,", "QUIETLY HELD"],
     "pitch": ["Observability, routing, and budgets", "for fleets of agents."],
     "about": "Observability, routing, and budgets for fleets of agents. Command, quietly held.",
     "desc": "A balance scale being drawn in ink on graph paper, its beam gently tipping."},
    {"slug": "oras", "draw": oras, "seed": 47, "fig": 3, "name": "Oras",
     "note": ["QUALITY SIGNALS,", "NOT AD SPEND"],
     "pitch": ["The unbiased search engine", "for premium products."],
     "about": "The unbiased search engine for premium products. Quality signals, not ad spend.",
     "desc": "A cut gem being drawn in ink on graph paper while a magnifying glass passes over it."},
]

OSS = [
    {"slug": "jobhunt-hq", "draw": jobhunt, "seed": 53, "name": "Job Hunt HQ", "lang": "Go", "license": "MIT",
     "pitch": ["A job-search command center", "that runs on your own machine."],
     "about": "A job-search command center that runs on your own machine. One Go binary, one page, and your "
              "data in a SQLite file. No accounts, no cloud.",
     "desc": "A board with Applied, Screen and Offer columns, where one card moves across to an offer."},
    {"slug": "ariadne", "draw": ariadne, "seed": 59, "name": "Ariadne", "lang": "Rust", "license": "MIT/APACHE-2.0",
     "pitch": ["A deterministic call graph, served", "to your agents in under 5 ms."],
     "about": "The thread through the labyrinth. A deterministic call graph for your whole codebase, served to "
              "agents over MCP and LSP in under 5 ms. Written in Rust and shipped as a single static binary.",
     "desc": "A thread runs from a spool through a maze to the way out."},
    {"slug": "senna", "draw": senna, "seed": 61, "name": "Senna", "lang": "Shell", "license": "MIT",
     "pitch": ["My Claude Code harness, packaged", "as a plugin marketplace."],
     "about": "My Claude Code harness, packaged as a plugin marketplace. Every project gets the same guardrails, "
              "hooks, agents, and review workflow.",
     "desc": "An agent weaves down a lane, lighting gates marked guard, hooks and review on its way to ship."},
]


def render_small(card: dict, t: dict, x: dict) -> str:
    rng = random.Random(card["seed"])
    shop = card in WORKSHOP
    svg = Svg()
    svg.defs.append(f'<clipPath id="card"><rect x="1" y="1" width="{W - 2}" height="{SH - 2}" rx="16"/></clipPath>'
                    f'<clipPath id="band"><rect width="{W}" height="{SVH}"/></clipPath>')
    paper(svg, x, dots=not shop)
    css = card["draw"](svg, t, x, rng)
    if shop:
        css = INK + css
        note = "".join(f'<tspan x="{PAD}" dy="{0 if i == 0 else 13}">{html.escape(line)}</tspan>'
                       for i, line in enumerate(card["note"]))
        svg.add(f'<text class="mono" x="{PAD}" y="41" font-size="9" letter-spacing="1.2"'
                f' fill="{t["muted"]}">{note}</text>')
        alt = f'{card["name"]}, in the workshop. {card["about"]}'
        dot = x["amber"]
        status, where, where_fill, spacing = "IN PROGRESS", f'FIG. {card["fig"]:02d}', t["muted"], "1.4"
        dash = ' stroke-dasharray="5 4"'
    else:
        alt = f'{card["name"]}. {card["about"]} Open source on GitHub.'
        dot = LANG[card["lang"]]
        status, where = f'{card["lang"].upper()} · {card["license"]}', "GitHub →"
        where_fill, spacing, dash = t["accent"], ".4", ""
    pulse = f'<circle class="pulse" cx="{PAD + 3.5}" cy="{SH - 22.5}" r="3.5" fill="{dot}"/>' if shop else ""
    pitch = "".join(f'<tspan x="{PAD}" dy="{0 if i == 0 else 19}">{html.escape(line)}</tspan>'
                    for i, line in enumerate(card["pitch"]))
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {SH}" width="{W}" height="{SH}" role="img" aria-labelledby="t d">
  <title id="t">{html.escape(alt)}</title>
  <desc id="d">{html.escape(card["desc"])}</desc>
  <style>{SMALL_STYLE}{css}{REDUCED}
  </style>
  <defs>{"".join(svg.defs)}</defs>
  <g clip-path="url(#card)">
    <rect width="{W}" height="{SH}" fill="{x["panel"]}"/>
    <g clip-path="url(#band)">
{chr(10).join(svg.body)}
    </g>
    <path d="M0 {SVH}H{W}" stroke="{t["border"]}"{dash}/>
  </g>
  <rect x="1" y="1" width="{W - 2}" height="{SH - 2}" rx="16" fill="none" stroke="{t["border"]}"{dash}/>

  <text class="serif" x="{PAD - 1}" y="{SVH + 37}" font-size="25" fill="{t["fg"]}">{html.escape(card["name"])}</text>
  <text class="serif" x="{PAD}" y="{SVH + 61}" font-size="15" fill="{t["muted"]}">{pitch}</text>
  <g class="mono" font-size="11" letter-spacing="1.4">
    {pulse}<circle cx="{PAD + 3.5}" cy="{SH - 22.5}" r="3.5" fill="{dot}"/>
    <text x="{PAD + 13}" y="{SH - 19}" fill="{t["muted"]}">{status}</text>
    <text x="{W - PAD}" y="{SH - 19}" text-anchor="end" fill="{where_fill}" letter-spacing="{spacing}">{where}</text>
  </g>
</svg>
"""


def main() -> None:
    out_dir = ROOT / "assets" / "cards"
    out_dir.mkdir(parents=True, exist_ok=True)
    jobs = [(card, render) for card in CARDS] + [(card, render_small) for card in WORKSHOP + OSS]
    for card, draw in jobs:
        for name, theme in hero.THEMES.items():
            out = out_dir / f"{card['slug']}-{name}.svg"
            out.write_text(draw(card, theme, EXTRA[name]))
            print(f"wrote {out.relative_to(ROOT)} ({out.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
