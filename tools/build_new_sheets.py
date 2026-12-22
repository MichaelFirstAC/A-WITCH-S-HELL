"""Cut the six extra Mountain of Faith sheets in assets/images/ into game assets.

Run from the project root:  python tools/build_new_sheets.py
Credit: ripped by Saigyou R.; art by ZUN / Team Shanghai Alice.

Writes (under assets/images/):
  chars/<reimu|marisa>_<row>_<col>.png   player sprites (rows: idle, left, right)
  chars/<name>.png                       shots, bomb art, option orbs
  faces/<character>_<n>.png              dialogue portraits (n = expression)
  stagebg/<stage>_<role>.png             scrolling stage textures
  spellbg/<stage>_<role>.png             spell card backdrops
  shots/<shape>_<colour>.png             bullet shapes in 16 colours
  items/<name>.png                       pickup icons
"""
import os
import sys
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import pygame

ROOT = Path(__file__).resolve().parent.parent
IMG = ROOT / "assets" / "images"
P = "PC _ Computer - Touhou Fuujinroku (Mountain of Faith) - "
SHEETS = {
    "players": P + "Playable Characters - Playable Characters.png",
    "objects": P + "Miscellaneous - Objects and Projectiles.png",
    "spell": P + "Miscellaneous - Spell Card Effects.png",
    "tiles": P + "Miscellaneous - Stage Tilesets and Textures.png",
    "fonts": P + "Miscellaneous - Fonts.png",
    "faces": "51908.png",
}


def load(key):
    return pygame.image.load(str(IMG / SHEETS[key])).convert_alpha()


def save(img, folder, name):
    out = IMG / folder
    out.mkdir(parents=True, exist_ok=True)
    pygame.image.save(img, str(out / f"{name}.png"))


def crop(sheet, rect):
    return sheet.subsurface(pygame.Rect(rect)).copy()


def tight(sheet, rect, min_alpha=16):
    """Crop ``rect`` then trim to the opaque bounding box."""
    sub = crop(sheet, rect)
    boxes = pygame.mask.from_surface(sub, min_alpha).get_bounding_rects()
    if not boxes:
        return None
    return sub.subsurface(boxes[0].unionall(boxes[1:])).copy()


