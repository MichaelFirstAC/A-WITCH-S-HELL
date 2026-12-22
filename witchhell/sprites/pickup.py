import random

import pygame

from .. import assets
from ..settings import PLAY_H

POINT_SMALL, POINT_BIG, LIFE, BOMB, POWER_SMALL, POWER_BIG = range(6)
# Icons from the Objects sheet (assets/images/items)
ICONS = {POINT_SMALL: "point_small", POINT_BIG: "point_big", LIFE: "full", BOMB: "bomb_small",
         POWER_SMALL: "power_small", POWER_BIG: "power_big"}


class Pickup(pygame.sprite.Sprite):
    """Item dropped by enemies: points (0, 1), extra life (2), extra bomb (3),
    power (4 small, 5 big).

    It bursts out in a random direction, then slows its sideways drift and
    settles into a gentle fall."""

    SETTLE_EVERY = 5

    def __init__(self, center, kind):
        super().__init__()
        self.kind = kind
        self.image = assets.image(f"items/{ICONS[kind]}")
        self.rect = self.image.get_rect(center=center)
        self._dx = random.randrange(-3, 4)
        self._dy = random.randrange(-2, 3)
        self._timer = self.SETTLE_EVERY

    def update(self):
        if self._timer == 0:
            if self._dx:
                self._dx -= 1 if self._dx > 0 else -1
            if self._dy < 3:
                self._dy += 1
            elif self._dy > 3:
                self._dy -= 1
            self._timer = self.SETTLE_EVERY
        else:
            self._timer -= 1
        self.rect.move_ip(self._dx, self._dy)
        if self.rect.top >= PLAY_H:
            self.kill()
