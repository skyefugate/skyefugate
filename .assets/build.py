#!/usr/bin/env python3
"""Build the profile graphics as local SVGs (no third-party image services).

Run from the repo root:  python3 .assets/build.py
Writes assets/banner.svg (light/dark CSS inside), the terminal card
(cards.py, dark and light files), plus the stats board in four variants, assets/board-{wide,narrow}-{dark,light}.svg
(see board.py). Yesterday's numbers live in .assets/state.json so the board can
show change since the last run, and the README <picture> block is rewritten
with content-based cache hashes.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import board
import cards
import public_data
import seasonal

OUT = Path(__file__).resolve().parent.parent / "assets"

# Grafana-ish palette, same family as the EIT org page.
BLUE_L, BLUE, GREEN, PURPLE, ORANGE, YELLOW, RED = (
    "#8AB8FF",
    "#5794F2",
    "#73BF69",
    "#B877D9",
    "#FF9830",
    "#FADE2A",
    "#F2495C",
)
PALETTE = [BLUE, BLUE_L, GREEN, PURPLE, ORANGE, YELLOW, RED]

FONT = {  # 5x5 pixel letters
    "S": [".####", "#....", ".###.", "....#", "####."],
    "K": ["#...#", "#..#.", "###..", "#..#.", "#...#"],
    "Y": ["#...#", ".#.#.", "..#..", "..#..", "..#.."],
    "E": ["#####", "#....", "####.", "#....", "#####"],
    "F": ["#####", "#....", "####.", "#....", "#...."],
    "U": ["#...#", "#...#", "#...#", "#...#", ".###."],
    "G": [".####", "#....", "#..##", "#...#", ".####"],
    "A": [".###.", "#...#", "#####", "#...#", "#...#"],
    "T": ["#####", "..#..", "..#..", "..#..", "..#.."],
}


def wordmark(text: str, x0: float, y0: float, cw: int, ch: int) -> str:
    rects, x = [], x0
    for c in text:
        if c == " ":
            x += cw * 3
            continue
        for r, row in enumerate(FONT[c]):
            for col, bit in enumerate(row):
                if bit == "#":
                    rects.append(
                        f'<rect x="{x + col * cw:g}" y="{y0 + r * ch:g}" width="{cw}" height="{ch}"/>'
                    )
        x += cw * 6
    return "".join(rects)


def text_width(text: str, cw: int) -> int:
    return sum(cw * 3 if c == " " else cw * 6 for c in text) - cw


def banner(today=None, theme="auto") -> str:
    today = today or datetime.now(timezone.utc).date()
    selected = (
        seasonal.pick_theme(today) if theme == "auto" else seasonal.by_name(theme)
    )
    accents = seasonal.render(selected)
    W, H, cw, ch, name = 760, 200, 10, 17, "SKYE FUGATE"
    x0 = (W - text_width(name, cw)) / 2
    y0 = 30
    # Signal pulses: rings that grow out of two "nodes", like a ping.
    nodes = [(52, 70, BLUE), (708, 120, PURPLE)]
    pulses = "".join(
        f'<circle cx="{cx}" cy="{cy}" r="4" fill="{c}"/>'
        f'<circle class="p" cx="{cx}" cy="{cy}" r="4" stroke="{c}" style="animation-delay:{i * 1.2}s"/>'
        f'<circle class="p" cx="{cx}" cy="{cy}" r="4" stroke="{c}" style="animation-delay:{i * 1.2 + 1.2}s"/>'
        for i, (cx, cy, c) in enumerate(nodes)
    )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Skye Fugate">
<defs>
  <linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{BLUE_L}"/><stop offset=".5" stop-color="{BLUE}"/><stop offset="1" stop-color="{PURPLE}"/></linearGradient>
  <linearGradient id="shine" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".55"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
  <clipPath id="word">{wordmark(name, x0, y0, cw, ch)}</clipPath>
</defs>
<style>
  .s {{ font: 600 14px ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; fill: #59636e; letter-spacing: 6px; }}
  .p {{ fill: none; stroke-width: 1.5; transform-box: fill-box; transform-origin: center; animation: ping 2.4s ease-out 3 both; }}
  .sweep {{ animation: sweep 3s ease-in-out 1s 2 both; }}
  @keyframes ping {{ from {{ transform: scale(1); opacity: .9; }} to {{ transform: scale(7); opacity: 0; }} }}
  @keyframes sweep {{ from {{ transform: translateX(-200px); }} to {{ transform: translateX({W}px); }} }}
  @media (prefers-color-scheme: dark) {{ .s {{ fill: #9198a1; }} }}
  @media (prefers-reduced-motion: reduce) {{ .p, .sweep {{ animation: none; opacity: 0; }} }}
{seasonal.CSS if accents else ''}
</style>
<path d="M52 70 C 200 150, 560 20, 708 120" fill="none" stroke="url(#g)" stroke-width="1.5" stroke-dasharray="4 6" opacity=".5"/>
{pulses}
<g fill="{BLUE}" opacity=".35" shape-rendering="crispEdges" transform="translate(4 4)">{wordmark(name, x0, y0, cw, ch)}</g>
<g fill="url(#g)" shape-rendering="crispEdges">{wordmark(name, x0, y0, cw, ch)}</g>
<g clip-path="url(#word)"><rect class="sweep" x="0" y="0" width="160" height="{H}" fill="url(#shine)"/></g>
<text class="s" x="{W / 2}" y="{H - 34}" text-anchor="middle">─── NETWORK · CLOUD · AI ───</text>
{accents}
</svg>
"""


