import math

import pygame

from .. import assets
from ..settings import GRAZE_COOLDOWN, PLAY_H, PLAY_W, PLAYER_BULLET_DAMAGE


class Bullet(pygame.sprite.Sprite):
    """A projectile travelling in a straight line.

    ``angle`` is in degrees, counter-clockwise from +x (90 = straight up).
    Position is tracked as floats so slow bullets don't drift from integer
    truncation.
    """

    def __init__(self, origin, angle, speed, style, scale=1, accel=0.0,
                 max_speed=None, turn=0.0, damage=PLAYER_BULLET_DAMAGE, pierce=0,
                 homing=0.0):
        super().__init__()
        self.style, self.scale = style, scale
        self.damage = damage                # only matters for the player's shots
        self.pierce = pierce                # extra targets it can pass through
        self.homing = homing                # degrees per frame it may steer
        self.hit_ids = set()                # targets a piercing shot already hit
        self.speed = speed
        self.accel = accel                  # speed change per frame
        self.max_speed = max_speed if max_speed is not None else speed
        self.turn = turn                    # degrees per frame, + = clockwise
        self.image = assets.bullet_image(style, scale, angle)
        self._facing = assets.bullet_facing(style) is not None
        self.rect = self.image.get_rect(center=origin)
        rad = math.radians(angle)
        self.pos = pygame.Vector2(self.rect.center)
        self.vel = pygame.Vector2(math.cos(rad), -math.sin(rad)) * speed
        self._curved = bool(accel or turn)
        # Sheet bullets carry a soft glow; only the bright core should hurt.
        if isinstance(style, str):
            # sheet shapes: trim the soft glow; player shots: a tight core
            frac = 0.25 if style.startswith("chars/") else 0.3
            self._inset = -round(min(self.rect.size) * frac)
        else:
            self._inset = -round(self.rect.width * 0.4) if style in assets.BULLET_SPRITES else 0
        self._graze_timer = 0

    @property
    def hit_rect(self):
        return self.rect.inflate(self._inset, self._inset)

    @property
    def grazed(self):
        return self._graze_timer > 0

    def mark_grazed(self):
        self._graze_timer = GRAZE_COOLDOWN

    def update(self):
        if self._curved:
            if self.turn:
                self.vel.rotate_ip(self.turn)
            if self.accel and self.speed != self.max_speed:
                step = self.accel
                self.speed = (min(self.max_speed, self.speed + step) if step > 0
                              else max(self.max_speed, self.speed + step))
                self.vel.scale_to_length(self.speed)
        self.pos += self.vel
        if self._facing and (self._curved or self.homing):
            heading = math.degrees(math.atan2(-self.vel.y, self.vel.x))
            self.image = assets.bullet_image(self.style, self.scale, heading)
            self.rect = self.image.get_rect(center=self.rect.center)
        self.rect.center = (round(self.pos.x), round(self.pos.y))
        if self._graze_timer:
            self._graze_timer -= 1
        if (self.rect.bottom <= 0 or self.rect.top >= PLAY_H
                or self.rect.right <= 0 or self.rect.left >= PLAY_W):
            self.kill()
