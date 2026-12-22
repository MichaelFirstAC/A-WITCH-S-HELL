"""Developer tools for testing without replaying the whole game.

Enabled with ``python main.py --debug``. Never active in a normal run, and
high scores are not saved while it is on.

Hotkeys (shown on screen with F1):
    F1  cycle overlay: stats / +help / off       F5  +1 life, refill bombs
    F2  god mode                    F6  clear enemy bullets
    F3  show hitboxes               F7  clear enemies
    F4  infinite bombs              F8  freeze     F9  step one frame
    1-5 spawn enemy of that type    [ ]  previous / next difficulty tier
    B   summon the boss now         N   skip to the boss's next phase
    -  =  slower / faster game speed
"""

import pygame

from . import assets
from .settings import DIFFICULTY_TIERS, FPS, MAX_BOMBS, MAX_LIVES, PLAY_W, SCREEN_H, SCREEN_W
from .sprites import ENEMY_TYPES, make_enemy
from .sprites.ui import LOGO_Y, PANEL_BG

SPEEDS = (0.125, 0.25, 0.5, 1.0, 2.0)

HELP = (
    "F1  cycle overlay",
    "F2  god mode",
    "F3  hitboxes",
    "F4  infinite bombs",
    "F5  +life, bombs",
    "F6  clear bullets",
    "F7  clear enemies",
    "F8 freeze  F9 step",
    "1-5 spawn enemy type",
    "[ ]  fairy tier",
    "B   summon boss",
    "N   next boss phase",
    "- =  game speed",
)


class DebugTools:
    def __init__(self, scene):
        self.scene = scene
        self.overlay_mode = 0       # 0 stats, 1 stats + hotkey help, 2 hidden
        self.god = False
        self.show_hitboxes = False
        self.infinite_bombs = False
        self.frozen = False
        self._step = False
        self._speed_index = SPEEDS.index(1.0)
        self._font = assets.font(20)
        self._help = [self._font.render(line, True, (255, 255, 255)) for line in HELP]

    # -- frame control ----------------------------------------------------
    def allow_update(self):
        """PlayScene asks this each frame; False means the world is frozen."""
        if not self.frozen:
            return True
        if self._step:
            self._step = False
            return True
        return False

    @property
    def speed(self):
        return SPEEDS[self._speed_index]

    def _apply_speed(self):
        self.scene.game.fps = max(1, round(FPS * self.speed))

    def reset(self):
        self.scene.game.fps = FPS

    # -- input ------------------------------------------------------------
    def handle_key(self, key):
        """Returns True if the key was a debug key (so the scene ignores it)."""
        scene = self.scene
        if key == pygame.K_F1:
            self.overlay_mode = (self.overlay_mode + 1) % 3
        elif key == pygame.K_F2:
            self.god = not self.god
        elif key == pygame.K_F3:
            self.show_hitboxes = not self.show_hitboxes
        elif key == pygame.K_F4:
            self.infinite_bombs = not self.infinite_bombs
        elif key == pygame.K_F5:
            scene.hud.lives = min(MAX_LIVES, scene.hud.lives + 1)
            scene.hud.bombs = MAX_BOMBS
        elif key == pygame.K_F6:
            scene.enemy_bullets.empty()
        elif key == pygame.K_F7:
            scene.enemies.empty()
        elif key == pygame.K_F8:
            self.frozen = not self.frozen
        elif key == pygame.K_F9:
            self.frozen, self._step = True, True
        elif key == pygame.K_b:
            scene.director.summon()
        elif key == pygame.K_n and scene.boss:
            scene.boss.skip_phase()
        elif key == pygame.K_LEFTBRACKET:
            self._jump_tier(-1)
        elif key == pygame.K_RIGHTBRACKET:
            self._jump_tier(1)
        elif key == pygame.K_MINUS:
            self._speed_index = max(0, self._speed_index - 1)
            self._apply_speed()
        elif key == pygame.K_EQUALS:
            self._speed_index = min(len(SPEEDS) - 1, self._speed_index + 1)
            self._apply_speed()
        elif pygame.K_1 <= key <= pygame.K_9 and key - pygame.K_0 in ENEMY_TYPES:
            scene.enemies.add(make_enemy(key - pygame.K_0))
        else:
            return False
        return True

    def _boss_line(self):
        director = self.scene.director
        boss = director.boss
        if not boss:
            return f"{director.state}  loop {director.loop}"
        return (f"boss phase {boss.phase_index + 1}/{len(boss.spec.phases)} "
                f"hp {max(0, boss.phase_hp)}/{boss.phase_max_hp}")

    def _jump_tier(self, step):
        scene = self.scene
        index = DIFFICULTY_TIERS.index(scene.tier) + step
        index = max(0, min(len(DIFFICULTY_TIERS) - 1, index))
        scene.cycle_frames = DIFFICULTY_TIERS[index][0]
        scene.tier = DIFFICULTY_TIERS[index]

    # -- drawing ----------------------------------------------------------
    def draw(self, surface):
        scene = self.scene
        if self.show_hitboxes:
            for enemy in scene.enemies:
                pygame.draw.rect(surface, (255, 220, 0), enemy.hit_rect, 1)
            for bullet in scene.enemy_bullets:
                pygame.draw.rect(surface, (255, 60, 60), bullet.hit_rect, 1)
            for bullet in scene.player_bullets:
                pygame.draw.rect(surface, (90, 200, 255), bullet.rect, 1)
            pygame.draw.rect(surface, (0, 255, 120), scene.player.rect, 1)
            pygame.draw.rect(surface, (255, 255, 255), scene.hitbox.hit_rect.inflate(6, 6), 1)

        if self.overlay_mode == 2:
            surface.blit(self._font.render("DEBUG", True, (255, 80, 80)), (PLAY_W + 12, 462))
            return

        flags = [name for name, on in (("GOD", self.god), ("INF BOMB", self.infinite_bombs),
                                       ("HITBOX", self.show_hitboxes),
                                       ("FROZEN", self.frozen)) if on]
        tier = DIFFICULTY_TIERS.index(scene.tier)
        stats = (
            f"fps {scene.game.clock.get_fps():4.1f}  speed x{self.speed:g}",
            f"frame {scene.frames}  tier {tier}",
            self._boss_line(),
            f"enemies {len(scene.enemies)}  bullets {len(scene.enemy_bullets)}",
            "on: " + (" ".join(flags) if flags else "-"),
        ) + (() if self.overlay_mode else ("F1 = hotkey help",))
        lines = [self._font.render(t, True, (255, 255, 120)) for t in stats]
        if self.overlay_mode == 1:
            lines += self._help
        # Lives in the side panel, over the logo, so the playfield stays clear.
        top = LOGO_Y - 6
        surface.fill(PANEL_BG, (PLAY_W + 2, top, SCREEN_W - PLAY_W - 2, SCREEN_H - top))
        pygame.draw.line(surface, (255, 80, 80), (PLAY_W + 10, top + 2), (SCREEN_W - 10, top + 2))
        y = top + 6
        for line in [self._font.render("DEBUG", True, (255, 80, 80))] + lines:
            surface.blit(line, (PLAY_W + 12, y))
            y += line.get_height() - 1
