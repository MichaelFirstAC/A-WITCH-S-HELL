"""Headless smoke test: drives every scene and all five boss fights.

Run:  python tests/smoke_test.py
"""
import json
import os
import random
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pygame

from witchhell import highscore as hs_module
from witchhell.bosses import BOSSES, STAGES, StageSpec
from witchhell.director import FIGHT, INTERLUDE, WAVES
from witchhell.game import Game
from witchhell.scenes import (CharacterSelectScene, GameOverScene, LevelSelectScene, MenuScene,
                              PauseScene, PlayScene)
from witchhell.characters import CHARACTERS
from witchhell.scenes import DialogueScene
from witchhell.settings import DIFFICULTY_TIERS, POWER_MAX
from witchhell.sprites.enemy import make_enemy
from witchhell.sprites.pickup import POWER_BIG, POWER_SMALL, Pickup


def key(k):
    return pygame.event.Event(pygame.KEYDOWN, key=k)


def new_game(debug=False):
    tmp = Path(tempfile.mkdtemp()) / "sub" / "highscores.json"   # missing dir + file
    game = Game(debug=debug)
    game.scores = hs_module.HighScores(tmp)
    return game, tmp


def drive(game, play, immortal=True):
    """Fake keyboard: hold fire, wander, toggle focus."""
    state = {"immortal": immortal}

    def fake_keys():
        if state["immortal"]:
            play.hud.lives = max(play.hud.lives, 3)
        play.player.set_input(random.choice((-1, 0, 1)), random.choice((-1, 0, 1)))
        play.player.set_focus(play.frames // 40 % 2 == 0)
        play.player.set_firing(True)
    play._read_keys = fake_keys
    return state


def step(game, n):
    for _ in range(n):
        game.scene.update()
        game.scene.draw(game.screen)


def kill_boss(game, play):
    """Beat every phase of the current boss by dealing damage directly."""
    guard = 0
    while play.director.state == FIGHT and guard < 4000:
        guard += 1
        boss = play.boss
        if boss and not boss.invulnerable:
            boss.damage(10 ** 6)
        step(game, 1)
    assert play.director.state != FIGHT, "boss never died"


def test_flow():
    random.seed(1)
    game, tmp = new_game()
    assert game.scores.get("stage2") == 0, "missing file should read as no scores"
    game.push(MenuScene(game))

    # menu -> level select -> stage 2
    game.scene.handle_event(key(pygame.K_z))
    assert isinstance(game.scene, LevelSelectScene)
    game.scene.draw(game.screen)
    game.scene.handle_event(key(pygame.K_DOWN))
    game.scene.draw(game.screen)
    game.scene.handle_event(key(pygame.K_z))
    assert isinstance(game.scene, CharacterSelectScene)
    game.scene.draw(game.screen)
    game.scene.handle_event(key(pygame.K_RIGHT))        # Marisa
    game.scene.draw(game.screen)
    game.scene.handle_event(key(pygame.K_z))
    play = game.scene
    assert isinstance(play, PlayScene) and play.character.key == "marisa"
    assert isinstance(play, PlayScene) and play.spec.key == "stage2", play
    state = drive(game, play)

    step(game, 300)
    game.scene.handle_event(key(pygame.K_x))          # bomb
    assert play.bomb is not None
    step(game, 100)
    play.cycle_frames = DIFFICULTY_TIERS[-1][0]
    step(game, 600)
    assert play.hud.score > 0, "no score earned"

    # pause -> resume -> pause -> level select
    game.scene.handle_event(key(pygame.K_ESCAPE))
    assert isinstance(game.scene, PauseScene)
    game.scene.draw(game.screen)
    game.scene.handle_event(key(pygame.K_z))          # Resume
    assert game.scene is play

    # force death -> game over -> restart keeps the same level, stack stays flat
    state["immortal"] = False
    for _ in range(3):
        play.hud.lives = 0
        for _ in range(40):
            game.scene.update()
            if isinstance(game.scene, GameOverScene):
                break
        assert isinstance(game.scene, GameOverScene)
        game.scene.draw(game.screen)
        game.scene.handle_event(key(pygame.K_z))      # Restart?
        play = game.scene
        assert isinstance(play, PlayScene) and play.spec.key == "stage2"
        state = drive(game, play, immortal=False)
        assert len(game._scenes) == 1, game._scenes

    # per-boss highscore: only Hina's record changes
    play.hud.score = 1234
    game.scene.handle_event(key(pygame.K_ESCAPE))
    game.scene.handle_event(key(pygame.K_DOWN))       # Level Select
    game.scene.handle_event(key(pygame.K_z))
    assert isinstance(game.scene, LevelSelectScene)
    assert game.scene.menu.index == 1, "should reopen on the level we left"
    data = json.loads(tmp.read_text())
    assert data == {"stage2": 1234}, data
    assert game.scores.get("stage1") == 0

    # level select -> back to main menu -> erase
    game.scene.handle_event(key(pygame.K_ESCAPE))
    assert isinstance(game.scene, MenuScene)
    game.scene.handle_event(key(pygame.K_DOWN))       # Credits
    game.scene.handle_event(key(pygame.K_DOWN))       # Erase Data
    game.scene.handle_event(key(pygame.K_z))
    assert game.scores.get("stage2") == 0 and json.loads(tmp.read_text()) == {}
    print("flow test passed")


def test_all_bosses():
    """Every boss: arrives, runs every phase's patterns, dies, loops back."""
    for spec in BOSSES:
        random.seed(7)
        game, tmp = new_game()
        play = PlayScene(game, StageSpec("t_" + spec.key, "Test", "Test", (spec,)))
        play.dialogue_enabled = False
        game.push(play)
        drive(game, play)
        d = play.director
        assert d.state == WAVES
        step(game, 5)
        d.summon()
        assert d.state == FIGHT and play.boss.spec is spec
        base_hp = None
        peak = 0
        # let each phase actually fire patterns for a few seconds first
        for phase_no in range(len(spec.phases)):
            for _ in range(200):
                step(game, 1)
                peak = max(peak, len(play.enemy_bullets))
                if play.boss and not play.boss.invulnerable:
                    break
            if base_hp is None and play.boss:
                base_hp = play.boss.phase_max_hp
            step(game, 90)                       # shoot the pattern
            peak = max(peak, len(play.enemy_bullets))
            assert play.enemy_bullets, f"{spec.key} phase {phase_no} fired nothing"
            if phase_no < len(spec.phases) - 1:
                play.boss.skip_phase()
                step(game, 60)
        score_before = play.hud.score
        kill_boss(game, play)
        assert d.state == INTERLUDE and d.loop == 1, d.state
        assert play.hud.score >= score_before + spec.score, "no defeat reward"
        assert not play.enemy_bullets, "bullets should clear on defeat"
        # interlude -> waves -> boss again, tougher
        step(game, 4 * 30 + 5)
        assert d.state == WAVES
        d.summon()
        step(game, 130)
        assert play.boss.phase_max_hp > base_hp, "looped boss should have more HP"
        print(f"  {spec.key:8s} ok, peak bullets {peak}")
    print("boss test passed")


def test_stage_sequence():
    """A stage with a midboss runs midboss -> waves -> boss -> loop."""
    random.seed(5)
    for stage in STAGES:
        game, tmp = new_game()
        play = PlayScene(game, stage)
        play.dialogue_enabled = False
        game.push(play)
        drive(game, play)
        d = play.director
        step(game, 5)
        for i, spec in enumerate(stage.bosses):
            assert d.state == WAVES and d.encounter == i, (stage.key, d.state, d.encounter)
            d.summon()
            step(game, 130)
            assert play.boss.spec is spec
            kill_boss(game, play)
            assert d.state == INTERLUDE
            step(game, 4 * 30 + 5)
        assert d.loop == 1 and d.encounter == 0, (stage.key, d.loop, d.encounter)
        print(f"  {stage.key:7s} ok: {' > '.join(b.name.split()[0] for b in stage.bosses)}")
    print("stage test passed")


def test_orbs():
    """The yin-yang orb fairy spawns, fires and dies like the others."""
    random.seed(9)
    game, tmp = new_game(debug=True)
    play = PlayScene(game, STAGES[2])
    play.dialogue_enabled = False
    game.push(play)
    drive(game, play)
    play.handle_event(key(pygame.K_6))
    assert any(e.TYPE == 6 for e in play.enemies)
    step(game, 300)
    assert play.enemy_bullets or play.hud.score > 0
    print("orb test passed")


def test_debug():
    """Debug tools: god mode, spawn keys, tier jump, freeze/step, speed, boss keys."""
    random.seed(2)
    game, tmp = new_game(debug=True)
    play = PlayScene(game, STAGES[0])
    play.dialogue_enabled = False
    game.push(play)
    dbg = play.debug
    assert dbg is not None
    play._read_keys = lambda: play.player.set_input(0, 0)

    play.handle_event(key(pygame.K_F2))
    for t in (1, 2, 3, 4, 5):
        play.handle_event(key(pygame.K_0 + t))
    assert len(play.enemies) == 5
    play.handle_event(key(pygame.K_F3))
    step(game, 400)
    assert play.hud.lives == 3, "god mode should prevent deaths"

    play.handle_event(key(pygame.K_F2))               # god off
    play.player.invincible = 0; play.player._lock = 0
    play.player.rect.center = next(iter(play.enemies)).rect.center
    step(game, 2)
    assert play.hud.lives < 3, "should be vulnerable without god mode"

    play.handle_event(key(pygame.K_RIGHTBRACKET))
    play.handle_event(key(pygame.K_RIGHTBRACKET))
    assert DIFFICULTY_TIERS.index(play.tier) == 2, play.tier
    play.handle_event(key(pygame.K_LEFTBRACKET))
    assert DIFFICULTY_TIERS.index(play.tier) == 1

    # boss keys
    play.handle_event(key(pygame.K_F2))               # god on again
    play.handle_event(key(pygame.K_b))
    assert play.director.state == FIGHT
    step(game, 100)
    phase0 = play.boss.phase_index
    play.handle_event(key(pygame.K_n))
    step(game, 5)
    assert play.boss.phase_index == phase0 + 1, "N should skip a phase"

    play.handle_event(key(pygame.K_F8))
    frames = play.frames
    step(game, 10)
    assert play.frames == frames
    play.handle_event(key(pygame.K_F9))
    step(game, 5)
    assert play.frames == frames + 1
    play.handle_event(key(pygame.K_F8))

    play.handle_event(key(pygame.K_MINUS))
    assert game.fps < 30
    play.handle_event(key(pygame.K_F6))
    play.handle_event(key(pygame.K_F7))
    assert not play.enemy_bullets and not play.enemies
    play.handle_event(key(pygame.K_F5))
    assert play.hud.bombs == 3
    play.handle_event(key(pygame.K_F4))
    for _ in range(3):
        play.bomb = None
        play.player.invincible = 0; play.player._lock = 0
        play.handle_event(key(pygame.K_x))
    assert play.hud.bombs == 3

    play.hud.score = 99999
    game.reset_to(MenuScene(game))
    assert game.fps == 30
    assert not tmp.exists() and game.scores.get("stage1") == 0
    print("debug test passed")


def test_characters():
    """Both characters: shots by power level, homing, piercing, bombs."""
    game, _ = new_game()
    for char in CHARACTERS:
        play = PlayScene(game, STAGES[0], char)
        play.dialogue_enabled = False
        game.push(play)
        assert play.hud.power_level == 1
        play.player.invincible = 0; play.player._lock = 0          # skip the opening rise
        counts = []
        for power in (0, 10, 20, 30, 40):
            play.hud.power = power
            play.player._cooldown = 0
            play.player.set_firing(True)
            volley = play.player.try_shoot(play.hud.power_level)
            assert volley, (char.key, power)
            counts.append(len(volley))
        assert counts == sorted(counts) and counts[-1] > counts[0], counts

        # power pickups, cap and death penalty
        play.update()
        play.hud.power = 38
        play.pickups.add(Pickup(play.player.center, POWER_BIG))
        play.pickups.add(Pickup(play.player.center, POWER_SMALL))
        for pk in play.pickups:
            pk.rect.center = play.player.center
        play.update()
        assert play.hud.power == POWER_MAX, play.hud.power
        play.hud.lose_life()
        assert play.hud.power == POWER_MAX - 10
        play.hud.power = 25
        play.hud.lose_life()
        assert play.hud.power == 25, "below full power a death costs nothing"

        # bombs only clear bullets: a boss under a bomb loses no HP
        play.director.summon()
        boss = play.boss
        play.player.set_firing(False)
        for _ in range(400):
            play.update()
            if boss.state == boss.ACTIVE and not boss.invulnerable:
                break
        hp = boss.phase_hp
        play.bomb = None
        play.player.invincible = 0; play.player._lock = 0
        play._use_bomb()
        assert play.bomb is not None
        y0 = play.player.rect.centery
        play.update()
        assert not play.player.locked and play.player.rect.centery == y0, 'bomb must not move the player'
        for _ in range(70):
            play.update()
            play.draw(game.screen)
        assert 0 <= hp - boss.phase_hp <= 0.15 * hp, (boss.phase_hp, hp)   # a bomb only dents the boss

        # piercing / homing live bullets
        play.player.set_firing(True)
        play.player._cooldown = 0
        play.hud.power = 40
        shots = play.player.try_shoot(4)
        for b in shots:
            play.player_bullets.add(b)
        for _ in range(40):
            play.update()
            play.draw(game.screen)
        game.pop()
    print("character test passed")


def test_dialogue_and_unlock():
    game, _ = new_game()
    play = PlayScene(game, STAGES[1], CHARACTERS[0])      # Stage 2: Hina has lines
    game.push(play)
    play.director.summon()
    assert isinstance(game.scene, DialogueScene), game.scene
    assert play.player.invincible >= 90, "grace period after dialogue"
    n = len(game.scene.script)
    for _ in range(n):
        game.scene.draw(game.screen)
        game.scene.handle_event(key(pygame.K_z))
    assert game.scene is play
    game.reset_to(LevelSelectScene(game, 6))
    assert game.scene.locked(STAGES[6])
    game.scene.draw(game.screen)
    game.scene.handle_event(key(pygame.K_z))
    assert isinstance(game.scene, LevelSelectScene)         # refused
    game.scores.mark_cleared("stage6")
    assert not game.scene.locked(STAGES[6])
    game.scene.handle_event(key(pygame.K_z))
    assert isinstance(game.scene, CharacterSelectScene)
    print("dialogue + unlock test passed")


def test_menu_and_credits():
    game, _ = new_game()
    game.reset_to(MenuScene(game))
    game.scene.draw(game.screen)
    game.scene.handle_event(key(pygame.K_DOWN))
    game.scene.handle_event(key(pygame.K_z))
    assert game.scene.__class__.__name__ == "CreditsScene"
    for _ in range(2000):                       # long enough to scroll through and loop
        game.scene.update()
    game.scene.draw(game.screen)
    game.scene.handle_event(key(pygame.K_ESCAPE))
    assert isinstance(game.scene, MenuScene)
    print("menu + credits test passed")


if __name__ == "__main__":
    test_flow()
    test_all_bosses()
    test_stage_sequence()
    test_orbs()
    test_debug()
    test_characters()
    test_dialogue_and_unlock()
    test_menu_and_credits()
