import math
import random

import pygame

from .. import assets
from ..animation import Animation
from ..geometry import angle_between
from ..settings import ENEMY_HP_FACTOR, PLAY_H, PLAY_W
from .bullet import Bullet


class Enemy(pygame.sprite.Sprite):
    """Base class: movement, animation and the down/active firing cycle.

    Subclasses only describe their stats (class attributes) and implement
    ``fire`` to produce a bullet pattern.

    Firing cycle: the enemy waits ``DOWN_FRAMES``, then is "active" for about
    ``ACTIVE_FRAMES`` during which it fires every ``COOL_RATE`` frames.
    """

    TYPE = 0
    SPRITE = ""             # e.g. "hat_blue" -> assets/images/enemies/hat_blue_NN.png
    SCALE = 1               # sprite scale (nearest-neighbour)
    HIT_SCALE = 0.6         # hit area as a fraction of the sprite rect
    BULLET_SCALE = 0.7      # enemy bullets are drawn smaller than the 16px originals
    BANKING = True          # has sideways-lean frames (sunflower fairy doesn't)
    IDLE_FRAMES = range(0, 5)
    BANK_FRAMES = range(8, 12)
    HP = 1
    DOWN_FRAMES = 0
    ACTIVE_FRAMES = 0
    COOL_RATE = 1
    BULLET_SPEED = 3.6
    ENHANCED = False         # "enhanced" fairies (types 1-3) drop more and can drop life/bomb

    def __init__(self, bounds=(PLAY_W, PLAY_H)):
        super().__init__()
        self.bounds = bounds
        self.hp = round(self.HP * ENEMY_HP_FACTOR)

        prefix = f"enemies/{self.SPRITE}_"
        self._idle = assets.sequence(prefix, self.IDLE_FRAMES, scale=self.SCALE)
        if self.BANKING:
            self._turn_right = assets.sequence(prefix, self.BANK_FRAMES, scale=self.SCALE)
            self._turn_left = assets.sequence(prefix, self.BANK_FRAMES, mirror=True,
                                              scale=self.SCALE)
        else:
            self._turn_right = self._turn_left = self._idle
        self.anim = Animation(self._idle, ticks_per_frame=3)
        self.image = self.anim.image
        self.rect = self.image.get_rect()

        self.locked = False                 # bosses can't fire while flying in
        self._cooldown = self.COOL_RATE
        self._down = self.DOWN_FRAMES
        self._active = self.ACTIVE_FRAMES
        self._target_y = bounds[1] + self.rect.height
        self.vel = pygame.Vector2()
        self._spawn()
        self.pos = pygame.Vector2(self.rect.center)

    # -- setup ------------------------------------------------------------
    def _spawn(self):
        w, h = self.rect.size
        x = random.randrange(w, self.bounds[0] - 1 - w)
        self.rect.center = (x, -h)
        if self.ENHANCED:
            # Fly in to a random grid point at speed 5, then start shooting.
            tx = random.randrange(100, self.bounds[0] - w, 100)
            ty = random.randrange(100, self.bounds[1] - 229, 50)
            angle = math.radians(angle_between(self.rect.center, (tx, ty)))
            self.vel.update(math.cos(angle) * 5, -math.sin(angle) * 5)
            self._target_y = ty
            self.locked = True
        else:
            # Common fairies drift diagonally down the screen.
            self.vel.update(-1 if x > self.bounds[0] / 2 else 1, 2)

    # -- queries ----------------------------------------------------------
    @property
    def center(self):
        return self.rect.center

    @property
    def hit_rect(self):
        """Collision area: tighter than the sprite so empty corners don't count."""
        w, h = self.rect.size
        return self.rect.inflate(-round(w * (1 - self.HIT_SCALE)),
                                 -round(h * (1 - self.HIT_SCALE)))

    @property
    def can_fire(self):
        return not self._cooldown and not self._down and not self.locked

    def take_damage(self, amount):
        self.hp -= amount
        return self.hp <= 0

    # -- behaviour --------------------------------------------------------
    def shoot(self, target):
        """Fire the pattern at ``target`` (an (x, y) point) and reset cooldown."""
        self._cooldown = self.COOL_RATE
        return self.fire(target)

    def fire(self, target):
        raise NotImplementedError

    def _bullet(self, angle):
        return Bullet(self.rect.center, angle, self.BULLET_SPEED, self.TYPE + 1,
                      self.BULLET_SCALE)

    def _on_cycle_reset(self):
        pass

    def update(self):
        if self.rect.top > self.bounds[1]:
            self.kill()
            return

        # Animation: bosses use banking frames while flying sideways.
        if self.locked and self.vel.x > 0.5:
            self.anim.switch(self._turn_right)
        elif self.locked and self.vel.x < -0.5:
            self.anim.switch(self._turn_left)
        else:
            self.anim.switch(self._idle)
        self.image = self.anim.tick()

        # Firing cycle timers.
        if self._cooldown and not self.locked:
            self._cooldown -= 1
        if self._active == 0 == self._down:
            self._down, self._active = self.DOWN_FRAMES, self.ACTIVE_FRAMES
            self._on_cycle_reset()
        if self._down and not self.locked:
            self._down -= 1
        if self._active and not self._down:
            self._active -= 1

        # Bounce off the side walls.
        if self.rect.left <= 0 and self.vel.x < 0:
            self.vel.x = abs(self.vel.x)
        elif self.rect.right >= self.bounds[0] and self.vel.x > 0:
            self.vel.x = -self.vel.x

        self.pos.x += self.vel.x
        if self.pos.y < self._target_y:
            self.pos.y += self.vel.y
        else:
            self.vel.update(0, 0)           # arrived: hover and start firing
            self.locked = False
        self.rect.center = (round(self.pos.x), round(self.pos.y))


