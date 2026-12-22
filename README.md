# A Witch’s Hell

![Header Image](assets/images/title.png)

## Click [here](https://drive.google.com/file/d/1R480CEgUhq2UXVdb8umG6TU9YWjqFYaW/view?usp=sharing) (Gdrive) or [here](https://youtu.be/9jMt8xT-MtA) (Youtube) for Gameplay Demo
A Touhou fan game (bullet hell) developed in Python 3 and pygame-ce by MichaelFirstAC, originally an Algorithm and Programming assignment at BINUS University International Class. It has since been rebuilt as a package and expanded: ten bosses across six stages and an Extra stage, two playable characters, power items, dialogue, and stage art, all from Touhou 10 ~ Mountain of Faith sprites. Attack patterns, spell card names and dialogue are original.

# Screenshots
| | |
|---|---|
| ![Menu](docs/screenshots/menu.png) | ![Stage select](docs/screenshots/stage_select.png) |
| ![Character select](docs/screenshots/character_select.png) | ![Gameplay](docs/screenshots/gameplay.png) |

# Dependencies
- Python 3.9+
- pygame-ce (or pygame)

# Installation
```
pip install -r requirements.txt
python main.py
```

# Stages and bosses
Pressing **Start** opens a stage select, then a character select. Six stages
plus a locked Extra stage (opens once Stage 6 has been cleared), each with its own
highscore and its own location. Some stages open with a midboss, then fairy waves, then the stage boss:

| Stage | Fights | Notes |
|---|---|---|
| 1 Mountain Foot | Shizuha Aki > Minoriko Aki | midboss + boss, the gentle intro |
| 2 Great Forest | Hina Kagiyama | curving curse bullets |
| 3 Untrodden Valley | Nitori Kawashiro | rain, sprinklers, flowers; yin-yang orbs join the waves |
| 4 Falling Waters | Momiji Inubashiri > Aya Shameimaru | accelerating gusts |
| 5 Shrine Grounds | Sanae Kochiya | four phases, spinning seal circle |
| 6 Lakeside | Kanako Yasaka | five phases, pillars and a flower-circle aura |
| Extra Inner Sanctum | Kanako Yasaka > Suwako Moriya | the hard one: frog aura, five phases |

A run is an endless loop: waves, (midboss, waves,) boss, a short breather, then
the stage repeats with +20% boss HP (capped at 2x). It ends when you run out of
lives. Every phase has a time limit, so a hard spell card can be survived
instead of beaten. Beating a spell card without dying or bombing pays a bonus.
All characters, enemies, bullets and effects are cut from the sprite sheet in
`assets/touhou_raw/`; the attack patterns and spell card names are original.

# Characters and power
| | Reimu | Marisa |
|---|---|---|
| Speed | 5.0 (focus /1.35) | 6.4 (focus /1.5) |
| Shot | homing amulets, wide spread; needles join at higher power | focused: narrow piercing bolts, high damage; unfocused: star spread |
| Bomb | slow sealing ring with three orbs, long invincibility | wide beam that follows you for about two seconds |

Bombs erase enemy bullets and scorch whatever they touch for a little damage (a nudge, not a nuke). Fairies and
bosses drop **P** items. Power runs 0-40 (shown in the side panel), each 10
points is a shot level; dying drops 10. Boss HP is sized for about level 2.

Bosses talk before the fight (Z next, X skip; the lines are in
`witchhell/scenes/dialogue.py` if you want to rewrite them). Stages have their own
scrolling backgrounds and spell cards fade in a themed backdrop.

# Debug mode
```
python main.py --debug
```
Press F1 in a run for the hotkey list: god mode, hitbox view, spawn any fairy
(1-6), summon the boss (B), skip a boss phase (N), jump difficulty tier,
freeze / frame-step and game speed. High scores are never saved in debug mode.

# Project layout
```
main.py                 entry point (--debug for developer tools)
witchhell/
  game.py               Game: window, main loop, scene stack
  settings.py           every constant / balance knob
  bosses.py             the ten boss fights and the stages, as data
  patterns.py           reusable bullet patterns (Aimed, Ring, Flower, Rain, Burst)
  director.py           fairy waves -> boss -> breather -> repeat
  debug.py              developer tools
  highscore.py          per-level high scores (data/highscores.json)
  assets.py             cached image, font, sound loading
  characters.py         Reimu / Marisa: speed, shots per power level, bomb type
  scenes/               Menu, Credits, LevelSelect, CharacterSelect, Dialogue, Play, Pause, GameOver
  sprites/              Player, Enemy (+5 subclasses), Boss, Bullet, Pickup, UI
tools/                  slice the ripped sprite sheets into frames and the bitmap font (build_*.py)
tests/smoke_test.py     headless run through every scene, every boss and every stage
tests/balance_check.py  a dodging bot fights every boss (CHAR=marisa POWER=30 python tests/balance_check.py 0.85 [names])
tests/dps_check.py      perfect-aim damage check: how long each phase lasts per power level
tests/wave_check.py     a bot plays the fairy waves and reports enemy / bullet counts
```
Adding a boss = a `BossSpec` in `bosses.py`: pick patterns, set HP and time.

