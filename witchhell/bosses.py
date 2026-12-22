"""The boss fights and the stages that string them together, defined as data.

Each boss is a ``BossSpec`` made of ``Phase`` objects; each phase is a list of
patterns from ``patterns.py`` plus HP, a time limit and a movement mode.

BALANCE NOTES (the original game was brutally hard)
  * Real player damage on a moving boss is ~6-9 HP/s (see _hp), not the 15
    you'd get standing still under it.
  * Every phase has a time limit, so you can survive a hard spell instead of
    beating it. Capturing a spell (no death, no bomb) pays a bonus.
  * Bullet speeds are 1.6-3.6 px/frame (the player moves 8, or ~4.6 focused).
  * Density ramps with the stage: roughly 25-60 bullets alive at stage 1 up to
    ~130 at the final spell. tests/balance_check.py measures this.
"""

from dataclasses import dataclass, replace

from .patterns import Aimed, Burst, Flower, Rain, Ring
from .sprites.boss import BossSpec, Phase


# HP is sized with tests/dps_check.py (perfect aim, immortal): full power should
# need ~35-45% of a phase's time limit, power 10 should barely beat the timer.
POWER_HP_FACTOR = 5.7


def _hp(seconds, stage, phase_no):
    """Phase HP from its time limit. Players deal ~6-9 HP/s to a boss that is
    moving around, so ~4-5.2 HP per second of limit means a phase falls in
    roughly 60-75% of its time when you play well (and times out if you only
    dodge). Later stages / later phases are a bit beefier."""
    return round(seconds * POWER_HP_FACTOR * (3.8 + 0.25 * stage + 0.05 * phase_no) / 5) * 5


def _bonus(stage, tier=0):
    return 800 + 400 * stage + 300 * tier


SHIZUHA = BossSpec(
    key="shizuha", stage=1, name="Shizuha Aki", title="Goddess of Autumn Leaves",
    score=5000,
    phases=(
        Phase("", hp=_hp(30, 1, 0), seconds=30, move="wander", patterns=(
            Aimed(n=3, spread=36, every=26, speed=2.8, style="rice_orange"),
            Rain(n=1, edge="top", every=8, speed=2.2, style="rice_yellow"))),
        Phase("Leaf Sign \"Falling Leaf Dance\"", hp=_hp(35, 1, 1), seconds=35, move="wander",
              bonus=_bonus(1), patterns=(
            Ring(n=10, spin=9, every=40, speed=2.4, style="rice_red"),
            Rain(n=1, edge="top", every=5, speed=2.4, style="rice_yellow"))),
        Phase("Autumn Sign \"Withered Spiral\"", hp=_hp(40, 1, 2), seconds=40, move="hold",
              bonus=_bonus(1, 1), patterns=(
            Ring(n=3, spin=14, every=4, speed=2.6, style="rice_orange"),
            Aimed(n=1, every=40, speed=3.4, style="rice_red"))),
    ),
)

HINA = BossSpec(
    key="hina", stage=2, name="Hina Kagiyama", title="Hidden Goddess of Misfortune",
    score=6000,
    phases=(
        Phase("", hp=_hp(30, 2, 0), seconds=30, move="wander", patterns=(
            Aimed(n=5, spread=50, every=36, speed=2.8, style="charm_magenta"),
            Ring(n=8, spin=11, every=50, speed=2.2, style="orb_purple"))),
        Phase("Misfortune Sign \"Cursed Wheel\"", hp=_hp(35, 2, 1), seconds=35, move="hold",
              bonus=_bonus(2), patterns=(
            Ring(n=4, spin=17, every=8, speed=2.0, style="orb_purple", turn=0.7),)),
        Phase("Curse Sign \"Hex Spiral\"", hp=_hp(40, 2, 2), seconds=40, move="wander", move_period=90,
              bonus=_bonus(2, 1), patterns=(
            Ring(n=3, spin=11, every=6, speed=2.4, style="charm_magenta", turn=-0.5),
            Ring(n=3, spin=-11, offset=60, every=6, speed=2.4, style="charm_red", turn=0.5))),
    ),
)

