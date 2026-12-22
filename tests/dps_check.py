"""Best-case damage check: the player sits under the boss, focused, immortal.
Prints how long each phase lasts compared with its time limit, per power level.

Run:  python tests/dps_check.py [boss,boss] [power,power]
"""
import os
import random
import sys
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pygame

from witchhell import highscore as hs
from witchhell.bosses import BOSSES, StageSpec
from witchhell.characters import CHARACTERS
from witchhell.director import FIGHT
from witchhell.game import Game
from witchhell.scenes import PlayScene
from witchhell.settings import FPS


def run(spec, char, power):
    random.seed(1)
    game = Game()
    game.scores = hs.HighScores(Path(os.environ.get("TEMP", ".")) / "dps_scores.json")
    play = PlayScene(game, StageSpec("dps", "D", "D", (spec,)), char)
    play.dialogue_enabled = False
    game.push(play)
    play.hud.power = power
    play.player._lock = 0
    play._read_keys = lambda: None
    play.director.summon()
    times, last, start, frames = [], None, 0, 0
    while play.director.state == FIGHT and frames < 300 * FPS:
        play.player.invincible = 99
        boss = play.boss
        if boss:
            play.player.rect.centerx = int(boss.pos.x)
            play.player.rect.centery = min(430, int(boss.pos.y) + 190)
        play.player.set_focus(True)
        play.player.set_firing(True)
        play.hitbox.update()
        before = boss.phase_index if boss else None
        play.update()
        frames += 1
        if boss and boss.state == boss.ACTIVE:
            if boss.phase_index != last:
                if last is not None:
                    times.append((boss.spec.phases[last].seconds, (frames - start) / FPS))
                last, start = boss.phase_index, frames
    return times


def main():
    names = sys.argv[1].split(",") if len(sys.argv) > 1 else ["shizuha", "nitori", "sanae"]
    powers = [int(p) for p in sys.argv[2].split(",")] if len(sys.argv) > 2 else [10, 20, 30, 40]
    for spec in BOSSES:
        if spec.key not in names:
            continue
        for char in CHARACTERS:
            for pw in powers:
                t = run(spec, char, pw)
                ratio = sum(u / s for s, u in t) / max(1, len(t))
                print(f"{spec.key:9s}{char.key:7s}power {pw:2d}: "
                      + "  ".join(f"{u:4.0f}/{s}" for s, u in t) + f"   avg {ratio:.0%} of limit")


if __name__ == "__main__":
    main()
