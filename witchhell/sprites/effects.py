import math
import random

import pygame

from .. import assets
from ..animation import Animation
from ..settings import (BOMB_GROWTH, BOMB_MAX_RADIUS, BOMB_START_RADIUS,
                        PLAY_H, PLAY_W, WHITE)


class Explosion(pygame.sprite.Sprite):
    """One-shot animation. ``DEATH`` for kills, ``BURST`` for bullet impacts."""

    DEATH = ("death", 4)
    BURST = ("burst", 3)

    def __init__(self, center, kind=DEATH, scale=1):
        super().__init__()
        prefix, count = kind
        self.anim = Animation(assets.frames(prefix, count, scale=scale),
                              ticks_per_frame=2, loop=False)
        self.image = self.anim.image
        self.rect = self.image.get_rect(center=center)

    def update(self):
        self.image = self.anim.tick()
        if self.anim.finished:
            self.kill()


class Bomb:
    """Expanding ring that deletes enemy bullets it sweeps over.

    The original redrew a (up to 1400x1400) surface every frame and
    approximated the ring with rectangles. This is a plain circle test and a
    single clipped ``draw.circle`` call."""

    def __init__(self, center):
        self.center = pygame.Vector2(center)
        self.radius = BOMB_START_RADIUS
        self.width = 3
        self.alive = True

    def update(self):
        self.radius += BOMB_GROWTH
        self.width += 1
        if self.radius >= BOMB_MAX_RADIUS:
            self.alive = False

    def hits(self, rect):
        return self.center.distance_squared_to(rect.center) <= self.radius ** 2

    def draw(self, surface):
        pygame.draw.circle(surface, WHITE, self.center, self.radius,
                           min(self.width, self.radius))
        # Three spinning yin-yang orbs ride the edge of the ring.
        orbs = [assets.scaled_image(f"chars/orb_{c}", 2.2) for c in ("blue", "red", "purple")]
        for i, orb in enumerate(orbs):
            a = math.radians(self.radius * 1.4 + i * 120)
            pos = (self.center.x + math.cos(a) * self.radius,
                   self.center.y + math.sin(a) * self.radius)
            surface.blit(orb, orb.get_rect(center=pos))


class BeamBomb:
    """A wide beam straight up from the player that wipes bullets for a short
    time. It follows the player sideways and, like every bomb, hurts nothing."""

    WIDTH = 150
    FRAMES = 55

    def __init__(self, player):
        self.player = player
        self.center = pygame.Vector2(player.rect.center)
        self.age = 0
        self.alive = True
        strip = assets.image("chars/marisa_beam")          # 256x16, a horizontal beam
        self._beam = pygame.transform.rotate(pygame.transform.scale(strip, (256, self.WIDTH)), 90)

    def update(self):
        self.age += 1
        self.center.update(self.player.rect.center)
        if self.age >= self.FRAMES:
            self.alive = False

    def hits(self, rect):
        return abs(rect.centerx - self.center.x) <= self.WIDTH / 2 + rect.width / 2 \
            and rect.centery <= self.center.y

    def draw(self, surface):
        length = int(self.center.y)
        if length <= 0:
            return
        x = int(self.center.x - self.WIDTH / 2)
        fade = min(1.0, (self.FRAMES - self.age) / 12)
        beam = self._beam
        clip = surface.get_clip()
        surface.set_clip(pygame.Rect(0, 0, PLAY_W, length))
        beam.set_alpha(round(235 * fade))
        offset = (self.age * 40) % beam.get_height()
        y = length - beam.get_height() + offset
        while y > -beam.get_height():
            surface.blit(beam, (x, y))
            y -= beam.get_height()
        surface.set_clip(clip)