NITORI = BossSpec(
    key="nitori", stage=3, name="Nitori Kawashiro", title="Kappa Engineer",
    score=7000,
    phases=(
        Phase("", hp=_hp(30, 3, 0), seconds=30, move="wander", patterns=(
            Rain(n=2, edge="top", every=10, speed=2.6, style="orb_blue"),
            Aimed(n=3, spread=30, every=28, speed=3.2, style="capsule_cyan"))),
        Phase("Water Sign \"Flash Flood\"", hp=_hp(35, 3, 1), seconds=35, move="sweep",
              bonus=_bonus(3), patterns=(
            Rain(n=2, edge="top", every=5, speed=2.8, style="orb_blue"),
            Rain(n=1, edge="sides", every=14, speed=2.4, style="capsule_blue"),
            Aimed(n=1, every=45, speed=3.4, style="capsule_cyan"))),
        Phase("Machine Sign \"Kappa Sprinkler\"", hp=_hp(40, 3, 2), seconds=40, move="hold",
              bonus=_bonus(3, 1), patterns=(
            Ring(n=2, spin=23, every=3, speed=2.7, style="ring_cyan"),
            Aimed(n=3, spread=24, every=50, speed=3.3, style="capsule_cyan"))),
        Phase("Super Youkai Warhead \"Full Bloom\"", hp=_hp(45, 3, 3), seconds=45, move="wander",
              move_period=100, bonus=_bonus(3, 2), patterns=(
            Flower(n=24, petals=4, amp=0.45, spin=11, every=38, speed=2.5, style="capsule_blue"),
            Rain(n=1, edge="top", every=8, speed=2.4, style="orb_blue"))),
    ),
)

AYA = BossSpec(
    key="aya", stage=4, name="Aya Shameimaru", title="Tengu Reporter",
    score=8000, bank=(1, (2, 3)),
    phases=(
        Phase("", hp=_hp(30, 4, 0), seconds=30, move="wander", move_period=55, patterns=(
            Aimed(n=5, spread=44, every=26, speed=3.2, style="knife_white"),
            Ring(n=9, spin=7, every=55, speed=2.4, style="star_white"))),
        Phase("Wind Sign \"Tengu Gale\"", hp=_hp(35, 4, 1), seconds=35, move="sweep",
              bonus=_bonus(4), patterns=(
            Rain(n=1, edge="sides", every=5, speed=1.8, accel=0.07, max_speed=4.6,
                 style="knife_white", tilt=25),
            Aimed(n=3, spread=40, every=40, speed=3.0, style="knife_cyan"))),
        Phase("Photo Sign \"Flash Shot\"", hp=_hp(40, 4, 2), seconds=40, move="wander",
              move_period=60, bonus=_bonus(4, 1), patterns=(
            Aimed(n=1, jitter=6, every=9, speed=1.6, accel=0.18, max_speed=6.0, style="knife_cyan"),
            Ring(n=14, spin=6, every=60, speed=2.2, style="rice_cyan"))),
        Phase("Tengu Sign \"Crow Storm\"", hp=_hp(45, 4, 3), seconds=45, move="sweep",
              bonus=_bonus(4, 2), patterns=(
            Burst(n=3, speed_range=(1.8, 3.2), every=4, accel=0.04, max_speed=4.2, style="star_white"),
            Aimed(n=5, spread=60, every=48, speed=3.4, style="knife_white"))),
    ),
)

KANAKO = BossSpec(
    key="kanako", stage=6, name="Kanako Yasaka", title="Goddess of Wind and Lakes",
    score=10000, bank=(1, (1, 2)),
    phases=(
        Phase("", hp=_hp(30, 6, 0), seconds=30, move="wander", patterns=(
            Ring(n=12, spin=8, every=34, speed=2.7, style="ring_red"),
            Aimed(n=3, spread=30, every=30, speed=3.3, style="star_red"))),
        Phase("Divine Sign \"Rising Columns\"", hp=_hp(35, 6, 1), seconds=35, move="sweep", aura="onbashira",
              bonus=_bonus(6), patterns=(
            Rain(n=1, edge="top", every=3, speed=3.2, style="star_orange", tilt=4),
            Aimed(n=5, spread=70, every=42, speed=3.0, style="star_red"))),
        Phase("Forest Sign \"Swaying Boughs\"", hp=_hp(40, 6, 2), seconds=40, move="wander",
              move_period=110, bonus=_bonus(6, 1), patterns=(
            Flower(n=24, petals=5, amp=0.45, spin=7, every=32, speed=2.5, style="ring_red"),
            Aimed(n=1, every=30, speed=3.4, style="star_red"))),
        Phase("Gale Sign \"Roaring Sky\"", hp=_hp(45, 6, 3), seconds=45, move="sweep",
              bonus=_bonus(6, 2), patterns=(
            Rain(n=2, edge="top", every=7, speed=3.5, style="rice_red"),
            Ring(n=10, spin=14, every=45, speed=2.6, style="orb_purple"),
            Aimed(n=1, every=18, speed=3.6, style="star_red"))),
        Phase("Last Spell \"Spiral of Offerings\"", hp=_hp(50, 6, 4), seconds=50, move="hold", aura="kanako_aura",
              bonus=_bonus(6, 4), patterns=(
            Ring(n=4, spin=13, every=6, speed=2.8, style="star_red"),
            Ring(n=3, spin=-17, offset=30, every=6, speed=2.2, style="rice_red"),
            Aimed(n=3, spread=24, every=38, speed=3.4, style="ring_red"))),
    ),
)

