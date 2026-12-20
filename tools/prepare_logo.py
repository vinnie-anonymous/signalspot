"""
Prepares your logo for the website.

    python tools/prepare_logo.py path/to/your_logo.png

Input: one logo image with the symbol on top and the name underneath, on a white background.
Output (in static/img/):
    logo-full.png      whole logo (symbol + name), cropped, for sign-in pages, README, report
    logo-icon.png      symbol only, square, for the navbar badge
    favicon.png        64 px browser-tab icon
    apple-touch-icon.png  180 px home-screen icon
    favicon.ico        16/32/48/64 px

It finds the symbol and the name by looking for rows that are not white, splitting the picture
at the biggest blank gap, then cropping each part and adding even padding.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "static" / "img"
WHITE_LIMIT = 235      # a pixel with every channel above this counts as "white"
GAP = 30               # blank rows needed to separate the symbol from the name


def row_groups(mask):
    rows = np.where(mask.any(axis=1))[0]
    groups, start, prev = [], rows[0], rows[0]
    for r in rows[1:]:
        if r - prev > GAP:
            groups.append((start, prev)); start = r
        prev = r
    groups.append((start, prev))
    return groups


def bbox(mask, r0, r1):
    cols = np.where(mask[r0:r1 + 1].any(axis=0))[0]
    return cols[0], r0, cols[-1], r1


def pad_square(img, pad_ratio):
    side = int(max(img.size) * (1 + 2 * pad_ratio))
    canvas = Image.new("RGB", (side, side), "white")
    canvas.paste(img, ((side - img.width) // 2, (side - img.height) // 2))
    return canvas


def main(src):
    OUT.mkdir(parents=True, exist_ok=True)
    img = Image.open(src).convert("RGB")
    mask = np.asarray(img).min(axis=2) < WHITE_LIMIT
    groups = row_groups(mask)
    print("row groups found (top, bottom):", groups)

    # Symbol = everything above the last group (the name); if there is only one group, use it all.
    icon_rows = (groups[0][0], groups[-2][1] if len(groups) > 1 else groups[-1][1])
    x0, y0, x1, y1 = bbox(mask, *icon_rows)
    icon = pad_square(img.crop((x0, y0, x1 + 1, y1 + 1)), 0.10).resize((512, 512), Image.LANCZOS)
    icon.save(OUT / "logo-icon.png", optimize=True)

    fx0, fy0, fx1, fy1 = bbox(mask, groups[0][0], groups[-1][1])
    full = img.crop((fx0, fy0, fx1 + 1, fy1 + 1))
    pad = int(max(full.size) * 0.08)
    canvas = Image.new("RGB", (full.width + 2 * pad, full.height + 2 * pad), "white")
    canvas.paste(full, (pad, pad))
    canvas = canvas.resize((800, int(800 * canvas.height / canvas.width)), Image.LANCZOS)
    canvas.save(OUT / "logo-full.png", optimize=True)

    icon.resize((64, 64), Image.LANCZOS).save(OUT / "favicon.png", optimize=True)
    icon.resize((180, 180), Image.LANCZOS).save(OUT / "apple-touch-icon.png", optimize=True)
    icon.save(OUT / "favicon.ico", sizes=[(16, 16), (32, 32), (48, 48), (64, 64)])
    print("Saved:", ", ".join(sorted(p.name for p in OUT.iterdir())))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: python tools/prepare_logo.py path/to/logo.png")
    main(sys.argv[1])
