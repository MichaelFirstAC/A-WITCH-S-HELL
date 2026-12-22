"""Game-wide constants. Tweak gameplay numbers here instead of hunting them
down in sprite code."""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
DATA_DIR = ROOT / "data"
HIGHSCORE_FILE = DATA_DIR / "highscores.json"

TITLE = "A WITCH'S HELL"
FPS = 30

SCREEN_W, SCREEN_H = 640, 480
PANEL_W = 200                       # score panel on the right
PLAY_W = SCREEN_W - PANEL_W         # playfield width
PLAY_H = SCREEN_H

WHITE = (255, 255, 255)
GREY = (166, 166, 166)
TOMATO = (255, 99, 71)

# --- player --------------------------------------------------------------
PLAYER_SPEED = 5.5
PLAYER_FOCUS_SLOWDOWN = 1.3
PLAYER_INVINCIBLE_FRAMES = 110
PLAYER_RESPAWN_LOCK_FRAMES = 50     # input locked while rising from below
PLAYER_RESPAWN_RISE = 5
PLAYER_START_LIVES = 3
PLAYER_START_BOMBS = 2              # also refilled to this after every death
POWER_LEVELS = 5                    # shot levels 0-4
POWER_PER_LEVEL = 10                # power points per level
POWER_MAX = (POWER_LEVELS - 1) * POWER_PER_LEVEL    # 40
POWER_START = 10                    # begin at level 1
MAX_LIVES = 5
MAX_BOMBS = 3
PLAYER_SCALE = 0.7                  # player, hitbox dot and shots are drawn smaller
HITBOX_SHRINK = -8                  # hitbox dot is ~10px at 0.7 scale, real hit area 2px
GRAZE_SHRINK = (-4, -8)
GRAZE_COOLDOWN = 10                 # frames before the same bullet can graze again
PLAYER_BULLET_DAMAGE = 2            # 0.5 very hard, 1 medium, 2 easy, 3 very easy

# --- bomb ----------------------------------------------------------------
BOMB_START_RADIUS = 10
BOMB_GROWTH = 15                    # radius px per frame
BOMB_MAX_RADIUS = 700

# --- scoring -------------------------------------------------------------
SCORE_GRAZE = 1
SCORE_ENEMY = {1: 30, 2: 35, 3: 50, 4: 10, 5: 15, 6: 20}   # by enemy type
SCORE_PICKUP_SMALL = 5
SCORE_PICKUP_BIG = 10
SCORE_LIFE_AT_CAP = 100
SCORE_BOMB_AT_CAP = 50

# --- fairy waves ---------------------------------------------------------
# Tiers are indexed by time since the current wave started (they reset after
# every boss). (start frame, enhanced_limit, common_limit, common_interval,
# enhanced_interval, common_types, enhanced_types)
DIFFICULTY_TIERS = [
    (0,          1, 3, 120, 300, (4, 5), (1,)),
    (FPS * 20,   2, 4, 100, 270, (4, 5), (1, 2)),
    (FPS * 40,   2, 5,  90, 240, (4, 5), (1, 2, 3)),
]

# --- boss fights -----------------------------------------------------------
FIRST_BOSS_SECONDS = 35             # fairy waves before the first boss arrives
LOOP_BOSS_SECONDS = 40              # waves between repeat fights
NEXT_ENCOUNTER_SECONDS = 25         # waves between a midboss and the stage boss
BOSS_INTERLUDE_SECONDS = 4          # breather after a boss falls
BOSS_ENTER_FRAMES = 60              # fly-in, invulnerable and harmless
BOSS_BREAK_FRAMES = 40              # pause between phases
BOSS_HP_PER_LOOP = 0.2              # +20% boss HP each time you beat the level
BOSS_HP_MAX_MULT = 2.0
BOSS_BULLET_SCALE = 0.7
ENEMY_HP_FACTOR = 2.2                # fairy HP multiplier (shots got stronger with power)
BOMB_BOSS_DAMAGE = 0.25               # HP per frame while a bomb overlaps the boss (a nudge, not a nuke)
BOMB_ENEMY_DAMAGE = 0.5              # same for fairies
SHOT_SCALE = 1.25                   # for the small shapes in assets/images/shots
PATTERN_DENSITY = 1.15              # boss bullets per volley vs. the original counts (1.0)
SCORE_BOSS_PHASE_CLEAR = 500
SCORE_BOSS_DEFEAT = 5000
