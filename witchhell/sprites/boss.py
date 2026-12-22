import random
from dataclasses import dataclass
from types import SimpleNamespace

import pygame

from .. import assets
from ..animation import Animation
from ..settings import BOSS_BREAK_FRAMES, BOSS_ENTER_FRAMES, FPS, PLAY_W


@dataclass(frozen=True)
class Phase:
    """One attack mode. ``name`` is the spell card name ("" = plain attack)."""
    name: str
    hp: int
    seconds: int
    patterns: tuple
    move: str = "wander"        # "hold" | "wander" | "sweep"
    move_period: int = 70       # frames between wander targets
    bonus: int = 0              # points for beating a spell without dying/bombing
    aura: str = ""              # decoration drawn behind the boss: see AURAS


@dataclass(frozen=True)
class BossSpec:
    key: str                    # sprite / portrait / highscore id
    stage: int
    name: str
    title: str
    phases: tuple
    score: int = 5000           # for the final defeat
    bank: tuple = (1, (2, 3))   # (sprite row, columns) used when drifting sideways
    home: tuple = (PLAY_W // 2, 105)


# name -> (scale, alpha, spin degrees/frame, y offset). Images live in assets/images/bossfx/.
AURAS = {
    "kanako_aura": (0.62, 130, 1.5, 0),
    "seal": (1.9, 150, -2.0, 4),
    "frog": (0.62, 135, 0.0, 22),
    "onbashira": (1.3, 255, 0.0, -2),
}


def _strip(key, row):
    """Frames ``bosses/<key>_<row>_<n>`` for as many columns as exist."""
    out = []
    while (assets.ASSETS / "images" / "bosses" / f"{key}_{row}_{len(out)}.png").exists():
        out.append(f"bosses/{key}_{row}_{len(out)}")
    return out


class Boss(pygame.sprite.Sprite):
    ENTERING, ACTIVE, BREAK, DEAD = range(4)

    def __init__(self, spec, hp_mult=1.0):
        super().__init__()
        self.spec = spec
        self.hp_mult = hp_mult
        self.flash = 0              # frames of white hit-flash left
        key = spec.key
        self._idle = tuple(assets.image(n) for n in _strip(key, 0))
        row, cols = spec.bank
        names = _strip(key, row)
        names = [names[c] for c in cols if c < len(names)] or _strip(key, 0)
        self._bank_right = tuple(assets.image(n) for n in names)
        self._bank_left = tuple(assets.flipped(n) for n in names)
        self._aura_cache = {}
        self.anim = Animation(self._idle, ticks_per_frame=6)
        self.image = self.anim.image

        self.pos = pygame.Vector2(spec.home[0], -40)
        self.rect = self.image.get_rect(center=self.pos)
        self._last_x = self.pos.x
        self.vx = 0.0
        self._wander_target = pygame.Vector2(spec.home)

        self.events = []                # drained by the director each frame
        self.state = self.ENTERING
        self._timer = BOSS_ENTER_FRAMES
        self.phase_index = 0
        self.t = 0                      # frames since the current phase began
        self.time_left = 0
        self.phase_hp = 0
        self.phase_max_hp = 1
        self.capture_ok = True

    # -- queries ----------------------------------------------------------
    @property
    def phase(self):
        return self.spec.phases[self.phase_index]

    @property
    def phases_left(self):
        """Phases after the current one (for the pips on the HP bar)."""
        return len(self.spec.phases) - 1 - self.phase_index

    @property
    def center(self):
        return self.rect.center

    @property
    def invulnerable(self):
        return self.state != self.ACTIVE

    @property
    def hit_rect(self):
        w, h = self.rect.size
        return self.rect.inflate(-round(w * 0.3), -round(h * 0.2))

    # -- phases -----------------------------------------------------------
    def _begin_phase(self):
        phase = self.phase
        self.t = 0
        self.phase_max_hp = max(1, round(phase.hp * self.hp_mult))
        self.phase_hp = self.phase_max_hp
        self.time_left = phase.seconds * FPS
        self.capture_ok = True
        self.state = self.ACTIVE
        self.events.append(("phase_start", phase))

    def _end_phase(self, reason):
        phase = self.phase
        captured = bool(phase.name) and reason == "hp" and self.capture_ok
        self.events.append(("phase_end", phase, reason, captured))
        if self.phase_index + 1 >= len(self.spec.phases):
            self.state = self.DEAD
            self.events.append(("defeated",))
        else:
            self.phase_index += 1
            self.state = self.BREAK
            self._timer = BOSS_BREAK_FRAMES

    def damage(self, amount):
        if self.invulnerable:
            return
        self.phase_hp -= amount
        self.flash = 3
        if self.phase_hp <= 0:
            self._end_phase("hp")

    def skip_phase(self):
        """Debug helper."""
        if self.state == self.ACTIVE:
            self._end_phase("hp")

    # -- movement ---------------------------------------------------------
    def _goal(self):
        home = pygame.Vector2(self.spec.home)
        if self.state != self.ACTIVE:
            return home
        phase = self.phase
        if phase.move == "sweep":
            offset = 130 * pygame.math.Vector2(1, 0).rotate(self.t * 2.4).x
            return pygame.Vector2(home.x + offset, home.y)
        if phase.move == "wander":
            if self.t % phase.move_period == 0:
                for _ in range(8):
                    goal = pygame.Vector2(random.uniform(90, PLAY_W - 90),
                                          random.uniform(70, 170))
                    if abs(goal.x - self.pos.x) > 60:
                        break
                self._wander_target = goal
            return self._wander_target
        return home

    def _move(self):
        delta = self._goal() - self.pos
        step = delta * 0.05
        if step.length() > 2.4:         # slow enough that a player can track it
            step.scale_to_length(2.4)
        self.pos += step
        self.vx = self.pos.x - self._last_x
        self._last_x = self.pos.x
        self.rect.center = (round(self.pos.x), round(self.pos.y))

    # -- drawing ----------------------------------------------------------
    def draw(self, surface):
        """Aura (if the phase has one) behind, then the boss sprite."""
        name = self.phase.aura if self.state in (self.ACTIVE, self.BREAK) else ""
        if name:
            scale, alpha, spin, dy = AURAS[name]
            angle = round((self.t * spin) / 4) * 4 % 360
            key = (name, angle)
            if key not in self._aura_cache:
                img = pygame.transform.rotozoom(assets.image(f"bossfx/{name}"), angle, scale)
                img.set_alpha(alpha)
                self._aura_cache[key] = img
            img = self._aura_cache[key]
            surface.blit(img, img.get_rect(center=(self.rect.centerx, self.rect.centery + dy)))
        surface.blit(self.image, self.rect)
        if self.flash:                                  # shots are landing: flash white
            glow = pygame.mask.from_surface(self.image).to_surface(
                setcolor=(255, 255, 255, 120 + 40 * self.flash), unsetcolor=(0, 0, 0, 0))
            surface.blit(glow, self.rect)

    # -- per-frame --------------------------------------------------------
    def update(self, target=(0, 0)):
        """Advance one frame and return any bullets fired."""
        if self.flash:
            self.flash -= 1
        if self.state == self.DEAD:
            return []
        if self.state == self.ENTERING:
            self.pos.y += (self.spec.home[1] + 40) / BOSS_ENTER_FRAMES
            self.rect.center = (round(self.pos.x), round(self.pos.y))
            self.vx = 0
            self._timer -= 1
            if self._timer <= 0:
                self._begin_phase()
        else:
            self._move()

        if self.vx > 0.8:
            self.anim.switch(self._bank_right)
        elif self.vx < -0.8:
            self.anim.switch(self._bank_left)
        else:
            self.anim.switch(self._idle)
        self.image = self.anim.tick()

        if self.state == self.BREAK:
            self._timer -= 1
            if self._timer <= 0:
                self._begin_phase()
            return []
        if self.state != self.ACTIVE:
            return []

        self.t += 1
        self.time_left -= 1
        ctx = SimpleNamespace(origin=self.center, target=target, t=self.t)
        bullets = []
        for pattern in self.phase.patterns:
            bullets += pattern.fire(ctx)
        if self.time_left <= 0:
            self._end_phase("time")
        return bullets
