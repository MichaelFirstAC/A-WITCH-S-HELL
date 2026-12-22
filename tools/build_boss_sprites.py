"""Cut the five boss characters out of the ripped Mountain of Faith sheet.

Run from the project root:  python tools/build_boss_sprites.py
Reads  assets/touhou_raw/51906.png  (Spriters Resource, ripped by Saigyou R.)
Writes assets/images/bosses/<boss>_<row>_<col>.png  (rows are animation
strips on the sheet; every frame of a boss is padded to one common size).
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
OUT = ROOT / "assets" / "images" / "bosses"
FX = ROOT / "assets" / "images" / "bossfx"      # auras, pillars, seal, frog

# boss -> (region on the sheet, which sprite rows of that region to keep)
BOSSES = {
    "shizuha": ((44, 84, 250, 125), (0, 1)),
    "minoriko": ((44, 84, 250, 245), (2, 3)),      # shares Shizuha's box
    "hina": ((324, 84, 250, 190), (0, 1, 2)),
    "nitori": ((604, 84, 250, 160), (0, 1)),
    "momiji": ((44, 476, 250, 62), (0,)),
    "aya": ((324, 476, 250, 195), (0, 1, 2)),
    "sanae": ((604, 476, 250, 210), (0, 1, 2)),
    "kanako": ((44, 796, 250, 320), (0, 1, 2, 3, 4)),
    "suwako": ((580, 796, 250, 520), tuple(range(8))),
}

# single sprites (name -> region); the biggest opaque blob in the region is cut
EXTRAS = {
    "kanako_aura": (298, 792, 250, 250),            # flower-circle invincibility effect
    "seal": (44, 1508, 70, 66),                     # hexagram magic circle
    "frog": (850, 820, 235, 320),                   # Suwako's frog
}


def cut_extra(sheet, name, region):
    sub = sheet.subsurface(pygame.Rect(region)).copy()
    box = pygame.mask.from_surface(sub, 16).get_bounding_rects()
    rect = box[0].unionall(box[1:]) if len(box) > 1 else box[0]
    img = sub.subsurface(rect).copy()
    if name == "kanako_aura":       # the region also catches the sheet's caption text
        r = 121
        circle = pygame.Surface((2 * r, 2 * r), pygame.SRCALPHA)
        pygame.draw.circle(circle, (255, 255, 255, 255), (r, r), r)
        out = pygame.Surface((2 * r, 2 * r), pygame.SRCALPHA)
        out.blit(sub, (0, 0), pygame.Rect(2, 3, 2 * r, 2 * r))
        out.blit(circle, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
        img = out
    FX.mkdir(exist_ok=True)
    pygame.image.save(img, str(FX / f"{name}.png"))
    print(f"{name}: {img.get_width()}x{img.get_height()}")


def cut_onbashira():
    """Kanako's four pillars. The ripped pose sheet (Th10KanakoYasakaOnbashira)
    shows them fanned out behind her; keep the left half, drop the rope and
    Kanako (columns past ``KEEP``) and mirror it so the fan is symmetric. The
    inner ends overlap behind the boss sprite."""
    sheet = pygame.image.load(str(SHEET.parent / "Th10KanakoYasakaOnbashira.png")).convert_alpha()
    keep, overlap = 54, 14
    half = sheet.subsurface((0, 0, keep, sheet.get_height())).copy()
    out = pygame.Surface((2 * keep + overlap, sheet.get_height()), pygame.SRCALPHA)
    out.blit(half, (0, 0))
    out.blit(pygame.transform.flip(half, True, False), (keep + overlap, 0))
    FX.mkdir(exist_ok=True)
    pygame.image.save(out, str(FX / "onbashira.png"))
    print(f"onbashira: {out.get_width()}x{out.get_height()}")


def cut_orbs(sheet):
    """Four yin-yang orbs -> 8 rotation frames each (enemies/orb_<a-d>_NN.png)."""
    out = OUT.parent / "enemies"
    for i, tag in enumerate("abcd"):
        cell = sheet.subsurface(pygame.Rect(48 + 32 * i, 1576, 32, 31)).copy()
        boxes = pygame.mask.from_surface(cell, 16).get_bounding_rects()
        box = boxes[0].unionall(boxes[1:])
        orb = cell.subsurface(box).copy()
        size = max(orb.get_size()) + 6
        for f in range(8):
            canvas = pygame.Surface((size, size), pygame.SRCALPHA)
            canvas.blit(orb, orb.get_rect(center=canvas.get_rect().center))
            rotated = pygame.transform.rotate(canvas, f * 45)
            rect = rotated.get_rect(center=(size // 2, size // 2))
            frame = pygame.Surface((size, size), pygame.SRCALPHA)
            frame.blit(rotated, (0, 0), pygame.Rect((rotated.get_width() - size) // 2,
                                                    (rotated.get_height() - size) // 2, size, size))
            pygame.image.save(frame, str(out / f"orb_{tag}_{f:02d}.png"))
    print("orbs: 4 colours x 8 frames")


def main():
    pygame.init()
    pygame.display.set_mode((1, 1))
    sheet = pygame.image.load(str(SHEET)).convert_alpha()
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob("*.png"):
        old.unlink()
    for name, (region, keep) in BOSSES.items():
        rows = [r for r in ss.grid_cells(sheet, region, min_gap=1)
                if len(r) >= 3 and r[0].h > 20]
        rows = [rows[i] for i in keep if i < len(rows)]
        w = max(c.w for r in rows for c in r)
        h = max(c.h for r in rows for c in r)
        for ri, row in enumerate(rows):
            for ci, rect in enumerate(row):
                img = ss.cut(sheet, rect, pad_to=(w, h))
                pygame.image.save(img, str(OUT / f"{name}_{ri}_{ci}.png"))
        print(f"{name}: {len(rows)} rows, frame size {w}x{h}, cols {[len(r) for r in rows]}")
    for name, region in EXTRAS.items():
        cut_extra(sheet, name, region)
    cut_orbs(sheet)
    cut_onbashira()


if __name__ == "__main__":
    main()
