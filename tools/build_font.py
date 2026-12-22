"""Cut the Mountain of Faith outlined font out of the Fonts sheet.

The sheet holds ASCII 32-126 in a grid, 18 glyphs per row. Each glyph is
trimmed horizontally (so text is proportional) but keeps its full cell height,
which keeps the baseline aligned. Output: assets/images/font/g<ascii>.png

Run:  python tools/build_font.py
"""
import os
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import pygame

ROOT = Path(__file__).resolve().parent.parent
SHEET = ROOT / "assets/touhou_raw/PC _ Computer - Touhou Fuujinroku (Mountain of Faith) - Miscellaneous - Fonts.png"
OUT = ROOT / "assets/images/font"
X0, Y0, CELL, COLS = 51, 13, 14, 18
LAST = 126 - 32 + 1          # glyph count; the sheet's last cells are other symbols


def main():
    pygame.display.init()
    pygame.display.set_mode((1, 1))
    sheet = pygame.image.load(str(SHEET)).convert_alpha()
    OUT.mkdir(parents=True, exist_ok=True)
    made = 0
    for i in range(LAST):
        code = 32 + i
        r, c = divmod(i, COLS)
        cell = sheet.subsurface((X0 + c * CELL, Y0 + r * CELL, CELL, CELL)).copy()
        box = pygame.mask.from_surface(cell).get_bounding_rects()
        if not box:
            continue                      # blank cell (space, backtick)
        left = min(b.left for b in box)
        right = max(b.right for b in box)
        pygame.image.save(cell.subsurface((left, 0, right - left, CELL)),
                          str(OUT / f"g{code}.png"))
        made += 1
    print("glyphs:", made)


if __name__ == "__main__":
    main()
