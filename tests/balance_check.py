"""Balance report: a simple dodging bot fights every boss for real.

The bot is a greedy lookahead dodger with perfect reactions but no planning,
so treat it as a rough stand-in for an average player: if it dies a lot, a
human will too. Run:  python tests/balance_check.py [bot_skill]

bot_skill < 1 makes it worse (random mistakes), e.g. 0.6.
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
from witchhell.director import FIGHT
from witchhell.game import Game
from witchhell.scenes import PlayScene
from witchhell.characters import CHARACTER_BY_KEY
from witchhell.settings import FPS, PLAY_H, PLAY_W

CHAR = CHARACTER_BY_KEY[os.environ.get("CHAR", "reimu")]
POWER = int(os.environ.get("POWER", "30"))      # power points the bot arrives with

DIRS = [(dx, dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)]


def choose_move(play, skill):
    p = play.player
    pos = pygame.Vector2(p.rect.center)
    bullets = [(pygame.Vector2(b.rect.center), b.vel) for b in play.enemy_bullets
               if abs(b.rect.centerx - pos.x) < 140 and abs(b.rect.centery - pos.y) < 140]
    boss = play.boss
    foes = [e.rect.center for e in play.enemies]
    best, best_cost = (0, 0, False), 1e18
    for focus in (False, True):
        speed = CHAR.speed / (CHAR.slowdown if focus else 1)
        for dx, dy in DIRS:
            v = pygame.Vector2(dx, dy)
            if dx and dy:
                v *= 0.7071
            v *= speed
            cost = 0.0
            for k in range(1, 7):
                q = pos + v * k
                q.x = max(8, min(PLAY_W - 8, q.x))
                q.y = max(8, min(PLAY_H - 8, q.y))
                for bp, bv in bullets:
                    d = (bp + bv * k - q).length()
                    if d < 26:
                        cost += (26 - d) ** 2 / k
                for fx, fy in foes:
                    if abs(fx - q.x) < 30 and abs(fy - q.y) < 30:
                        cost += 80
            end = pos + v * 6
            # prefer staying low and under the boss so shots connect
            target_x = boss.pos.x if boss else PLAY_W / 2
            cost += 0.004 * abs(end.x - target_x) + 0.003 * abs(end.y - 400)
            cost += 0.6 if (dx or dy) else 0
            if focus and not (boss and abs(pos.x - boss.pos.x) < 30):
                cost += 0.5
            if cost < best_cost:
                best, best_cost = (dx, dy, focus), cost
    if random.random() > skill:                      # human error
        return random.choice([(*d, False) for d in DIRS])
    return best


def fight(spec, skill, seed):
    random.seed(seed)
    game = Game()
    game.scores = hs.HighScores(Path(os.environ.get("TEMP", ".")) / "balance_scores.json")
    play = PlayScene(game, StageSpec("bal_" + spec.key, "Bal", "Bal", (spec,)), CHAR)
    play.dialogue_enabled = False
    game.push(play)
    play.hud.power = POWER
    deaths = {"n": 0}
    real_lose = play.hud.lose_life

    def lose():
        deaths["n"] += 1
        real_lose()
        play.hud.lives = 3
    play.hud.lose_life = lose

    def keys():
        dx, dy, focus = choose_move(play, skill)
        play.player.set_input(dx, dy)
        play.player.set_focus(focus)
        play.player.set_firing(True)
    play._read_keys = keys

    play.director.summon()
    frames = peak = total = samples = captured = spells = 0
    last_phase, phase_start, phase_log = None, 0, []
    while play.director.state == FIGHT and frames < 200 * FPS:
        before = play.boss.phase_index if play.boss else None
        game.scene.update()
        frames += 1
        n = len(play.enemy_bullets)
        peak = max(peak, n)
        if n:
            total += n
            samples += 1
        # bomb when a death is imminent: a human has this panic button
        if play.bomb is None and play.hud.bombs and play.player.vulnerable:
            hit = play.hitbox.hit_rect.inflate(16, 16)
            if any(hit.colliderect(b.rect) for b in play.enemy_bullets):
                play.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_x))
                deaths["bombs"] = deaths.get("bombs", 0) + 1
        boss = play.boss
        if boss and boss.state == boss.ACTIVE:
            key = boss.phase_index
            if key != last_phase:
                last_phase, phase_start = key, frames
                phase_log.append([boss.phase.seconds, 0.0])
            phase_log[-1][1] = (frames - phase_start) / FPS
    won = play.director.loop >= 1
    return dict(won=won, seconds=frames / FPS, deaths=deaths["n"],
                bombs=deaths.get("bombs", 0), peak=peak,
                avg=total / max(1, samples), phases=len(spec.phases),
                hp=sum(p.hp for p in spec.phases), phase_log=phase_log)


def main():
    skill = float(sys.argv[1]) if len(sys.argv) > 1 else 1.0
    runs = 3
    print(f"{CHAR.name}, power {POWER}, bot skill {skill}, {runs} runs per boss "
          f"(lives are topped up so deaths are counted; bombs = panic bombs used from the real stock)\n")
    print(f"{'boss':9s}{'clear':>7s}{'time s':>8s}{'deaths':>8s}{'bombs':>7s}{'peak':>6s}{'avg':>6s}{'totalHP':>9s}")
    only = sys.argv[2].split(",") if len(sys.argv) > 2 else None
    for i, spec in enumerate(BOSSES):
        if only and spec.name.split()[0].lower() + ("_ex" if i == 8 else "") not in only:
            continue
        rs = [fight(spec, skill, 100 + i) for i in range(runs)]
        avg = lambda k: sum(r[k] for r in rs) / runs
        wins = sum(r["won"] for r in rs)
        used = [f"{sum(r['phase_log'][i][1] for r in rs if i < len(r['phase_log'])) / runs:.0f}/{spec.phases[i].seconds}"
                for i in range(len(spec.phases))]
        print(f"{spec.key[:7] + ('-ex' if spec.stage == 7 and spec.key == 'kanako' else ''):10s}{wins}/{runs}{avg('seconds'):8.0f}{avg('deaths'):8.1f}"
              f"{avg('bombs'):7.1f}{max(r['peak'] for r in rs):6d}{avg('avg'):6.0f}{rs[0]['hp']:9d}   phases s used/limit: " + " ".join(used))


if __name__ == "__main__":
    main()
