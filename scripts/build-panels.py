#!/usr/bin/env python3
"""Render the README's bottom furniture to match the cards and the snake.

    assets/toolbox{,-narrow}-{light,dark}.svg
                                         what I build with: a panel the same width
                                         as the framed contribution snake, and a
                                         one-column version for phones
    assets/links/<slug>-{light,dark}.svg one pill per link in the footer

The toolbox is two columns of drawers, each a label over a row of chips, with
GitHub's language colors on the language chips. Chips settle into place once
on load. The footer pills are separate images so they wrap on narrow screens;
each arrow leans toward its link now and then. Reduced-motion settings hold
everything still.

    python3 scripts/build-panels.py
"""

from __future__ import annotations

import html
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Share the palette with the hero and the cards.
_spec = importlib.util.spec_from_file_location("cards", Path(__file__).with_name("build-cards.py"))
cards = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cards)
THEMES, EXTRA, LANG, num = cards.hero.THEMES, cards.EXTRA, cards.LANG, cards.num

MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"
REDUCED = """
    @media (prefers-reduced-motion: reduce) {
      * { animation: none !important; }
    }"""


def text_width(s: str, size: float, spacing: float) -> float:
    """Monospace: every character is about 0.6em, plus the letter spacing."""
    return len(s) * (0.6 * size + spacing)


# ---------------------------------------------------------------- toolbox

TOOLBOX = [
    ("Languages", ["TypeScript", "Go", "Rust", "Python", "C#"]),
    ("Frontend", ["React", "Next.js", "React Native"]),
    ("Backend and data", ["Node.js", "Postgres", "Supabase", "SQLite"]),
    ("Infrastructure", ["Docker", "Vercel"]),
    ("AI", ["Claude", "MCP", "agent orchestration"]),
    ("Games", ["Unity"]),
]

# Two layouts. The wide one shares the snake panel's frame: 936 wide, header
# text 30 down, a rule at 44, and content lined up with the contribution grid
# (x 46 to 890). The narrow one is for phones: one column, 600 wide, with
# everything scaled up so it stays legible at about half size.
WIDE = {"w": 936, "x0": 46, "x1": 890, "head": 30, "rule": 44, "cols": 2, "gap": 48,
        "head_font": 11, "head_ls": 1.4, "label_font": 10.5, "label_ls": 1.4, "chip_h": 26, "chip_font": 12.5}
NARROW = {"w": 600, "x0": 32, "x1": 568, "head": 44, "rule": 66, "cols": 1, "gap": 0,
          "head_font": 17, "head_ls": 2, "label_font": 16, "label_ls": 1.8, "chip_h": 40, "chip_font": 19}
CHIP_LS = 0.2


def toolbox(t: dict, x: dict, lay: dict = WIDE) -> str:
    w, x0, x1 = lay["w"], lay["x0"], lay["x1"]
    k = lay["chip_h"] / 26  # chip geometry was drawn at 26 high; everything else scales from it
    ch, cf, space = lay["chip_h"], lay["chip_font"], 8 * k
    colw = (x1 - x0 - lay["gap"] * (lay["cols"] - 1)) / lay["cols"]
    cells, n, top = [], 0, lay["rule"]
    groups = list(enumerate(TOOLBOX))
    for first in range(0, len(groups), lay["cols"]):
        row_h = 0
        for col, (i, (label, tools)) in enumerate(groups[first:first + lay["cols"]]):
            cx = x0 + col * (colw + lay["gap"])
            if first:
                cells.append(f'<path d="M{num(cx)} {num(top)}H{num(cx + colw)}" stroke="{t["border"]}"'
                             f' stroke-dasharray="{num(2 * k)} {num(4 * k)}"/>')
            cells.append(f'<text x="{num(cx)}" y="{num(top + 27 * k)}" font-size="{lay["label_font"]}"'
                         f' letter-spacing="{lay["label_ls"]}" fill="{t["muted"]}"><tspan fill="{t["accent"]}">'
                         f'{i + 1:02d}</tspan><tspan dx="{num(10 * k)}">{html.escape(label.upper())}</tspan></text>')
            px, py = cx, top + 37 * k
            for tool in tools:
                dot = LANG.get(tool)
                cw = text_width(tool, cf, CHIP_LS) + 24 * k + (13 * k if dot else 0)
                if px > cx and px + cw > cx + colw + lay["gap"] / 2:  # wrap onto a new row of chips
                    px, py = cx, py + ch + space
                chip = (f'<rect x="{num(px)}" y="{num(py)}" width="{num(cw)}" height="{num(ch)}" rx="{num(ch / 2)}"'
                        f' fill="{x["tile"]}" stroke="{x["tile_edge"]}"/>')
                if dot:
                    chip += (f'<circle cx="{num(px + 15.5 * k)}" cy="{num(py + ch / 2)}" r="{num(3.5 * k)}"'
                             f' fill="{dot}"/>')
                chip += (f'<text x="{num(px + 12 * k + (13 * k if dot else 0))}" y="{num(py + 17.4 * k)}"'
                         f' font-size="{cf}" letter-spacing="{CHIP_LS}" fill="{t["fg"]}">{html.escape(tool)}</text>')
                cells.append(f'<g class="chip" style="animation-delay:{num(0.15 + n * 0.04)}s">{chip}</g>')
                px += cw + space
                n += 1
            row_h = max(row_h, py + ch + 9 * k - top)
        top += row_h
    h = round(top + 8 * k)

    hf = lay["head_font"]
    r = hf * 3.5 / 11
    count = sum(len(tools) for _, tools in TOOLBOX)
    alt = "Toolbox. " + " ".join(f"{label}: {', '.join(tools)}." for label, tools in TOOLBOX)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-labelledby="t">
  <title id="t">{html.escape(alt)}</title>
  <style>
    text {{ font-family: {MONO}; }}
    .pulse {{ transform-box: fill-box; transform-origin: center; animation: pulse 2.4s ease-out infinite; }}
    @keyframes pulse {{ from {{ opacity: .7; transform: scale(1); }} to {{ opacity: 0; transform: scale(2.6); }} }}
    .chip {{ animation: rise .9s cubic-bezier(.2,.7,.2,1) backwards; }}
    @keyframes rise {{ from {{ opacity: 0; transform: translateY(5px); }} }}{REDUCED}
  </style>
  <defs><clipPath id="panel"><rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="16"/></clipPath></defs>
  <g clip-path="url(#panel)">
    <rect width="{w}" height="{h}" fill="{x["panel"]}"/>
    <path d="M0 {lay["rule"]}H{w}" stroke="{t["border"]}"/>
  </g>
  <rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="16" fill="none" stroke="{t["border"]}"/>
  <g font-size="{hf}" letter-spacing="{lay["head_ls"]}" fill="{t["muted"]}">
    <circle class="pulse" cx="{num(x0 + r)}" cy="{num(lay["head"] - r)}" r="{num(r)}" fill="{t["accent"]}"/>
    <circle cx="{num(x0 + r)}" cy="{num(lay["head"] - r)}" r="{num(r)}" fill="{t["accent"]}"/>
    <text x="{num(x0 + 2 * r + hf * 6 / 11)}" y="{lay["head"]}">TOOLBOX · WHAT I BUILD WITH</text>
    <text x="{x1}" y="{lay["head"]}" text-anchor="end">{count} TOOLS</text>
  </g>
  {chr(10).join("  " + c for c in cells).strip()}