# -- players --------------------------------------------------------------
def players(sheet):
    mask = pygame.mask.from_surface(sheet.subsurface((0, 0, 552, 160)), 16)
    rects = [c.get_bounding_rects()[0] for c in mask.connected_components(60)]
    rects = [r for r in rects if r.h > 30]
    for name, lo, hi in (("reimu", 0, 275), ("marisa", 275, 552)):
        mine = [r for r in rects if lo <= r.x < hi]
        w, h = max(r.w for r in mine), max(r.h for r in mine)
        for ri, (y0, y1) in enumerate(((0, 60), (60, 110), (110, 160))):
            row = sorted((r for r in mine if y0 <= r.y < y1), key=lambda r: r.x)
            for ci, r in enumerate(row):
                canvas = pygame.Surface((w, h), pygame.SRCALPHA)
                src = sheet.subsurface(r)
                canvas.blit(src, src.get_rect(midbottom=(w // 2, h)))
                save(canvas, "chars", f"{name}_{ri}_{ci}")
        print(f"{name}: frame {w}x{h}")
    # shots / bomb art (hand-picked rects, see the sheet)
    pieces = {
        "reimu_card": (16, 162, 16, 12), "reimu_needle": (144, 161, 16, 6),
        "marisa_star": (280, 161, 31, 14), "marisa_bolt": (313, 160, 23, 16),
        "marisa_beam": (280, 192, 256, 16),
        "rune_a": (18, 210, 61, 60), "rune_b": (83, 211, 60, 59),
        "rune_c": (146, 210, 61, 60), "rune_d": (209, 209, 63, 61),
        "orb_blue": (81, 161, 15, 15), "orb_red": (97, 161, 15, 15),
        "orb_purple": (113, 161, 15, 15), "marisa_circle": (281, 209, 62, 62),
    }
    for name, rect in pieces.items():
        save(crop(sheet, rect), "chars", name)


# -- portraits ------------------------------------------------------------
def faces(sheet):
    mask = pygame.mask.from_surface(sheet, 16)
    rects = [c.get_bounding_rects()[0] for c in mask.connected_components(4000)]
    rects = [r for r in rects if r.h > 250]
    rows = {}
    for r in rects:
        rows.setdefault(round(r.y / 520), []).append(r)
    ordered = []
    for k in sorted(rows):
        ordered += sorted(rows[k], key=lambda r: (r.x))
    # split merged strips (Sanae is one 7-wide blob, Suwako's last two are one)
    cells = []
    for r in ordered:
        n = round(r.w / 256) if r.w > 480 else 1
        for i in range(n):
            cells.append(pygame.Rect(r.x + r.w * i // n, r.y, r.w // n, r.h))
    plan = [("reimu", 8), ("marisa", 2)]
    plan += [("marisa", 6), ("shizuha", 1), ("minoriko", 3)]
    plan += [("minoriko", 1), ("hina", 6), ("nitori", 3)]
    plan += [("nitori", 3), ("aya", 7), ("sanae", 7)]
    plan += [("kanako", 2), ("kanako", 2), ("suwako", 5)]
    return cells, plan


def faces_save(sheet):
    cells, plan = faces(sheet)
    print("face cells:", len(cells), "planned:", sum(n for _, n in plan))
    counts, i = {}, 0
    for name, n in plan:
        for _ in range(n):
            k = counts.get(name, 0)
            counts[name] = k + 1
            save(crop(sheet, cells[i]), "faces", f"{name}_{k}")
            i += 1
    return cells


# -- stage backgrounds and spell backdrops -----------------------------------
STAGE_TILES = {   # name -> rect on the tilesets sheet
    "s1_base": (40, 56, 256, 256), "s1_fg": (40, 320, 256, 256),
    "s2_base": (472, 56, 256, 256), "s2_fg": (472, 320, 502, 512),
    "s3_base": (1288, 192, 512, 512), "s3_fg": (1288, 56, 128, 128),
    "s4_base": (40, 888, 512, 512), "s4_fg": (40, 1408, 512, 256),
    "s5_base": (992, 888, 256, 256), "s5_fg": (992, 1152, 256, 256),
    "s6_base": (1288, 888, 512, 448), "s6_fg": (1816, 1152, 256, 256),
    "extra_base": (40, 1720, 256, 256), "extra_fg": (304, 1720, 256, 256),
}
SPELL_ART = {     # name -> rect on the spell card effects sheet
    "s1_big": (40, 80, 384, 448), "s1_small": (440, 80, 256, 256),
    "s2_big": (744, 80, 384, 448), "s2_small": (1144, 80, 256, 256),
    "s3_big": (40, 600, 384, 448), "s3_small": (440, 600, 256, 256),
    "s4_big": (744, 600, 384, 448), "s4_small": (1144, 600, 256, 256),
    "s5_big": (40, 1120, 384, 448), "s5_small": (440, 1120, 256, 256),
    "s6_big": (744, 1120, 384, 448), "s6_small": (1144, 1120, 128, 128),
    "extra_big": (40, 1640, 384, 448), "extra_small": (440, 1640, 256, 256),
}


def backdrops(tiles, spell):
    for name, rect in STAGE_TILES.items():
        save(crop(tiles, rect), "stagebg", name)
    for name, rect in SPELL_ART.items():
        save(crop(spell, rect), "spellbg", name)


# -- objects ----------------------------------------------------------------
SHAPES = {"ring": (50, 64), "glow": (65, 79), "rice": (81, 95), "knife": (96, 111),
          "charm": (129, 144), "capsule": (145, 160), "star": (178, 191), "orb": (194, 209)}
COLOURS = {0: "white", 1: "red", 3: "purple", 4: "magenta", 5: "blue", 7: "cyan",
           9: "green", 11: "lime", 13: "yellow", 14: "orange"}


def objects(sheet):
    for shape, (y0, y1) in SHAPES.items():
        for col, cname in COLOURS.items():
            img = tight(sheet, (10 + 16 * col, y0, 16, y1 - y0 + 1))
            if img:
                save(img, "shots", f"{shape}_{cname}")
    items = {"power_small": (271, 226, 12, 12), "point_small": (287, 226, 12, 12),
             "bomb_small": (302, 225, 14, 14), "power_big": (317, 224, 16, 16),
             "point_big": (334, 225, 14, 14), "full": (365, 224, 16, 16)}
    for name, rect in items.items():
        img = tight(sheet, rect)
        if img:
            save(img, "items", name)
    # HUD stars: the row of eight glowing stars (grey, red, magenta, purple,
    # blue, cyan, green, yellow), 32px apart.
    for name, col in {"grey": 0, "red": 1, "green": 5}.items():
        save(sheet.subsurface((8 + 32 * col, 276, 32, 29)).copy(), "hud", f"star_{name}")
    for name, rect in {"seal_big": (398, 20, 130, 130)}.items():
        save(tight(sheet, rect), "chars", name)


def main():
    pygame.init()
    pygame.display.set_mode((1, 1))
    players(load("players"))
    cells = faces_save(load("faces"))
    backdrops(load("tiles"), load("spell"))
    objects(load("objects"))
    return cells


if __name__ == "__main__":
    main()
