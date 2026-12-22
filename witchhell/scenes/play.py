import random

import pygame

from .. import assets
from ..debug import DebugTools
from ..director import BossDirector
from ..characters import REIMU
from ..settings import (FPS, DIFFICULTY_TIERS, GRAZE_SHRINK, PLAYER_START_BOMBS,
                        PLAYER_START_LIVES, SCORE_BOMB_AT_CAP, SCORE_ENEMY,
                        SCORE_GRAZE, SCORE_LIFE_AT_CAP, SCORE_PICKUP_BIG,
                        SCORE_PICKUP_SMALL)
from ..spawner import Spawner
from ..sprites import (ENHANCED_TYPES, SPELL_ART, Banner, Bomb, BossBar, Cloud, Explosion,
                       Hitbox, Pickup, Player, ScoreTab, SpellBackdrop, StageBackground)
from ..sprites.effects import BeamBomb
from ..sprites.pickup import BOMB, LIFE, POINT_BIG, POWER_BIG, POWER_SMALL
from .base import Scene
from .dialogue import DialogueScene, script_for
from .overlay import GameOverScene, PauseScene

GAME_OVER_DELAY = 30        # frames between the last death and the menu


class PlayScene(Scene):
    """One run of a level: owns every sprite group and the collision rules.

    ``spec`` is the level's BossSpec. The run loops until the player runs
    out of lives: fairy waves -> boss -> breather -> waves -> boss again, with
    the boss a little tougher each time (see BossDirector)."""

    def __init__(self, game, spec, character=REIMU):
        super().__init__(game)
        self.spec = spec
        self.character = character
        self.dialogue_enabled = True        # tests switch this off

    def on_enter(self):
        self.sfx = {name: assets.sound(name, vol) for name, vol in {
            "pause": 0.3, "player_death": 0.3, "player_shoot": 0.1,
            "graze": 0.3, "point": 0.3, "enemy_death": 0.4, "get_life": 0.4,
            "get_bomb": 0.4, "bomb": 0.4}.items()}
        self.bullet_sfx = [assets.sound(f"bullet{i}", 0.1) for i in range(1, 6)]
        assets.play_music("Background Music.mp3", 0.2)
        pygame.mouse.set_visible(False)

        self.background = StageBackground(self.spec.key)
        self.spellbg = SpellBackdrop()
        self.clouds = pygame.sprite.Group()     # drifting clouds were removed (distracting)
        self.player = Player(self.character)
        self.hitbox = Hitbox(self.player)
        self.hud = ScoreTab(self.game.scores.get(self.spec.key),
                            PLAYER_START_LIVES, PLAYER_START_BOMBS)
        self.hud.character_key = self.character.key
        self.banner = Banner()
        self.boss_bar = BossBar()

        self.enemies = pygame.sprite.Group()
        self.player_bullets = pygame.sprite.Group()
        self.enemy_bullets = pygame.sprite.Group()
        self.effects = pygame.sprite.Group()
        self.pickups = pygame.sprite.Group()
        self.bomb = None

        self.common_spawner = Spawner(enhanced=False)
        self.enhanced_spawner = Spawner(enhanced=True)
        self.director = BossDirector(self, self.spec)
        self.banner.show(self.spec.label, self.spec.title, frames=110, y=170)
        self.frames = 0                 # total frames this run
        self.cycle_frames = 0           # frames since the current wave began
        self.tier = DIFFICULTY_TIERS[0]
        self.over_countdown = GAME_OVER_DELAY
        self.debug = DebugTools(self) if self.game.debug else None

    def on_exit(self):
        pygame.mouse.set_visible(True)
        pygame.mixer.music.stop()
        if self.debug:
            self.debug.reset()
        elif self.game.scores.submit(self.spec.key, self.hud.score):  # debug runs never count
            self.game.scores.save()

    @property
    def boss(self):
        return self.director.boss

    # -- input --------------------------------------------------------------
    def handle_event(self, event):
        if event.type != pygame.KEYDOWN:
            return
        if self.debug and self.debug.handle_key(event.key):
            return
        if event.key == pygame.K_ESCAPE:
            self.game.push(PauseScene(self.game, self.spec, self.character))
        elif event.key == pygame.K_x:
            self._use_bomb()

    def _read_keys(self):
        keys = pygame.key.get_pressed()
        self.player.set_input(keys[pygame.K_RIGHT] - keys[pygame.K_LEFT],
                              keys[pygame.K_DOWN] - keys[pygame.K_UP])
        self.player.set_focus(keys[pygame.K_LSHIFT])
        self.player.set_firing(keys[pygame.K_z])

    def _use_bomb(self):
        if self.bomb or self.player.locked or not self.hud.bombs or not self.hud.lives:
            return
        self.sfx["bomb"].play()
        self.player.make_invincible(self.character.bomb_frames)
        self.bomb = (BeamBomb(self.player) if self.character.bomb == "beam"
                     else Bomb(self.player.center))
        self.hud.use_bomb()
        self.director.player_hit()          # bombing forfeits the spell bonus
        if self.debug and self.debug.infinite_bombs:
            self.hud.bombs += 1

    # -- update -------------------------------------------------------------
    def update(self):
        if self.debug and not self.debug.allow_update():
            return
        self.frames += 1
        self.cycle_frames += 1
        self._advance_difficulty()
        self._read_keys()

        self._steer_homing()
        volley = self.player.try_shoot(self.hud.power_level)
        if volley:
            self.sfx["player_shoot"].play()
            self.player_bullets.add(volley)

        self.background.update()
        self.spellbg.update(self._spell_art())
        for group in (self.clouds, self.enemies, self.player_bullets,
                      self.enemy_bullets, self.effects, self.pickups):
            group.update()
        self.player.update()
        self.hitbox.update()
        self.banner.update()
        if self.bomb:
            self.bomb.update()
            if not self.bomb.alive:
                self.bomb = None

        self.director.update()
        self._player_hits_and_grazes()
        self._collect_pickups()
        self._bullets_hit_enemies()
        self._bullets_hit_boss()
        self._enemies_shoot()
        self._bomb_effects()
        if self.director.spawning:
            self._spawn_enemies()
        self.hud.update()

        if not self.hud.lives:
            self.over_countdown -= 1
            if self.over_countdown <= 0:
                pygame.mixer.music.stop()
                self.game.push(GameOverScene(self.game, self.spec, self.character))

    def _advance_difficulty(self):
        for tier in DIFFICULTY_TIERS:
            if self.cycle_frames >= tier[0]:
                self.tier = tier

    def start_dialogue(self, spec):
        # The playfield is frozen while people talk, so this counts down only
        # once the fight starts: 3 seconds of grace after the dialogue.
        self.player.make_invincible(3 * FPS)
        if self.dialogue_enabled and script_for(spec):
            self.game.push(DialogueScene(self.game, spec, self.character.key,
                                         self.character.name))

    def _spell_art(self):
        """Backdrop id while a spell card is running, else None."""
        boss = self.boss
        if boss and boss.state == boss.ACTIVE and boss.phase.name:
            return SPELL_ART.get(boss.spec.key)
        return None

    def clear_enemy_bullets(self):
        """Pop every enemy bullet (used when a boss phase ends)."""
        for i, bullet in enumerate(self.enemy_bullets):
            if i < 80:                      # cap the number of fancy effects
                self.effects.add(Explosion(bullet.rect.center, Explosion.BURST))
            bullet.kill()

    # -- collision rules ----------------------------------------------------
    def _player_hits_and_grazes(self):
        if not self.player.vulnerable:
            return
        hit = self.hitbox.hit_rect
        god = self.debug and self.debug.god
        boss = self.boss
        killer = not god and (
            any(hit.colliderect(b.hit_rect) for b in self.enemy_bullets)
            or any(hit.colliderect(e.hit_rect) for e in self.enemies)
            or (boss and boss.state == boss.ACTIVE and hit.colliderect(boss.hit_rect)))
        if killer:
            self.effects.add(Explosion(self.player.center, Explosion.DEATH))
            self.sfx["player_death"].play()
            self.player.respawn()
            self.hud.lose_life()
            self.director.player_hit()
            return

        graze_zone = self.player.rect.inflate(*GRAZE_SHRINK)
        for bullet in self.enemy_bullets:
            if not bullet.grazed and graze_zone.colliderect(bullet.rect):
                bullet.mark_grazed()
                self.sfx["graze"].play()
                self.hud.add_score(SCORE_GRAZE)

    def _collect_pickups(self):
        for pickup in pygame.sprite.spritecollide(self.player, self.pickups, True):
            if pickup.kind == LIFE:
                self.sfx["get_life"].play()
                self.hud.add_life(SCORE_LIFE_AT_CAP)
            elif pickup.kind == BOMB:
                self.sfx["get_bomb"].play()
                self.hud.add_bomb(SCORE_BOMB_AT_CAP)
            elif pickup.kind in (POWER_SMALL, POWER_BIG):
                self.sfx["point"].play()
                self.hud.add_power(1 if pickup.kind == POWER_SMALL else 10)
            else:
                self.sfx["point"].play()
                self.hud.add_score(SCORE_PICKUP_BIG if pickup.kind == POINT_BIG
                                   else SCORE_PICKUP_SMALL)

    def _steer_homing(self):
        """Homing shots bend toward the nearest enemy (or the boss)."""
        homing = [b for b in self.player_bullets if b.homing]
        if not homing:
            return
        targets = [e.center for e in self.enemies]
        if self.boss and not self.boss.invulnerable:
            targets.append(self.boss.center)
        if not targets:
            return
        for bullet in homing:
            here = pygame.Vector2(bullet.rect.center)
            goal = pygame.Vector2(min(targets, key=lambda t: here.distance_squared_to(t)))
            want = goal - here
            if want.length_squared() < 1:
                continue
            turn = bullet.vel.angle_to(want)
            turn = (turn + 180) % 360 - 180
            bullet.vel.rotate_ip(max(-bullet.homing, min(bullet.homing, turn)))

    def _hit(self, bullet, target_id):
        """Register a player bullet landing on a target. Returns False when
        it has already hit this target (piercing shots pass through)."""
        if target_id in bullet.hit_ids:
            return False
        bullet.hit_ids.add(target_id)
        # Piercing shots keep flying, so give them a bigger spark: it is how you
        # can tell they are landing.
        self.effects.add(Explosion(bullet.rect.center, Explosion.BURST,
                                   scale=2.2 if bullet.pierce else 1))
        if len(bullet.hit_ids) > bullet.pierce:
            bullet.kill()
        return True

    def _bullets_hit_enemies(self):
        for bullet in list(self.player_bullets):
            for enemy in self.enemies:
                if enemy.hit_rect.colliderect(bullet.hit_rect) and self._hit(bullet, id(enemy)):
                    if enemy.take_damage(bullet.damage):
                        self._kill_enemy(enemy)
                    if not bullet.alive():
                        break

    def _bullets_hit_boss(self):
        boss = self.boss
        if not boss:
            return
        target = boss.hit_rect
        for bullet in self.player_bullets:
            if bullet.hit_rect.colliderect(target) and self._hit(bullet, id(boss)):
                boss.damage(bullet.damage)   # shots are absorbed even if the boss can't be hurt

    def _kill_enemy(self, enemy):
        enemy.kill()
        self.sfx["enemy_death"].play()
        self.effects.add(Explosion(enemy.center, Explosion.DEATH))
        enhanced = enemy.TYPE in ENHANCED_TYPES
        for _ in range(4 if enhanced else 2):
            roll = random.randrange(15)
            if roll in (3, 7, 12):
                kind = POINT_BIG
            elif roll in (1, 9):
                kind = POWER_SMALL
            elif roll == 5 and enhanced:
                kind = LIFE if random.randrange(3) == 1 else BOMB
            else:
                kind = 0
            self.pickups.add(Pickup(enemy.center, kind))
        if enhanced and random.random() < 0.5:
            self.pickups.add(Pickup(enemy.center, POWER_BIG))
        self.hud.add_score(SCORE_ENEMY[enemy.TYPE])

    def _enemies_shoot(self):
        for enemy in self.enemies:
            if enemy.can_fire:
                self.bullet_sfx[(enemy.TYPE - 1) % len(self.bullet_sfx)].play()
                self.enemy_bullets.add(enemy.shoot(self.player.center))

    def _bomb_effects(self):
        if not self.bomb:
            return
        for bullet in self.enemy_bullets:
            if self.bomb.hits(bullet.rect):
                self.effects.add(Explosion(bullet.rect.center, Explosion.DEATH))
                bullet.kill()
        for enemy in list(self.enemies):                # a light scorch, not a kill-all
            if self.bomb.hits(enemy.rect) and enemy.take_damage(self.character.bomb_enemy_damage):
                self._kill_enemy(enemy)
        if self.boss and self.bomb.hits(self.boss.hit_rect):
            self.boss.damage(self.character.bomb_boss_damage)

    def _spawn_enemies(self):
        _, enh_limit, common_limit, common_gap, enh_gap, common_types, enh_types = self.tier
        if self.tier is not DIFFICULTY_TIERS[0]:
            common_types = common_types + self.spec.extra_common
        enhanced = sum(e.TYPE in ENHANCED_TYPES for e in self.enemies)
        commons = len(self.enemies) - enhanced
        for enemy in (self.enhanced_spawner.update(enhanced, enh_limit, enh_gap, enh_types),
                      self.common_spawner.update(commons, common_limit, common_gap, common_types)):
            if enemy:
                self.enemies.add(enemy)

    # -- drawing ------------------------------------------------------------
    def draw(self, surface):
        self.background.draw(surface)
        self.spellbg.draw(surface)
        self.clouds.draw(surface)
        surface.blit(self.player.image, self.player.rect)
        if self.hitbox.visible:
            surface.blit(self.hitbox.image, self.hitbox.rect)
        self.enemies.draw(surface)
        if self.boss:
            self.boss.draw(surface)
        for group in (self.player_bullets, self.enemy_bullets, self.effects):
            group.draw(surface)
        if self.bomb:
            self.bomb.draw(surface)
        self.pickups.draw(surface)
        if self.boss:
            self.boss_bar.draw(surface, self.boss)
        self.banner.draw(surface)
        self.hud.draw(surface)     # covers anything spilling past the playfield
        if self.debug:
            self.debug.draw(surface)
