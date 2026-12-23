# A Witch’s Hell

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
The in-game **Credits** page (main menu) lists every source. In short: all characters, music themes and art belong to ZUN / Team Shanghai Alice; sprites are from The Spriters Resource (Touhou 10 ~ Mountain of Faith); the title artwork is Touhou fan art via Zerochan.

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
- **Real Touhou presentation**: sprites, portraits, stage art, spell card backdrops and the bitmap font all come from Touhou 10 ~ Mountain of Faith.
- **Ten boss fights** across six stages and a locked Extra stage, with midbosses, timed spell cards, a boss health bar and pre-fight dialogue.
- **Two characters** (Reimu, Marisa) with their own shots, speed, bombs and power levels.
- **Per-stage high scores** that persist between runs (Erase Data on the main menu resets them).
- **Bullet grazing**, spell card capture bonuses and a point value for every pickup.
- **Debug mode** with god mode, hitbox view, boss skipping and game speed control.
- **Full sound effects and music**, plus a Credits page.

# Tutorial

## Menus
Navigate with the arrow keys; **Z** selects, **Esc** goes back.
- **Main menu**: Start, Credits, Erase Data (reset high scores), Quit
- **Start**: pick a stage (Extra unlocks after Stage 6), then a character
- **Pause (Esc)**: Resume, Level Select, Main Menu
- **Game over**: Restart, Level Select, Main Menu

## Movement and shooting
- **Arrow keys** move; hold **Left Shift** to slow down for precise dodging. Your hitbox is the small dot at the centre of the sprite, shown while you are focused.
- **Z** fires. Each character shoots differently when focused and unfocused.

## Lives, bombs and power
- You start with **3 lives** and **2 bombs** (up to 5 lives and 3 bombs). Dying refills your bombs.
- Extra-life and bomb items drop from enemies. At the cap they turn into bonus points.
- **P** items raise your power from 0 to 40, which improves your shot every 10 points. Dying costs power only if you were at full power.
- A bomb clears enemy bullets and gives you a short period of invincibility. Beating a spell card without dying or bombing earns a bonus.
- You are invincible for 3 seconds when a boss dialogue starts, so the talk doesn't cost you a life.

## Scoring
- **Enemies and bosses**: points by enemy type, plus 500 per boss phase and 5000 for a boss.
- **Pickups**: small and big point items, with extra points once lives or bombs are full.
- **Grazing**: bullets that just miss your hitbox earn a point each.
- **Spell cards**: a bonus for capturing one.

## Difficulty
Waves repeat in a loop: waves, boss, a short breather, then the stage again with more boss HP (up to double). The run ends when you run out of lives.

# Important Notes
All images and sounds belong to their respective creators and are credited below.

# Files
- Main-menu music: Bad Apple (Touhou Project arrangement)
- In-game music: It's Going Down Now (Persona 3 Reload), Young Girl A (Siinamota), Kingslayer (Bring Me The Horizon feat. BABYMETAL)
- Sound effects: Touhou Project
- Sprites (enemies, bosses, characters, portraits, bullets, items, stage and spell card art): Touhou 10 ~ Mountain of Faith, ripped by Saigyou R. ([The Spriters Resource](https://www.spriters-resource.com/pc_computer/touhoufuujinrokumountainoffaith/asset/51906/)). All rights belong to ZUN / Team Shanghai Alice. Unofficial fan work.
- Title screen artwork: Touhou fan art via Zerochan (Touhou.full.2136719).
- Menu and in-game font: Touhou 10 Fonts sheet (ripped by Saigyou R.).
- The in-game Credits page lists everything.
