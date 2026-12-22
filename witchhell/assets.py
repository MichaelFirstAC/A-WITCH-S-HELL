"""Cached asset loading.

The original game called ``pygame.image.load`` every time a bullet or an
explosion was created (and reloaded the score panel every frame). Everything
now goes through this cache, so each file is read from disk exactly once.
"""

from functools import lru_cache

import pygame

from .settings import ASSETS

_FONT_FILE = ASSETS / "fonts" / "Pixeltype.ttf"


@lru_cache(maxsize=None)
def image(name):
    """Load ``assets/images/<name>.png`` (converted for fast blitting)."""
    return pygame.image.load(str(ASSETS / "images" / f"{name}.png")).convert_alpha()


@lru_cache(maxsize=None)
def opaque_image(name):
    return pygame.image.load(str(ASSETS / "images" / f"{name}.png")).convert()


# Enemy bullet styles -> glowing bullets sliced from the ripped sheet
# (assets/images/bullets/round<N>_<colour>.png). Style 0/1 are the player's.
BULLET_SPRITES = {2: "round0_blue", 3: "round3_red", 4: "round0_green",
                  5: "round0_yellow", 6: "round5_blue", 7: "round1_red"}


# Shapes whose sprite points "up" (or right) and so must turn to face their
# heading. name token -> the sprite's own heading in degrees (CCW from +x).
FACING = {"rice": 90, "knife": 90, "capsule": 90, "chars/reimu_card": 0,
          "chars/reimu_needle": 0, "chars/marisa_star": 0, "chars/marisa_bolt": 0}


def bullet_name(style):
    """Image name for a bullet style: an int (the glowing sheet bullets), a
    ``"shape_colour"`` string (assets/images/shots) or a ``"chars/..."`` path."""
    if isinstance(style, str):
        return style if "/" in style else f"shots/{style}"
    return f"bullets/{BULLET_SPRITES[style]}" if style in BULLET_SPRITES else f"bullet{style}"


def bullet_facing(style):
    if not isinstance(style, str):
        return None
    return FACING.get(style) if "/" in style else FACING.get(style.split("_")[0])


@lru_cache(maxsize=None)
def _bullet_sprite(name, scale, turn):
    img = image(name)
    if scale != 1:
        size = (max(1, round(img.get_width() * scale)), max(1, round(img.get_height() * scale)))
        img = pygame.transform.smoothscale(img, size)
    return pygame.transform.rotate(img, turn) if turn else img


def bullet_image(style, scale=1, angle=None):
    """Sprite for a bullet. ``angle`` (its heading) matters only for shapes
    that have a direction; it is rounded to 6 degrees so the cache stays small."""
    base = bullet_facing(style)
    turn = 0 if (base is None or angle is None) else round((angle - base) / 6) * 6 % 360
    return _bullet_sprite(bullet_name(style), scale, turn)


def scaled_image(name, scale=1):
    return _sprite(name, False, scale)


@lru_cache(maxsize=None)
def flipped(name):
    return pygame.transform.flip(image(name), True, False)


@lru_cache(maxsize=None)
def _sprite(name, mirror, scale):
    img = flipped(name) if mirror else image(name)
    if scale != 1:
        size = (round(img.get_width() * scale), round(img.get_height() * scale))
        # Shrinking round/glowy art looks better smoothed; enlarging pixel art
        # stays crisp.
        img = (pygame.transform.smoothscale if scale < 1 else pygame.transform.scale)(img, size)
    return img


def sequence(prefix, indices, mirror=False, scale=1):
    """Frames named ``prefix00, prefix01, ...`` (two-digit index), optionally
    mirrored and/or scaled. Used for the sliced enemy sheets."""
    return tuple(_sprite(f"{prefix}{i:02d}", mirror, scale) for i in indices)


def frames(prefix, count, mirror=False, scale=1):
    """Return a tuple of ``prefix0 .. prefix{count-1}`` surfaces."""
    return tuple(_sprite(f"{prefix}{i}", mirror, scale) for i in range(count))


class _Face:
    """pygame.font.Font look-alike backed by the bitmap font, so every
    ``assets.font(size).render(text, aa, colour)`` call picks up the Touhou 10
    lettering. Sizes of 32+ are drawn double."""

    def __init__(self, scale):
        self.scale = scale

    def render(self, text, antialias=True, colour=(255, 255, 255), background=None):
        return bitmap_font().render(text, self.scale, tuple(colour)[:3])

    def size(self, text):
        return bitmap_font().size(text, self.scale)

    def get_height(self):
        return 14 * self.scale


@lru_cache(maxsize=None)
def font(size=40):
    return _Face(2 if size >= 32 else 1)


@lru_cache(maxsize=None)
def _sound(name):
    return pygame.mixer.Sound(str(ASSETS / "sounds" / f"{name}.ogg"))


def sound(name, volume=0.3):
    snd = _sound(name)
    snd.set_volume(volume)
    return snd


def play_music(filename, volume, loops=-1):
    pygame.mixer.music.load(str(ASSETS / "sounds" / filename))
    pygame.mixer.music.set_volume(volume)
    pygame.mixer.music.play(loops)


class BitmapFont:
    """The outlined Touhou 10 font (cut by tools/build_font.py). Proportional,
    white with a dark outline, so it can be tinted with ``colour``."""

    SPACE = 6
    GAP = 1

    def __init__(self):
        self._cache = {}

    @staticmethod
    @lru_cache(maxsize=None)
    def _glyph(ch):
        try:
            return image(f"font/g{ord(ch)}")
        except (FileNotFoundError, pygame.error):
            return None

    def size(self, text, scale=1):
        width = sum((g.get_width() if (g := self._glyph(ch)) else self.SPACE) + self.GAP
                    for ch in text)
        return max(0, width - self.GAP) * scale, 14 * scale

    def render(self, text, scale=1, colour=None):
        key = (text, scale, colour)
        if key not in self._cache:
            w, h = self.size(text, 1)
            surf = pygame.Surface((max(1, w), h), pygame.SRCALPHA)
            x = 0
            for ch in text:
                g = self._glyph(ch)
                if g:
                    surf.blit(g, (x, 0))
                    x += g.get_width() + self.GAP
                else:
                    x += self.SPACE + self.GAP
            if colour:
                surf.fill((*colour, 255), special_flags=pygame.BLEND_RGBA_MULT)
            if scale != 1:
                # the sheet's glyphs are anti-aliased; enlarged, that reads as blur.
                # Snap partial alpha to on/off first so the big letters stay crisp.
                solid = pygame.mask.from_surface(surf, 110).to_surface(
                    setcolor=(255, 255, 255, 255), unsetcolor=(0, 0, 0, 0))
                surf.blit(solid, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
                surf = pygame.transform.scale(surf, (surf.get_width() * scale, h * scale))
            self._cache[key] = surf
        return self._cache[key]


@lru_cache(maxsize=None)
def bitmap_font():
    return BitmapFont()
