"""Reusable bullet patterns for boss phases.

A pattern is stateless: ``fire(ctx)`` looks at the frame counter ``ctx.t``
(frames since the phase began) and returns the bullets due on that frame, so
the same pattern object can be shared and tuned from data. Boss phases are
just lists of these.
"""

import math
import random
from types import SimpleNamespace

from .geometry import angle_between
from .settings import BOSS_BULLET_SCALE, SHOT_SCALE, PATTERN_DENSITY, PLAY_H, PLAY_W
from .sprites.bullet import Bullet


def dense(n):
    """Scale a per-volley bullet count by the global density knob."""
    return n if n <= 1 else max(2, round(n * PATTERN_DENSITY))


def make_ctx(origin, target, t):
    return SimpleNamespace(origin=origin, target=target, t=t)


class Pattern:
    """Base class. Subclasses implement ``shots`` -> [(origin, angle, speed)]."""

    def __init__(self, every=30, start=0, until=None, style=2, speed=3.0,
                 scale=BOSS_BULLET_SCALE, accel=0.0, max_speed=None, turn=0.0):
        self.every, self.start, self.until = every, start, until
        self.style, self.speed, self.scale = style, speed, scale
        if isinstance(style, str) and scale == BOSS_BULLET_SCALE:
            self.scale = SHOT_SCALE         # the Objects-sheet shots are drawn small
        self.accel, self.max_speed, self.turn = accel, max_speed, turn

    def due(self, t):
        if t < self.start or (self.until is not None and t >= self.until):
            return False
        return (t - self.start) % self.every == 0

    def shots(self, ctx, k):
        raise NotImplementedError

    def fire(self, ctx):
        if not self.due(ctx.t):
            return []
        k = (ctx.t - self.start) // self.every
        return [Bullet(origin, angle, speed, self.style, self.scale, self.accel,
                       self.max_speed, self.turn)
                for origin, angle, speed in self.shots(ctx, k)]


class Aimed(Pattern):
    """``n`` bullets fanned over ``spread`` degrees, centred on the player."""

    def __init__(self, n=1, spread=0, jitter=0, **kw):
        super().__init__(**kw)
        self.n, self.spread, self.jitter = dense(n), spread, jitter

    def shots(self, ctx, k):
        base = angle_between(ctx.origin, ctx.target)
        base += random.uniform(-self.jitter, self.jitter)
        if self.n == 1:
            return [(ctx.origin, base, self.speed)]
        step = self.spread / (self.n - 1)
        return [(ctx.origin, base - self.spread / 2 + step * i, self.speed)
                for i in range(self.n)]


class Ring(Pattern):
    """``n`` evenly spaced bullets; the ring turns ``spin`` degrees per shot.
    With small ``n`` and a short ``every`` this is a spiral."""

    def __init__(self, n=12, spin=0, offset=0, **kw):
        super().__init__(**kw)
        self.n, self.spin, self.offset = dense(n), spin, offset

    def shots(self, ctx, k):
        base = self.offset + self.spin * k
        return [(ctx.origin, base + 360 / self.n * i, self.speed)
                for i in range(self.n)]


class Flower(Pattern):
    """A ring whose bullet speeds ripple, so it opens like petals."""

    def __init__(self, n=24, petals=5, amp=0.4, spin=0, **kw):
        super().__init__(**kw)
        self.n, self.petals, self.amp, self.spin = dense(n), petals, amp, spin

    def shots(self, ctx, k):
        base = self.spin * k
        out = []
        for i in range(self.n):
            theta = 360 / self.n * i
            speed = self.speed * (1 + self.amp * math.cos(math.radians(self.petals * theta)))
            out.append((ctx.origin, base + theta, speed))
        return out


class Burst(Pattern):
    """``n`` bullets in random directions with random speeds."""

    def __init__(self, n=4, speed_range=(2.0, 3.5), **kw):
        super().__init__(**kw)
        self.n, self.speed_range = dense(n), speed_range

    def shots(self, ctx, k):
        return [(ctx.origin, random.uniform(0, 360), random.uniform(*self.speed_range))
                for _ in range(self.n)]


class Rain(Pattern):
    """Bullets appear at a screen edge (``top``, ``left``, ``right`` or
    ``sides``) and head inward, ignoring where the boss is. They spawn just
    inside the edge because bullets outside the field are culled."""

    DIRECTIONS = {"top": 270, "left": 0, "right": 180}

    def __init__(self, n=1, edge="top", tilt=12, **kw):
        super().__init__(**kw)
        self.n, self.edge, self.tilt = (n if n <= 1 else dense(n)), edge, tilt

    def shots(self, ctx, k):
        out = []
        for _ in range(self.n):
            edge = random.choice(("left", "right")) if self.edge == "sides" else self.edge
            if edge == "top":
                origin = (random.uniform(10, PLAY_W - 10), 4)
            else:
                x = 4 if edge == "left" else PLAY_W - 4
                origin = (x, random.uniform(10, PLAY_H * 0.7))
            angle = self.DIRECTIONS[edge] + random.uniform(-self.tilt, self.tilt)
            out.append((origin, angle, self.speed * random.uniform(0.85, 1.15)))
        return out
