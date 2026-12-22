"""How hard are the fairy waves? A dodging bot plays the waves before a boss
and reports deaths, enemies and bullets alive.   python tests/wave_check.py [skill] [char]"""
import os, random, sys
from pathlib import Path
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import balance_check as bc
from witchhell import highscore as hs
from witchhell.bosses import STAGES
from witchhell.characters import CHARACTER_BY_KEY
from witchhell.director import WAVES
from witchhell.game import Game
from witchhell.scenes import PlayScene


def waves(stage, skill, seed, char, power):
    random.seed(seed)
    bc.CHAR = char
    game = Game()
    game.scores = hs.HighScores(Path(os.environ.get("TEMP", ".")) / "wave_scores.json")
    play = PlayScene(game, stage, char)
    play.dialogue_enabled = False
    game.push(play)
    play.hud.power = power
    deaths = {"n": 0}
    real = play.hud.lose_life
    def lose():
        deaths["n"] += 1
        real()
        play.hud.lives = 3
    play.hud.lose_life = lose
    def keys():
        dx, dy, focus = bc.choose_move(play, skill)
        play.player.set_input(dx, dy); play.player.set_focus(focus); play.player.set_firing(True)
    play._read_keys = keys
    frames = en = bl = 0
    while play.director.state == WAVES and frames < 120 * 30:
        game.scene.update()
        frames += 1
        en += len(play.enemies); bl += len(play.enemy_bullets)
    return deaths["n"], en / frames, bl / frames, frames / 30


if __name__ == "__main__":
    skill = float(sys.argv[1]) if len(sys.argv) > 1 else 0.85
    char = CHARACTER_BY_KEY[sys.argv[2] if len(sys.argv) > 2 else "reimu"]
    rs = [waves(STAGES[i], skill, 7 + i, char, 20) for i in (0, 2, 4)]
    print("deaths per wave phase %.1f | avg enemies %.1f | avg bullets %.1f | seconds %.0f" %
          tuple(sum(r[k] for r in rs) / len(rs) for k in range(4)))