# Credits
The in-game **Credits** page (main menu) lists every source. In short: all characters, music themes and art belong to ZUN / Team Shanghai Alice; sprites are from The Spriters Resource (Touhou 10 ~ Mountain of Faith); the title artwork is fan art whose artist is not identified.

# Controls
- **F11**: Toggle fullscreen (the window is also resizable; it scales without distorting the pixel art).
- **Z**: Fire and select options.
- **Esc**: Pause (or go back in menus).
- **X**: Use a bomb, canceling enemy projectiles (and doing minor damage).
- **Left Shift**: Slow down movement for precision.

# Tips and Tricks

- **Master the Mechanics**: Knowing the hitbox is key—visualize your weak point.
- **Use Focus Mode Wisely**: Activate in tight situations to move with precision, but switch to fast movement for quick pickups.
- **Bomb Strategically**: Use bombs only when you're about to get hit. They serve as an extra life if used effectively.
- **Embrace the Challenge**: Remember, this is a bullet hell game. Dodge, focus, and have fun!

# Features
- **Bullet Hell Mechanics**: Touhou-style gameplay, one-hit small hitbox, and heavy bullet patterns.
- **Endless Survival Mode**: Difficulty increases over time.
- **Frame-Based Mechanics**: Bullet patterns are calculated in degrees.
- **Enhanced Features**: Accurate bomb hitboxes, bullet grazing, difficulty progression with new enemies, and highscore persistence with reset options.
- **Multiple Fire Types**: Distinct player fire modes for different enemy scenarios.
- **Full Animation and Sound Effects**.

# Tutorial

## Menu Options
Navigate with arrow keys; press **Z** to select:
- **Main Menu**: Start Game, Erase Data (reset highscore), Quit
- **Pause Menu (ESC)**: Resume Game, Return to Main Menu
- **Game Over Menu**: Restart Game, Return to Main Menu

## Movement
- **Arrow Keys**: Quick movements for dodging.
- **Left Shift**: Enter Focused Mode for slower, precise movement.

## Game Mechanics
- **Lives**: Two initial lives, with chances for more through pink star drops.
- **Bombs**: One per life, replenished by gray star drops.
- **Fire Modes**: Default mode for spread damage, Focus Mode for concentrated fire.

## Scoring System
- **Enemy Kills**: Points vary by enemy type.
- **Item Drops**: Points for collecting items, with life and bomb caps converting to points.
- **Grazing Bullets**: Near-misses grant points for added risk.

## Increasing Difficulty
- The game grows harder over time with faster spawn rates and more advanced enemies. Difficulty tiers escalate every 30 seconds to 5 minutes with new enemy types and patterns.

# Important Notes
All images and sounds are credited to their respective creators.

# Files
- Main-menu Music: Bad Apple (Project Touhou)
- Background Music: It's going down now (Persona 3 Reload)
- Background Music: Young Girl A (Siinamota)
- Background Music: Kingslayer (Bring Me The Horizon Feat. BabyMetal)

# DO NOTE, ONCE YOU HEAR KINGSLAYER, THE GAME GETS REALLY HARD.

- Sound effects: Project Touhou
- Bullets: Project Touhou
- Player: Project Touhou / Marisa Kirisame
- Background: Project Touhou 
- Enemies: fairies and sunflower fairy from Touhou 10 ~ Mountain of Faith, sprites ripped by Saigyou R. ([The Spriters Resource](https://www.spriters-resource.com/pc_computer/touhoufuujinrokumountainoffaith/asset/51906/)). All rights belong to ZUN / Team Shanghai Alice. Unofficial fan work.
- Boss sprites (coming): Shizuha Aki, Hina Kagiyama, Nitori Kawashiro, Aya Shameimaru, Kanako Yasaka (Mountain of Faith)
- Title screen artwork: Touhou fan art from Zerochan (Touhou.full.2136719), artist not identified. Menu font: Touhou 10 Fonts sheet (ripped by Saigyou R.). The in-game Credits page lists everything.
- Icons: Calamity Icon - Terraria / Calamity Mod / Project Touhou
