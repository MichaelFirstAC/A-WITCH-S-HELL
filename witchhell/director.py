"""Runs a stage's timeline: fairy waves -> (midboss -> waves ->) boss -> breather,
then the whole stage loops with tougher bosses.

The director owns the current boss and reacts to the events the boss emits
(phase started / ended / defeated). It reaches into the play scene for the
shared sprite groups, score and banners, which keeps PlayScene itself about
collisions and input."""

import random

from .settings import (BOSS_HP_MAX_MULT, BOSS_HP_PER_LOOP, BOSS_INTERLUDE_SECONDS,
                       FIRST_BOSS_SECONDS, FPS, LOOP_BOSS_SECONDS,
                       NEXT_ENCOUNTER_SECONDS, SCORE_BOSS_PHASE_CLEAR)
from .sprites import Boss, Explosion, Pickup
from .sprites.pickup import BOMB, LIFE, POINT_BIG, POWER_BIG, POWER_SMALL

WAVES, FIGHT, INTERLUDE = "waves", "fight", "interlude"


class BossDirector:
    def __init__(self, scene, stage):
        self.scene = scene
        self.stage = stage
        self.encounter = 0                  # index into stage.bosses
        self.state = WAVES
        self.timer = 0
        self.loop = 0                       # times the whole stage has been cleared
        self.wave_frames = FIRST_BOSS_SECONDS * FPS
        self.boss = None

    # -- queries ----------------------------------------------------------
    @property
    def spec(self):
        """The BossSpec of the current / next encounter."""
        return self.stage.bosses[self.encounter]

    @property
    def spawning(self):
        """Fairies only spawn between boss fights."""
        return self.state == WAVES

    @property
    def hp_mult(self):
        return min(BOSS_HP_MAX_MULT, 1 + BOSS_HP_PER_LOOP * self.loop)

    # -- control ----------------------------------------------------------
    def summon(self):
        """Bring the boss in now (also used by the debug tools). A short
        dialogue plays first; the fight is frozen until it is dismissed."""
        if self.state == FIGHT:
            return
        self.boss = Boss(self.spec, self.hp_mult)
        self.state = FIGHT
        self.scene.banner.show(self.spec.name, self.spec.title, frames=100, y=170)
        self.scene.start_dialogue(self.spec)

    def player_hit(self):
        """Called when the player dies or bombs: spell bonus is forfeit."""
        if self.boss:
            self.boss.capture_ok = False

    # -- per-frame --------------------------------------------------------
    def update(self):
        if self.state == WAVES:
            self.timer += 1
            if self.timer >= self.wave_frames:
                self.summon()
        elif self.state == FIGHT:
            self._update_fight()
        elif self.state == INTERLUDE:
            self.timer -= 1
            if self.timer <= 0:
                self.state, self.timer = WAVES, 0
                self.scene.cycle_frames = 0

    def _update_fight(self):
        scene, boss = self.scene, self.boss
        bullets = boss.update(scene.player.center)
        if bullets:
            scene.enemy_bullets.add(bullets)
            if scene.frames % 4 == 0:
                scene.bullet_sfx[3].play()
        events, boss.events = boss.events, []
        for event in events:
            getattr(self, f"_on_{event[0]}")(*event[1:])

    # -- boss events ------------------------------------------------------
    def _on_phase_start(self, phase):
        if phase.name:
            self.scene.banner.show(phase.name, frames=75, y=200, colour=(255, 235, 150))

    def _on_phase_end(self, phase, reason, captured):
        scene = self.scene
        scene.clear_enemy_bullets()
        scene.sfx["enemy_death"].play()
        scene.effects.add(Explosion(self.boss.center, Explosion.DEATH))
        for kind in [0] * 4 + [POWER_SMALL] * 4:
            scene.pickups.add(Pickup(self.boss.center, kind))
        if reason == "hp":
            scene.hud.add_score(SCORE_BOSS_PHASE_CLEAR)
        if captured:
            bonus = round(phase.bonus * (1 + 0.25 * self.loop))
            scene.hud.add_score(bonus)
            scene.banner.show("Spell Card Captured!", f"Bonus  +{bonus}", frames=90,
                              y=230, colour=(255, 235, 150))

    def _on_defeated(self):
        scene, boss = self.scene, self.boss
        scene.clear_enemy_bullets()
        scene.sfx["enemy_death"].play()
        for _ in range(8):
            offset = (random.randint(-30, 30), random.randint(-30, 30))
            scene.effects.add(Explosion((boss.center[0] + offset[0],
                                         boss.center[1] + offset[1]), Explosion.DEATH))
        for kind in [POINT_BIG] * 4 + [LIFE, BOMB] + [POWER_BIG] * 2 + [0] * 8:
            scene.pickups.add(Pickup(boss.center, kind))
        reward = round(self.spec.score * (1 + 0.25 * self.loop))
        scene.hud.add_score(reward)
        name = self.spec.name
        if self.encounter + 1 < len(self.stage.bosses):
            self.encounter += 1             # a midboss fell: the boss is next
            self.wave_frames = NEXT_ENCOUNTER_SECONDS * FPS
            note = "the stage boss approaches"
        else:
            self.encounter = 0              # stage cleared: go round again
            if self.loop == 0 and not scene.game.debug:
                scene.game.scores.mark_cleared(self.stage.key)
            self.loop += 1
            self.wave_frames = LOOP_BOSS_SECONDS * FPS
            note = "stage clear, next challenge incoming"
        scene.banner.show(f"{name} defeated", f"+{reward}   {note}", frames=150, y=170)
        boss.kill()
        self.boss = None
        self.state = INTERLUDE
        self.timer = BOSS_INTERLUDE_SECONDS * FPS