class AimedFairy(Enemy):
    """Type 1 boss: one aimed shot with a lot of scatter, rapid fire."""
    TYPE, HP, DOWN_FRAMES, ACTIVE_FRAMES, COOL_RATE = 1, 35, 50, 45, 5
    ENHANCED = True
    SPRITE = "hat_blue"

    def fire(self, target):
        aim = angle_between(self.center, target) + random.randrange(-10, 26, 2)
        return [self._bullet(aim), self._bullet(aim + 14)]


class SpreadFairy(Enemy):
    """Type 2 boss: five-way fan aimed once per burst."""
    TYPE, HP, DOWN_FRAMES, ACTIVE_FRAMES, COOL_RATE = 2, 40, 40, 30, 12
    ENHANCED = True
    SPRITE = "hat_red"
    OFFSETS = (-75, -50, -25, 0, 25, 50, 75)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._aim = None

    def fire(self, target):
        if self._aim is None:               # lock on at the start of a burst
            self._aim = angle_between(self.center, target) + random.randrange(-2, 12, 2)
        return [self._bullet(self._aim + off) for off in self.OFFSETS]

    def _on_cycle_reset(self):
        self._aim = None


class SpiralFairy(Enemy):
    """Type 3 boss: four-armed pinwheel that sweeps back and forth."""
    TYPE, HP, DOWN_FRAMES, ACTIVE_FRAMES, COOL_RATE = 3, 45, 30, 14, 5
    ENHANCED = True
    SPRITE = "sunflower"
    SCALE = 0.75
    BULLET_SCALE = 0.6      # its native bullets are the biggest, so shrink the most
    HIT_SCALE = 0.55
    BANKING = False
    IDLE_FRAMES = range(0, 8)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._angle = 0
        self._sweep = 6

    def fire(self, target):
        factor = random.choice((1, 3))
        if self._angle < 0 and self._sweep < 0:
            self._sweep = 9 * factor
        elif self._angle > 180 and self._sweep > 0:
            self._sweep = -9 * factor
        self._angle += self._sweep
        return [self._bullet(self._angle + arm) for arm in (0, 60, 120, 180, 240, 300)]


class ScatterFairy(Enemy):
    """Type 4 common: single wildly inaccurate shots."""
    TYPE, HP, DOWN_FRAMES, ACTIVE_FRAMES, COOL_RATE = 4, 10, 50, 15, 3
    BULLET_SPEED = 2.5
    SPRITE = "fairy_blue"
    BULLET_SCALE = 0.6

    def fire(self, target):
        aim = angle_between(self.center, target)
        return [self._bullet(aim + random.randrange(-16, 30)) for _ in range(2)]


class RingFairy(Enemy):
    """Type 5 common: six-way ring at a random rotation."""
    TYPE, HP, DOWN_FRAMES, ACTIVE_FRAMES, COOL_RATE = 5, 15, 40, 30, 12
    BULLET_SPEED = 2.5
    SPRITE = "fairy_green"
    BULLET_SCALE = 0.6

    def fire(self, target):
        start = random.randrange(0, 360, 15)
        return [self._bullet(start + arm) for arm in range(0, 360, 40)]


class OrbFairy(Enemy):
    """Type 6 common: a spinning yin-yang orb that drifts down and sprays a
    slow rotating eight-way ring. Tougher than the fairies, slower to shoot."""
    TYPE, HP, DOWN_FRAMES, ACTIVE_FRAMES, COOL_RATE = 6, 22, 55, 24, 8
    BULLET_SPEED = 2.4
    BULLET_SCALE = 0.6
    HIT_SCALE = 0.75
    BANKING = False
    IDLE_FRAMES = range(8)
    SPRITE = "orb_a"

    def __init__(self, *args, **kwargs):
        self.SPRITE = "orb_" + random.choice("abcd")
        super().__init__(*args, **kwargs)
        self._turn = random.randrange(0, 45)

    def fire(self, target):
        self._turn += 14
        return [self._bullet(self._turn + arm) for arm in range(0, 360, 45)]


ENEMY_TYPES = {cls.TYPE: cls for cls in
               (AimedFairy, SpreadFairy, SpiralFairy, ScatterFairy, RingFairy, OrbFairy)}
ENHANCED_TYPES = frozenset(t for t, cls in ENEMY_TYPES.items() if cls.ENHANCED)


def make_enemy(enemy_type):
    return ENEMY_TYPES[enemy_type]()
