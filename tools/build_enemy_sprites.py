"""Cut the Mountain of Faith generic enemies out of the ripped sheet.

Run from the project root:  python tools/build_enemy_sprites.py
Reads  assets/touhou_raw/51906.png  (Spriters Resource, ripped by Saigyou R.)
Writes assets/images/enemies/<kind>_<colour>_<NN>.png
"""
import os
import sys
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
sys.path.insert(0, str(Path(__file__).resolve().parent))

import pygame

import slice_sheet as ss

ROOT = Path(__file__).resolve().parent.parent
SHEET = ROOT / "assets" / "touhou_raw" / "51906.png"
OUT = ROOT / "assets" / "images" / "enemies"
COLOURS = ("blue", "red", "green", "yellow")
CELL = 32


def main():
    pygame.init()
    pygame.display.set_mode((1, 1))
    sheet = pygame.image.load(str(SHEET)).convert_alpha()
    OUT.mkdir(parents=True, exist_ok=True)

    # Column boundaries come from the plain fairy block (12 frames per row).
    rows = ss.grid_cells(sheet, (46, 1640, 396, 120), min_gap=0)
    rows = [[c for c in r if c.w >= 20] for r in rows]
    xs = [c.x for c in rows[0]]
    assert len(rows) == 4 and len(xs) == 12, (len(rows), len(xs))
    ys = [r[0].y for r in rows]

    def save(img, name):
        pygame.image.save(img, str(OUT / f"{name}.png"))

    # Plain fairies: blue / red / green / yellow, 12 frames each.
    for ci, colour in enumerate(COLOURS):
        for fi, x in enumerate(xs):
            rect = pygame.Rect(x - 1, ys[ci] - 2, CELL, CELL)
            save(ss.cut(sheet, rect), f"fairy_{colour}_{fi:02d}")

    # Hat fairies (the tougher variant). Rows have no gaps, so use a 32px pitch.
    hat_y0 = 1381
    for ci, colour in enumerate(COLOURS):
        for fi, x in enumerate(xs):
            rect = pygame.Rect(x - 1, hat_y0 + CELL * ci, CELL, CELL)
            save(ss.cut(sheet, rect), f"hat_{colour}_{fi:02d}")

    # Sunflower fairy: 8 wing-flap frames along the bottom of the sheet.
    cells = ss.grid_cells(sheet, (46, 1766, 516, 60), min_gap=1)[0]
    width = max(c.w for c in cells)
    height = max(c.h for c in cells)
    for fi, rect in enumerate(cells):
        save(ss.cut(sheet, rect, pad_to=(width, height)), f"sunflower_{fi:02d}")
    print(f"wrote {len(list(OUT.glob('*.png')))} frames to {OUT}")


if __name__ == "__main__":
    main()