MINORIKO = BossSpec(
    key="minoriko", stage=2, name="Minoriko Aki", title="Harvest Goddess",
    score=6500, bank=(1, (1, 2)),
    phases=(
        Phase("", hp=_hp(30, 2, 0), seconds=30, move="wander", patterns=(
            Aimed(n=3, spread=36, every=36, speed=2.7, style="rice_yellow"),
            Ring(n=8, spin=9, every=64, speed=2.2, style="orb_yellow"))),
        Phase("Harvest Sign \"Golden Rain\"", hp=_hp(35, 2, 1), seconds=35, move="sweep",
              bonus=_bonus(2), patterns=(
            Rain(n=2, edge="top", every=10, speed=2.3, style="orb_yellow", tilt=6),
            Aimed(n=3, spread=30, every=46, speed=2.9, style="rice_yellow"))),
        Phase("Grain Sign \"Ripening Spiral\"", hp=_hp(40, 2, 2), seconds=40, move="hold",
              aura="seal", bonus=_bonus(2, 1), patterns=(
            Ring(n=3, spin=19, every=9, speed=2.1, style="rice_yellow"),
            Flower(n=16, petals=4, amp=0.4, spin=5, every=50, speed=2.3, style="orb_yellow"))),
    ),
)

MOMIJI = BossSpec(
    key="momiji", stage=4, name="Momiji Inubashiri", title="White Wolf Sentry",
    score=4500, bank=(0, (0, 1)),
    phases=(
        Phase("", hp=_hp(25, 4, 0), seconds=25, move="wander", move_period=60, patterns=(
            Aimed(n=5, spread=50, every=34, speed=3.0, style="knife_green"),
            Burst(n=2, speed_range=(1.8, 3.0), every=14, style="orb_green"))),
        Phase("Sentry Sign \"Howling Vigil\"", hp=_hp(35, 4, 1), seconds=35, move="sweep",
              aura="seal", bonus=_bonus(4), patterns=(
            Ring(n=10, spin=11, every=15, speed=2.4, style="knife_lime"),
            Aimed(n=1, every=20, speed=3.2, style="rice_lime"))),
    ),
)

SANAE = BossSpec(
    key="sanae", stage=5, name="Sanae Kochiya", title="Shrine Maiden of Miracles",
    score=9000, bank=(1, (2, 3)),
    phases=(
        Phase("", hp=_hp(30, 5, 0), seconds=30, move="wander", patterns=(
            Aimed(n=5, spread=60, every=40, speed=2.8, style="charm_green"),
            Ring(n=10, spin=9, every=50, speed=2.2, style="rice_green"))),
        Phase("Miracle Sign \"Shower of Charms\"", hp=_hp(35, 5, 1), seconds=35, move="sweep",
              bonus=_bonus(5), patterns=(
            Rain(n=2, edge="top", every=12, speed=2.8, style="orb_lime"),
            Aimed(n=3, spread=30, every=45, speed=3.2, style="star_lime"))),
        Phase("Wind Prayer \"Spiral Talisman\"", hp=_hp(40, 5, 2), seconds=40, move="wander",
              move_period=90, aura="seal", bonus=_bonus(5, 1), patterns=(
            Ring(n=3, spin=19, every=10, speed=2.3, style="charm_cyan", turn=0.8),
            Flower(n=20, petals=4, amp=0.4, spin=6, every=40, speed=2.4, style="charm_green"))),
        Phase("Last Rite \"Great Offering\"", hp=_hp(50, 5, 3), seconds=50, move="hold",
              aura="seal", bonus=_bonus(5, 3), patterns=(
            Flower(n=24, petals=6, amp=0.5, spin=5, every=38, speed=2.5, style="star_lime"),
            Ring(n=5, spin=-15, every=13, speed=2.4, style="rice_green"),
            Aimed(n=3, spread=20, every=36, speed=3.4, style="charm_green"))),
    ),
)

KANAKO_EX = BossSpec(
    key="kanako", stage=7, name="Kanako Yasaka", title="Mountain Goddess",
    score=9000, bank=(1, (1, 2)),
    phases=(
        Phase("", hp=_hp(28, 7, 0), seconds=28, move="wander", patterns=(
            Ring(n=8, spin=13, every=12, speed=2.3, style="star_red"),
            Aimed(n=3, spread=30, every=30, speed=3.2, style="ring_purple"))),
        Phase("Pillar Sign \"Four Pillars\"", hp=_hp(35, 7, 1), seconds=35, move="sweep",
              aura="onbashira", bonus=_bonus(7), patterns=(
            Rain(n=2, edge="sides", every=9, speed=3.0, style="rice_magenta"),
            Flower(n=18, petals=3, amp=0.5, spin=9, every=34, speed=2.4, style="star_magenta"))),
        Phase("Divine Wind \"Whirling Heaven\"", hp=_hp(42, 7, 2), seconds=42, move="hold",
              aura="kanako_aura", bonus=_bonus(7, 2), patterns=(
            Ring(n=4, spin=15, every=9, speed=2.6, style="star_magenta"),
            Ring(n=4, spin=-21, offset=40, every=9, speed=2.0, style="rice_magenta"),
            Aimed(n=3, spread=26, every=36, speed=3.4, style="ring_purple"))),
    ),
)