class Cloud(pygame.sprite.Sprite):
    """Background decoration drifting down the screen."""

    def __init__(self):
        super().__init__()
        self._randomise()
        self.rect.center = (PLAY_W // 2, random.randrange(-200, -39, 2))

    def _randomise(self):
        self.image = assets.image(f"cloud{random.randrange(3)}")
        self.rect = self.image.get_rect()
        self._dx = random.choice((-1, 1))
        self._dy = random.randrange(2, 5)

    def update(self):
        self.rect.move_ip(self._dx, self._dy)
        if self.rect.top > PLAY_H:
            self._randomise()
            self.rect.center = (PLAY_W // 2, random.randrange(-200, -39, 2))


class Background:
    """Endlessly scrolling backdrop (the image tiles every 440px)."""

    LOOP = 440

    def __init__(self):
        self._image = assets.opaque_image("background")
        self._y = -self.LOOP

    def update(self):
        self._y += 1
        if self._y >= 0:
            self._y = -self.LOOP

    def draw(self, surface):
        surface.blit(self._image, (0, self._y))


# stage key -> (base texture, scroll speed, overlay texture, overlay speed, overlay alpha)
STAGE_ART = {
    "stage1": ("s1_base", 1.0, "s1_fg", 1.8, 70),
    "stage2": ("s2_base", 1.1, "s2_fg", 2.4, 120),
    "stage3": ("s3_base", 1.2, "s3_fg", 2.0, 60),
    "stage4": ("s4_base", 1.6, "s4_fg", 3.0, 80),
    "stage5": ("s5_base", 1.0, "s5_fg", 1.8, 70),
    "stage6": ("s6_base", 0.0, "s6_fg", 1.4, 60),     # a still lakeside scene
    "extra": ("extra_base", 1.2, "extra_fg", 2.4, 70),
}
# boss sprite key -> which spell card backdrop it uses
SPELL_ART = {"shizuha": "s1", "minoriko": "s1", "hina": "s2", "nitori": "s3",
             "momiji": "s4", "aya": "s4", "sanae": "s5", "kanako": "s6", "suwako": "extra"}


def _flatten(img):
    """Fill a texture's transparent edges with its own average colour so
    tiling it doesn't leave black blobs."""
    small = pygame.transform.smoothscale(img, (16, 16))
    px = [small.get_at((x, y)) for x in range(16) for y in range(16)]
    solid = [p for p in px if p.a > 200] or px
    avg = tuple(sum(p[i] for p in solid) // len(solid) for i in range(3))
    flat = pygame.Surface(img.get_size(), pygame.SRCALPHA)
    flat.fill((*avg, 255))
    flat.blit(img, (0, 0))
    return flat


def _cover(img, width=PLAY_W, mirror=False, darken=0):
    """Scale ``img`` to ``width``; ``mirror`` stacks it with its flipped copy so
    scrolling loops without a seam. ``darken`` (0-255) dims it so bullets pop."""
    scale = width / img.get_width()
    img = pygame.transform.smoothscale(img, (width, round(img.get_height() * scale)))
    if mirror:
        both = pygame.Surface((width, img.get_height() * 2), pygame.SRCALPHA)
        both.blit(img, (0, 0))
        both.blit(pygame.transform.flip(img, False, True), (0, img.get_height()))
        img = both
    if darken:
        shade = 255 - darken
        img.fill((shade, shade, shade, 255), special_flags=pygame.BLEND_RGBA_MULT)
    return img


class StageBackground:
    """Scrolling stage texture with a faster, translucent overlay on top. The
    textures come from the Stage Tilesets sheet and are pre-dimmed once."""

    def __init__(self, stage_key):
        base, self._base_speed, fg, self._fg_speed, alpha = STAGE_ART.get(stage_key, STAGE_ART["stage1"])
        self._static = self._base_speed == 0
        if self._static:       # one picture, not a tile: fill the field and stay put
            art = assets.image(f"stagebg/{base}")
            scale = PLAY_H / art.get_height()
            art = pygame.transform.smoothscale(
                art, (round(art.get_width() * scale), PLAY_H))
            self._base = art.subsurface(((art.get_width() - PLAY_W) // 2, 0,
                                         PLAY_W, PLAY_H)).copy().convert()
            self._base.fill((145, 145, 145), special_flags=pygame.BLEND_RGB_MULT)
        else:
            self._base = _cover(_flatten(assets.image(f"stagebg/{base}")), mirror=True,
                                darken=110).convert()
        self._fg = _cover(assets.image(f"stagebg/{fg}"), mirror=True, darken=40)
        self._fg.set_alpha(alpha)
        self._base_y = 0.0
        self._fg_y = 0.0

    def update(self):
        self._base_y = (self._base_y + self._base_speed) % self._base.get_height()
        self._fg_y = (self._fg_y + self._fg_speed) % self._fg.get_height()

    @staticmethod
    def _tile(surface, image, y):
        y = -int(y)
        while y < PLAY_H:
            surface.blit(image, (0, y))
            y += image.get_height()

    def draw(self, surface):
        if self._static:
            surface.blit(self._base, (0, 0))
        else:
            self._tile(surface, self._base, self._base_y)
        self._tile(surface, self._fg, self._fg_y)


class SpellBackdrop:
    """Fades a boss's spell card artwork in behind the bullets for the length
    of a spell, with the matching small texture drifting across it."""

    def __init__(self):
        self._art = {}
        self._current = None
        self._alpha = 0.0
        self._t = 0

    def _load(self, art):
        if art not in self._art:
            big = _cover(assets.image(f"spellbg/{art}_big"), darken=95)
            if big.get_height() < PLAY_H:                    # stretch to cover the field
                big = pygame.transform.smoothscale(big, (PLAY_W, PLAY_H))
            small = _cover(assets.image(f"spellbg/{art}_small"), mirror=True, darken=60)
            small.set_alpha(70)
            self._art[art] = (big.convert(), small)
        return self._art[art]

    def update(self, art):
        """``art`` is the id for the spell now running, or None between spells."""
        if art:
            self._current = art
        self._alpha = min(235.0, self._alpha + 14) if art else max(0.0, self._alpha - 20)
        self._t += 1

    def draw(self, surface):
        if not self._current or self._alpha <= 0:
            return
        big, small = self._load(self._current)
        big.set_alpha(round(self._alpha))
        surface.blit(big, (0, 0))
        small.set_alpha(round(self._alpha * 0.3))
        y = -int(self._t * 1.6) % small.get_height()
        for oy in (y - small.get_height(), y):
            surface.blit(small, (0, oy))
