"""The two playable characters and how their shots change with power.

A character is data plus one function, ``volley``, that returns the shots
fired for a given power level (0-4) and focus state. Reimu's shots home in
on enemies; Marisa is faster and her focused bolts pierce through targets.
Bombs never hurt anything: they only wipe enemy bullets."""

from dataclasses import dataclass

from .settings import BOMB_BOSS_DAMAGE, BOMB_ENEMY_DAMAGE, PLAYER_BULLET_DAMAGE


@dataclass(frozen=True)
class Shot:
    angle: float = 90
    dx: int = 0                     # spawn offset from the player's centre
    speed: float = 18
    style: str = "chars/reimu_card"
    damage: int = PLAYER_BULLET_DAMAGE
    pierce: int = 0                 # extra enemies it can pass through
    homing: float = 0.0             # degrees per frame it may turn toward a target
    scale: float = 0.8


def _spread(angles, **kw):
    return [Shot(angle=a, **kw) for a in angles]


def _reimu(level, focused):
    card = dict(style="chars/reimu_card", scale=0.9)
    needle = dict(style="chars/reimu_needle", damage=1, homing=7.0, speed=15, scale=0.85)
    if focused:
        shots = {
            0: [Shot(**card)],
            1: [Shot(dx=-11, **card), Shot(dx=11, **card)],
            2: [Shot(dx=-11, **card), Shot(dx=11, **card),
                Shot(angle=100, dx=-26, **needle), Shot(angle=80, dx=26, **needle)],
            3: [Shot(dx=-19, **card), Shot(**card), Shot(dx=19, **card),
                Shot(angle=100, dx=-30, **needle), Shot(angle=80, dx=30, **needle)],
            4: [Shot(dx=-30, **card), Shot(dx=-10, **card), Shot(dx=10, **card),
                Shot(dx=30, **card),
                Shot(angle=105, dx=-38, **needle), Shot(angle=95, dx=-20, **needle),
                Shot(angle=85, dx=20, **needle), Shot(angle=75, dx=38, **needle)],
        }
        return shots[level]
    spread = {0: (80, 90, 100), 1: (80, 90, 100), 2: (70, 80, 90, 100, 110),
              3: (70, 80, 90, 100, 110), 4: (60, 70, 80, 90, 100, 110, 120)}[level]
    shots = _spread(spread, **card)
    if level >= 3:
        shots += [Shot(angle=135, **needle), Shot(angle=45, **needle)]
    return shots


def _marisa(level, focused):
    # her focused bolts hit harder the more power she has
    bolt = dict(style="chars/marisa_bolt", damage={0: 3, 1: 3, 2: 4, 3: 5, 4: 6}[level],
                pierce=2, speed=22, scale=0.6)
    star = dict(style="chars/marisa_star", speed=17, scale=0.6, damage=3)
    if focused:
        return {
            0: [Shot(**bolt)],
            1: [Shot(dx=-11, **bolt), Shot(dx=11, **bolt)],
            2: [Shot(dx=-14, **bolt), Shot(**bolt), Shot(dx=14, **bolt)],
            3: [Shot(dx=-16, **bolt), Shot(**bolt), Shot(dx=16, **bolt),
                Shot(angle=96, dx=-26, **star), Shot(angle=84, dx=26, **star)],
            4: [Shot(dx=-24, **bolt), Shot(dx=-8, **bolt), Shot(dx=8, **bolt),
                Shot(dx=24, **bolt), Shot(angle=98, dx=-32, **star),
                Shot(angle=82, dx=32, **star)],
        }[level]
    spread = {0: (84, 90, 96), 1: (80, 90, 100), 2: (75, 83, 90, 97, 105),
              3: (75, 83, 90, 97, 105), 4: (66, 75, 83, 90, 97, 105, 114)}[level]
    return _spread(spread, **star)


@dataclass(frozen=True)
class Character:
    key: str
    name: str
    title: str
    speed: float                    # px/frame
    slowdown: float                 # focus divides speed by this
    cooldown: tuple                 # (unfocused, focused) frames between volleys
    bomb: str                       # "ring" or "beam"
    bomb_frames: int                # invincibility while bombing
    bomb_boss_damage: float         # HP per frame the bomb deals to a boss it overlaps
    bomb_enemy_damage: float        # ... and to fairies
    blurb: tuple
    volley: callable


REIMU = Character(
    "reimu", "Reimu Hakurei", "Shrine Maiden", speed=5.0, slowdown=1.35,
    cooldown=(6, 3), bomb="ring", bomb_frames=150,
    bomb_boss_damage=BOMB_BOSS_DAMAGE, bomb_enemy_damage=BOMB_ENEMY_DAMAGE,
    blurb=("Homing amulets that hunt targets.",
           "Steady speed, wide spread.",
           "Bomb: slow sealing ring."),
    volley=_reimu)

MARISA = Character(
    "marisa", "Marisa Kirisame", "Ordinary Magician", speed=6.4, slowdown=1.5,
    cooldown=(7, 4), bomb="beam", bomb_frames=120,
    bomb_boss_damage=1.2, bomb_enemy_damage=2.0,
    blurb=("Fast mover. Focused bolts pierce.",
           "Strong straight-ahead damage.",
           "Bomb: wide beam sweep."),
    volley=_marisa)

CHARACTERS = (REIMU, MARISA)
CHARACTER_BY_KEY = {c.key: c for c in CHARACTERS}