ROOT = OUT.parent
STATE = ROOT / ".assets" / "state.json"
README = ROOT / "README.md"


def update_readme(block: str, name: str = "board") -> None:
    start, end = f"<!-- {name}:start -->", f"<!-- {name}:end -->"
    text = README.read_text()
    a, b = text.index(start), text.index(end)
    README.write_text(text[: a + len(start)] + "\n" + block + "\n" + text[b:])


def main():
    import argparse
    from xml.etree import ElementTree as ET

    global OUT, README, STATE
    parser = argparse.ArgumentParser()
    parser.add_argument("--fixture", action="store_true")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--theme", default="auto", help="Seasonal banner override")
    args = parser.parse_args()
    if args.fixture:
        if not args.output:
            parser.error("Fixture builds require --output outside the checkout")
        dest = args.output.resolve()
        if dest == ROOT or ROOT in dest.parents:
            parser.error("Preview must be outside the checkout")
        dest.mkdir(parents=True, exist_ok=True)
        template = README.read_text()
        OUT = dest / "assets"
        README = dest / "README.md"
        STATE = dest / "state.json"
        README.write_text(template)
        if STATE.exists():
            STATE.unlink()
    elif args.output:
        parser.error("--output is supported with --fixture only")
    OUT.mkdir(parents=True, exist_ok=True)
    today = datetime.now(timezone.utc).date()
    (OUT / "banner.svg").write_text(banner(today, args.theme))
    for theme in ("dark", "light"):
        (OUT / f"terminal-{theme}.svg").write_text(cards.terminal(theme))
        (OUT / f"terminal-narrow-{theme}.svg").write_text(cards.narrow(theme))

    if args.fixture:
        from test_board import DATA

        data = DATA
    else:
        data = public_data.fetch(today)
    state = json.loads(STATE.read_text()) if STATE.exists() else None
    if state and state.get("scope") != public_data.SCOPE:
        state = None
    base = board.baseline(state, data["today"])
    values = {k: data[k] for k in board.DELTA_KEYS}
    dl = board.deltas(values, base)
    for size in ("wide", "narrow"):
        for theme in ("dark", "light"):
            (OUT / f"board-{size}-{theme}.svg").write_text(
                board.render(data, dl, base, size == "wide", theme)
            )
    STATE.write_text(
        json.dumps(
            {
                **board.next_state(state, data["today"], values),
                "scope": public_data.SCOPE,
            },
            indent=2,
        )
        + "\n"
    )

    def version(pattern):
        digest = hashlib.sha256()
        for path in sorted(OUT.glob(pattern)):
            digest.update(path.read_bytes())
        return digest.hexdigest()[:12]

    update_readme(
        f'<img src="assets/banner.svg?v={version("banner.svg")}" alt="Skye Fugate" width="760">',
        "banner",
    )
    v = version("terminal-*.svg")
    update_readme(
        cards.responsive_picture(
            "What I work on (show interfaces) and my talks at SecDSM Dec 2025 and SecKC Sep 2026 (traceroute)",
            v,
        ),
        "terminal",
    )
    update_readme(board.picture(version("board-*.svg"), board.summary(data, dl, base)))
    update_readme(f"Public telemetry refreshed {data['today']} UTC.", "freshness")
    for path in OUT.glob("*.svg"):
        ET.parse(path)
    print("wrote", ", ".join(p.name for p in sorted(OUT.glob("*.svg"))))


if __name__ == "__main__":
    main()