SUWAKO = BossSpec(
    key="suwako", stage=7, name="Suwako Moriya", title="Native God of the Pond",
    score=15000, bank=(1, (2, 3)),
    phases=(
        Phase("", hp=_hp(30, 7, 0), seconds=30, move="wander", patterns=(
            Aimed(n=5, spread=70, every=34, speed=2.9, style="star_yellow"),
            Burst(n=3, speed_range=(1.8, 3.0), every=16, style="rice_green"))),
        Phase("Frog Sign \"Pond Leap\"", hp=_hp(35, 7, 1), seconds=35, move="wander",
              move_period=80, bonus=_bonus(7), patterns=(
            Rain(n=2, edge="top", every=12, speed=3.0, style="orb_lime"),
            Ring(n=10, every=40, speed=2.4, style="orb_lime"))),
        Phase("Curse Sign \"Mossy Whisper\"", hp=_hp(40, 7, 2), seconds=40, move="wander",
              move_period=100, bonus=_bonus(7, 1), patterns=(
            Flower(n=20, petals=6, amp=0.5, spin=8, every=36, speed=2.3, style="star_yellow"),
            Aimed(n=1, every=14, speed=3.6, style="orb_green"),
            Ring(n=3, spin=17, every=12, speed=2.0, style="rice_green", turn=0.9))),
        Phase("Earth Sign \"Muddy Tide\"", hp=_hp(45, 7, 3), seconds=45, move="sweep",
              aura="frog", bonus=_bonus(7, 2), patterns=(
            Rain(n=2, edge="sides", every=13, speed=3.2, style="ring_lime"),
            Rain(n=2, edge="top", every=14, speed=2.8, style="rice_green"),
            Ring(n=10, spin=11, every=46, speed=2.5, style="orb_lime"))),
        Phase("Last Word \"Crown of the Pond\"", hp=_hp(55, 7, 4), seconds=55, move="hold",
              aura="frog", bonus=_bonus(7, 4), patterns=(
            Ring(n=4, spin=12, every=9, speed=2.6, style="orb_green"),
            Ring(n=4, spin=-16, offset=36, every=9, speed=2.2, style="star_yellow", turn=-0.6),
            Flower(n=24, petals=7, amp=0.55, spin=6, every=60, speed=2.4, style="ring_lime"),
            Aimed(n=3, spread=24, every=32, speed=3.5, style="rice_green"))),
    ),
)

BOSSES = (SHIZUHA, MINORIKO, HINA, NITORI, MOMIJI, AYA, SANAE, KANAKO, KANAKO_EX, SUWAKO)

@dataclass(frozen=True)
class StageSpec:
    """A level: fairy waves, then each boss in ``bosses`` in order (a midboss
    first on some stages). ``key`` is the highscore id."""
    key: str
    label: str                      # "Stage 1", "Extra"
    place: str                      # where it takes place
    bosses: tuple
    extra_common: tuple = ()        # extra fairy types mixed in from tier 1 on

    @property
    def boss(self):
        return self.bosses[-1]

    @property
    def name(self):
        return self.boss.name

    @property
    def title(self):
        return self.boss.title


def _midboss(spec, phases):
    """The same character, trimmed to its first ``phases`` attacks."""
    return replace(spec, phases=spec.phases[:phases], score=spec.score // 2)


STAGES = (
    StageSpec("stage1", "Stage 1", "Mountain Foot", (_midboss(SHIZUHA, 2), MINORIKO)),
    StageSpec("stage2", "Stage 2", "Great Forest", (HINA,)),
    StageSpec("stage3", "Stage 3", "Untrodden Valley", (NITORI,), extra_common=(6,)),
    StageSpec("stage4", "Stage 4", "Falling Waters", (MOMIJI, AYA)),
    StageSpec("stage5", "Stage 5", "Shrine Grounds", (SANAE,), extra_common=(6,)),
    StageSpec("stage6", "Stage 6", "Lakeside", (KANAKO,), extra_common=(6,)),
    StageSpec("extra", "Extra", "Inner Sanctum", (KANAKO_EX, SUWAKO), extra_common=(6,)),
)
STAGE_BY_KEY = {s.key: s for s in STAGES}

