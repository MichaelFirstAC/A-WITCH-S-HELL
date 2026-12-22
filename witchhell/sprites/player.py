import pygame

from .. import assets
from ..animation import Animation
from ..characters import REIMU
from ..settings import (HITBOX_SHRINK, PLAYER_INVINCIBLE_FRAMES, PLAYER_RESPAWN_LOCK_FRAMES,
                        PLAYER_RESPAWN_RISE, PLAYER_SCALE, PLAY_H, PLAY_W)
from .bullet import Bullet

DIAGONAL = 2 ** 0.5 / 2


class Player(pygame.sprite.Sprite):
    """The witch. Owns movement, firing cooldown and respawn invincibility.

    The game scene feeds it input with ``set_input`` / ``set_focus`` /
    ``set_firing``; it never reads the keyboard itself."""

    def __init__(self, character=REIMU):
        super().__init__()
        self.character = character
        self.speed = character.speed
        self.slowdown = character.slowdown
        key = character.key
        self._idle = assets.frames(f"chars/{key}_0_", 8, scale=PLAYER_SCALE)
        self._bank_left = assets.frames(f"chars/{key}_1_", 8, scale=PLAYER_SCALE)
        self._bank_right = assets.frames(f"chars/{key}_2_", 8, scale=PLAYER_SCALE)
        self.anim = Animation(self._idle, ticks_per_frame=3)
        self.image = self.anim.image
        self.rect = self.image.get_rect()
        self._blank = pygame.Surface(self.rect.size, pygame.SRCALPHA)

        self.direction = pygame.Vector2()
        self.focused = False
        self.firing = False
        self.invincible = 0
        self._lock = 0
        self._cooldown = 0
        self.respawn()

    # -- state ------------------------------------------------------------
    def respawn(self):
        """Drop below the screen and rise back up, briefly untouchable."""
        self.rect.center = (PLAY_W // 2, PLAY_H + 4 * self.rect.height)
        self.invincible = PLAYER_INVINCIBLE_FRAMES
        self._lock = PLAYER_RESPAWN_LOCK_FRAMES
        self.firing = False
        self.focused = False

    @property
    def locked(self):
        """True while rising from below; input is ignored. (Tracked on its
        own: a bomb's long invincibility must not count as a respawn.)"""
        return self._lock > 0

    @property
    def vulnerable(self):
        return self.invincible <= 0

    @property
    def center(self):
        return self.rect.center

    def make_invincible(self, frames):
        self.invincible = max(self.invincible, frames)

    # -- input ------------------------------------------------------------
    def set_input(self, dx, dy):
        self.direction.update(dx, dy)

    def set_focus(self, focused):
        if not self.locked:
            self.focused = focused

    def set_firing(self, firing):
        self.firing = firing and not self.locked

    # -- shooting ---------------------------------------------------------
    def try_shoot(self, level=1):
        """Return a list of new bullets if the player may fire this frame.
        ``level`` is the current power level (0-4)."""
        if not self.firing or self._cooldown or self.locked:
            return []
        self._cooldown = self.character.cooldown[1 if self.focused else 0]
        cx, cy = self.rect.center
        return [Bullet((cx + s.dx, cy - 8), s.angle, s.speed, s.style, s.scale,
                       damage=s.damage, pierce=s.pierce, homing=s.homing)
                for s in self.character.volley(level, self.focused)]

    # -- per-frame --------------------------------------------------------
    def update(self):
        if self.locked:
            self.rect.centery -= PLAYER_RESPAWN_RISE
            self._lock -= 1
        else:
            speed = self.speed
            if self.focused:
                speed /= self.slowdown
            if self.direction.x and self.direction.y:
                speed *= DIAGONAL
            self.rect.centerx += round(self.direction.x * speed)
            self.rect.centery += round(self.direction.y * speed)
            self.rect.clamp_ip(pygame.Rect(0, 0, PLAY_W, PLAY_H))

        if self.direction.x < 0 and not self.locked:
            self.anim.switch(self._bank_left)
        elif self.direction.x > 0 and not self.locked:
            self.anim.switch(self._bank_right)
        else:
            self.anim.switch(self._idle)
        self.image = self.anim.tick()

        if self.invincible > 0:
            self.invincible -= 1
            if 2 < self.invincible % 15 <= 6:      # flicker while invincible
                self.image = self._blank

        if self._cooldown:
            self._cooldown -= 1


class Hitbox(pygame.sprite.Sprite):
    """The tiny visible dot shown while focusing; also the real hit area."""

    def __init__(self, player):
        super().__init__()
        self.player = player
        self.image = assets.scaled_image("chars/hitbox", PLAYER_SCALE)
        self.rect = self.image.get_rect(center=player.center)

    @property
    def hit_rect(self):
        return self.rect.inflate(HITBOX_SHRINK, HITBOX_SHRINK)

    @property
    def visible(self):
        return self.player.focused and self.rect.top <= PLAY_H

    def update(self):
        self.rect.center = self.player.center
