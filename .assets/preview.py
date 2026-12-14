"""Build a portable offline visual review gallery."""

import argparse
import subprocess
import sys
from pathlib import Path

import seasonal


def picture(path: str, label: str) -> str:
    return f'<img src="{path}" alt="{label}">'


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    root = parser.parse_args().output.resolve()
    root.mkdir(parents=True, exist_ok=True)
    sections = []
    baseline = {}
    for season in seasonal.THEMES:
        dest = root / season
        subprocess.run(
            [
                sys.executable,
                str(Path(__file__).with_name("build.py")),
                "--fixture",
                "--output",
                str(dest),
                "--theme",
                season,
            ],
            check=True,
        )
        assets = dest / "assets"
        other = {
            p.name: p.read_bytes()
            for p in assets.glob("*.svg")
            if p.name != "banner.svg"
        }
        if season == "default":
            baseline = other
        elif other != baseline:
            raise RuntimeError(f"Non-banner assets changed in {season}")
        panels = []
        for color in ("light", "dark"):
            for size in ("wide", "narrow"):
                prefix = f"{season}/assets/"
                terminal = "terminal" if size == "wide" else "terminal-narrow"
                images = "".join(
                    (
                        picture(prefix + "banner.svg", f"{season} banner"),
                        picture(prefix + f"board-{size}-{color}.svg", "Stats board"),
                        picture(prefix + f"{terminal}-{color}.svg", "Terminal"),
                    )
                )
                panels.append(
                    f'<div class="panel {color} {size}"><h3>{color} / {size}</h3>{images}</div>'
                )
        sections.append(f"<section><h2>{season}</h2>{''.join(panels)}</section>")
    html = """<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Profile previews :)</title>
<style>
body {font: 16px system-ui; margin: 24px; background: #f2f4f7; color: #24292f}
section {margin-bottom: 40px; display: grid; gap: 12px; grid-template-columns: repeat(auto-fit, minmax(min(100%, 500px), 1fr))}
h2 {grid-column: 1/-1; text-transform: capitalize}
.panel {padding: 16px; border: 1px solid #a9b1ba; border-radius: 12px; min-width: 0}
.light {background: #fff; color: #24292f; color-scheme: light}
.dark {background: #0d1117; color: #f0f6fc; color-scheme: dark}
img {display: block; width: 100%; max-width: 760px; height: auto; margin: 12px auto}
.narrow img {max-width: 480px}
</style>
<h1>Profile previews :)</h1>
<p>Fixture data only. Five seasons, light/dark, wide/narrow. Open locally to see the gentle animations.</p>
"""
    (root / "index.html").write_text(html + "\n".join(sections) + "\n</html>\n")


if __name__ == "__main__":
    main()
