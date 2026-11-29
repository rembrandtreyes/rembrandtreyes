#!/usr/bin/env python3
"""Render the README's bottom furniture to match the cards and the snake.

    assets/toolbox-{light,dark}.svg      what I build with, as a panel the same
                                         width as the framed contribution snake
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

# The same frame as scripts/frame-snake.py: 936 wide, header text 30 down, a
# rule at 44, and content lined up with the contribution grid (x 46 to 890).
TW, X0, X1, HEAD_Y, RULE_Y = 936, 46, 890, 30, 44
GAP, ROW = 48, 72
COLW = (X1 - X0 - GAP) / 2
TH = RULE_Y + 3 * ROW + 8
CHIP_H, CHIP_FONT, CHIP_LS = 26, 12.5, 0.2


def toolbox(t: dict, x: dict) -> str:
    cells, n = [], 0
    for i, (label, tools) in enumerate(TOOLBOX):
        col, row = i % 2, i // 2
        cx, top = X0 + col * (COLW + GAP), RULE_Y + row * ROW
        if row:
            cells.append(f'<path d="M{num(cx)} {top}H{num(cx + COLW)}" stroke="{t["border"]}"'
                         f' stroke-dasharray="2 4"/>')
        cells.append(f'<text x="{num(cx)}" y="{top + 27}" font-size="10.5" letter-spacing="1.4" fill="{t["muted"]}">'
                     f'<tspan fill="{t["accent"]}">{i + 1:02d}</tspan><tspan dx="10">{html.escape(label.upper())}</tspan>'
                     f'</text>')
        px = cx
        for tool in tools:
            dot = LANG.get(tool)
            w = text_width(tool, CHIP_FONT, CHIP_LS) + 24 + (13 if dot else 0)
            y = top + 37
            tx = px + 12 + (13 if dot else 0)
            chip = (f'<rect x="{num(px)}" y="{y}" width="{num(w)}" height="{CHIP_H}" rx="{CHIP_H / 2}"'
                    f' fill="{x["tile"]}" stroke="{x["tile_edge"]}"/>')
            if dot:
                chip += f'<circle cx="{num(px + 15.5)}" cy="{y + CHIP_H / 2}" r="3.5" fill="{dot}"/>'
            chip += (f'<text x="{num(tx)}" y="{y + 17.4}" font-size="{CHIP_FONT}" letter-spacing="{CHIP_LS}"'
                     f' fill="{t["fg"]}">{html.escape(tool)}</text>')
            cells.append(f'<g class="chip" style="animation-delay:{num(0.15 + n * 0.04)}s">{chip}</g>')
            px += w + 8
            n += 1
    count = sum(len(tools) for _, tools in TOOLBOX)
    alt = "Toolbox. " + " ".join(f"{label}: {', '.join(tools)}." for label, tools in TOOLBOX)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {TW} {TH}" width="{TW}" height="{TH}" role="img" aria-labelledby="t">
  <title id="t">{html.escape(alt)}</title>
  <style>
    text {{ font-family: {MONO}; }}
    .pulse {{ transform-box: fill-box; transform-origin: center; animation: pulse 2.4s ease-out infinite; }}
    @keyframes pulse {{ from {{ opacity: .7; transform: scale(1); }} to {{ opacity: 0; transform: scale(2.6); }} }}
    .chip {{ animation: rise .9s cubic-bezier(.2,.7,.2,1) backwards; }}
    @keyframes rise {{ from {{ opacity: 0; transform: translateY(5px); }} }}{REDUCED}
  </style>
  <defs><clipPath id="panel"><rect x="1" y="1" width="{TW - 2}" height="{TH - 2}" rx="16"/></clipPath></defs>
  <g clip-path="url(#panel)">
    <rect width="{TW}" height="{TH}" fill="{x["panel"]}"/>
    <path d="M0 {RULE_Y}H{TW}" stroke="{t["border"]}"/>
  </g>
  <rect x="1" y="1" width="{TW - 2}" height="{TH - 2}" rx="16" fill="none" stroke="{t["border"]}"/>
  <g font-size="11" letter-spacing="1.4" fill="{t["muted"]}">
    <circle class="pulse" cx="{X0 + 3.5}" cy="{HEAD_Y - 3.5}" r="3.5" fill="{t["accent"]}"/>
    <circle cx="{X0 + 3.5}" cy="{HEAD_Y - 3.5}" r="3.5" fill="{t["accent"]}"/>
    <text x="{X0 + 13}" y="{HEAD_Y}">TOOLBOX · WHAT I BUILD WITH</text>
    <text x="{X1}" y="{HEAD_Y}" text-anchor="end">{count} TOOLS</text>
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
        out = ROOT / "assets" / f"toolbox-{name}.svg"
        out.write_text(toolbox(theme, EXTRA[name]))
        print(f"wrote {out.relative_to(ROOT)} ({out.stat().st_size / 1024:.1f} KB)")
        for slug, label, icon in LINKS:
            out = links / f"{slug}-{name}.svg"
            out.write_text(pill(label, icon, theme, EXTRA[name]))
            print(f"wrote {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