</svg>
"""


# ---------------------------------------------------------------- link pills

PH, PFONT, PLS = 40, 12.5, 0.4
ICON = 'fill="none" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"'
LINKS = [  # slug, label, icon paths drawn in a 16-unit box centered on (25, 20)
    ("site", "rembrandtreyes.com",
     "M18 20a7 7 0 1 0 14 0a7 7 0 1 0 -14 0M22 20a3 7 0 1 0 6 0a3 7 0 1 0 -6 0M18 20H32"),
    ("studio", "lorem.llc",
     "M17 24H33M20 24a5 5 0 0 1 10 0M25 14.5V16.5M18.5 17.5L20 19M31.5 17.5L30 19"),
    ("linkedin", "LinkedIn",
     "M21 13H29A3 3 0 0 1 32 16V24A3 3 0 0 1 29 27H21A3 3 0 0 1 18 24V16A3 3 0 0 1 21 13Z"
     "M21.8 19.5V24M21.8 16.6V16.7M24.6 24V19.5M24.6 21.6a2.2 2.2 0 0 1 4.4 0V24"),
    ("email", "hello@lorem.llc",
     "M19 15H31A1.5 1.5 0 0 1 32.5 16.5V23.5A1.5 1.5 0 0 1 31 25H19A1.5 1.5 0 0 1 17.5 23.5V16.5A1.5 1.5 0 0 1 19 15Z"
     "M18 16L25 21L32 16"),
]


def pill(label: str, icon: str, t: dict, x: dict) -> str:
    tw = text_width(label, PFONT, PLS)
    w = round(42 + tw + 14 + 10 + 16)
    ax = w - 26
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {PH}" width="{w}" height="{PH}" role="img" aria-labelledby="t">
  <title id="t">{html.escape(label)}</title>
  <style>
    .go {{ animation: go 4s ease-in-out infinite; }}
    @keyframes go {{ 0%, 70%, 100% {{ transform: none; }} 80% {{ transform: translateX(2.5px); }} 90% {{ transform: none; }} }}{REDUCED}
  </style>
  <rect x=".5" y=".5" width="{w - 1}" height="{PH - 1}" rx="{(PH - 1) / 2}" fill="{x["panel"]}" stroke="{t["border"]}"/>
  <path d="{icon}" stroke="{t["accent"]}" {ICON}/>
  <text x="42" y="24.4" font-family="{MONO}" font-size="{PFONT}" letter-spacing="{PLS}" fill="{t["fg"]}">{html.escape(label)}</text>
  <path class="go" d="M{ax} 20h10m-4 -4l4 4l-4 4" stroke="{t["accent"]}" {ICON}/>
</svg>
"""


def main() -> None:
    links = ROOT / "assets" / "links"
    links.mkdir(parents=True, exist_ok=True)
    for name, theme in THEMES.items():
        for suffix, lay in (("", WIDE), ("-narrow", NARROW)):
            out = ROOT / "assets" / f"toolbox{suffix}-{name}.svg"
            out.write_text(toolbox(theme, EXTRA[name], lay))
            print(f"wrote {out.relative_to(ROOT)} ({out.stat().st_size / 1024:.1f} KB)")
        for slug, label, icon in LINKS:
            out = links / f"{slug}-{name}.svg"
            out.write_text(pill(label, icon, theme, EXTRA[name]))
            print(f"wrote {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
