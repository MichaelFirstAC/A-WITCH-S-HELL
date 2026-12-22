from functools import lru_cache

import pygame

from .. import assets
from ..settings import (MAX_BOMBS, MAX_LIVES, PANEL_W, PLAYER_START_BOMBS, PLAY_W,
                        POWER_LEVELS, POWER_MAX, POWER_PER_LEVEL, POWER_START, SCREEN_H,
                        TOMATO, WHITE)


def wrap_text(font, text, width):
    """Split ``text`` on spaces into lines no wider than ``width`` pixels (a
    single word longer than that stays on its own line)."""
    lines, line = [], ""
    for word in text.split():
        trial = f"{line} {word}".strip()
        if line and font.size(trial)[0] > width:
            lines.append(line)
            line = word
        else:
            line = trial
    return lines + [line] if line else lines


class Button(pygame.sprite.Sprite):
    """Text label that changes colour when selected. Both renders are cached,
    so selecting costs nothing per frame."""

    def __init__(self, center, text, colour, callback=None, left=False, size=40):
        super().__init__()
        font = assets.font(size)
        self._normal = font.render(text, True, colour)
        self._selected = font.render(text, True, TOMATO)
        self.text = text
        self.callback = callback
        self._left = left               # True: ``center`` is the left-middle anchor
        self.image = self._normal
        self.rect = self._place(center)

    def _place(self, pos):
        return self.image.get_rect(midleft=pos) if self._left else self.image.get_rect(center=pos)

    def set_selected(self, selected):
        anchor = self.rect.midleft if self._left else self.rect.center
        self.image = self._selected if selected else self._normal
        self.rect = self._place(anchor)


class ButtonMenu:
    """A vertical list of buttons driven by Up / Down / Z.

    Replaces the three copy-pasted menu loops of the original game."""

    def __init__(self, entries, colour=WHITE, left=False, size=40):
        """``entries``: iterable of ``(text, (x, y), callback)``."""
        self.buttons = [Button(pos, text, colour, cb, left, size) for text, pos, cb in entries]
        self.group = pygame.sprite.Group(self.buttons)
        self.index = 0
        self._refresh()

    def _refresh(self):
        for i, button in enumerate(self.buttons):
            button.set_selected(i == self.index)

    def handle_event(self, event):
        """Returns "move", "confirm" or None so the scene can play sounds."""
        if event.type != pygame.KEYDOWN:
            return None
        if event.key == pygame.K_UP and self.index > 0:
            self.index -= 1
            self._refresh()
            return "move"
        if event.key == pygame.K_DOWN and self.index < len(self.buttons) - 1:
            self.index += 1
            self._refresh()
            return "move"
        if event.key == pygame.K_z:
            return "confirm"
        return None

    @property
    def selected(self):
        return self.buttons[self.index]

    def draw(self, surface):
        self.group.draw(surface)


PANEL_BG = (43, 43, 43)
LOGO_Y = 244                    # top of the logo area; the debug overlay starts here too


@lru_cache(maxsize=None)
def touhou_logo():
    """The panel logo. Uses ``assets/images/ui/touhou_logo.png`` when present
    (drop the real logo there); otherwise draws a red/white yin-yang orb with
    the title underneath."""
    try:
        img = assets.image("ui/touhou_logo")
        scale = min(176 / img.get_width(), 240 / img.get_height())
        return pygame.transform.smoothscale(
            img, (round(img.get_width() * scale), round(img.get_height() * scale)))
    except (FileNotFoundError, pygame.error):
        pass
    r, big = 44, 4
    s = pygame.Surface((2 * r * big + 8, 2 * r * big + 8), pygame.SRCALPHA)
    c = (s.get_width() // 2, s.get_height() // 2)
    R = r * big
    red, white = (205, 35, 35), (245, 245, 245)
    pygame.draw.circle(s, white, c, R)
    pygame.draw.circle(s, red, c, R, draw_top_left=True, draw_bottom_left=True)
    pygame.draw.circle(s, red, (c[0], c[1] - R // 2), R // 2)
    pygame.draw.circle(s, white, (c[0], c[1] + R // 2), R // 2)
    pygame.draw.circle(s, white, (c[0], c[1] - R // 2), R // 8)
    pygame.draw.circle(s, red, (c[0], c[1] + R // 2), R // 8)
    pygame.draw.circle(s, (20, 20, 20), c, R, 3 * big // 2)
    orb = pygame.transform.smoothscale(s, (s.get_width() // big, s.get_height() // big))
    font = assets.font(40)
    title = font.render("TOUHOU", True, WHITE)
    sub_title = assets.font(24).render("P R O J E C T", True, (205, 35, 35))
    logo = pygame.Surface((176, orb.get_height() + title.get_height() + sub_title.get_height() + 6),
                          pygame.SRCALPHA)
    logo.blit(orb, ((176 - orb.get_width()) // 2, 0))
    logo.blit(title, ((176 - title.get_width()) // 2, orb.get_height() + 2))
    logo.blit(sub_title, ((176 - sub_title.get_width()) // 2,
                          orb.get_height() + title.get_height() + 2))
    return logo


class ScoreTab:
    """Right-hand panel: high score, score, lives and bombs, then the logo.

    The panel is re-rendered only when something changed (the original
    reloaded the PNG from disk and re-rendered every label every frame)."""

    FLASH_FRAMES = 15

    def __init__(self, highscore, lives, bombs, power=POWER_START):
        self.highscore = highscore
        self.score = 0
        self.power = power              # 0..POWER_MAX points; level = power // 10
        self.lives = lives
        self.bombs = bombs
        self.character_key = "reimu"          # set by the play scene (portrait in the panel)
        # Touhou-style stars: red for lives, green for bombs, grey when spent.
        grey = assets.scaled_image("hud/star_grey", 0.7).copy()
        grey.fill((110, 110, 110, 255), special_flags=pygame.BLEND_RGBA_MULT)
        self._life_icons = [grey, assets.scaled_image("hud/star_red", 0.7)]
        self._bomb_icons = [grey, assets.scaled_image("hud/star_green", 0.7)]
        self._font = assets.font(24)
        self._colour = WHITE
        self._flash_timer = self.FLASH_FRAMES
        self.rect = pygame.Rect(PLAY_W, 0, PANEL_W, SCREEN_H)
        self._image = None
        self._key = None

    # -- game events ------------------------------------------------------
    def add_score(self, points):
        self.score += points

    def add_life(self, points_if_full):
        if self.lives < MAX_LIVES:
            self.lives += 1
        else:
            self.score += points_if_full

    def add_bomb(self, points_if_full):
        if self.bombs < MAX_BOMBS:
            self.bombs += 1
        else:
            self.score += points_if_full

    @property
    def power_level(self):
        return min(POWER_LEVELS - 1, self.power // POWER_PER_LEVEL)

    def add_power(self, points, points_if_full=300):
        if self.power >= POWER_MAX:
            self.score += points_if_full
        else:
            self.power = min(POWER_MAX, self.power + points)

    def lose_life(self):
        if self.power >= POWER_MAX:             # only full power costs a level
            self.power = POWER_MAX - POWER_PER_LEVEL
        self.lives = max(0, self.lives - 1)
        if self.lives > 0:          # fresh bombs for the next life
            self.bombs = max(self.bombs, PLAYER_START_BOMBS)

    def use_bomb(self):
        self.bombs -= 1

    # -- per frame --------------------------------------------------------
    def update(self):
        # Beating the record: highscore tracks score and the numbers flash.
        if self.score >= self.highscore:
            self.highscore = self.score
            self._flash_timer -= 1
            if self._flash_timer <= 0:
                self._colour = TOMATO if self._colour == WHITE else WHITE
                self._flash_timer = self.FLASH_FRAMES

        key = (self.score, self.highscore, self.lives, self.bombs, self._colour, self.power)
        if key != self._key:
            self._key = key
            self._render()

    def _render(self):
        image = pygame.Surface((PANEL_W, SCREEN_H))
        image.fill(PANEL_BG)
        pygame.draw.line(image, (70, 70, 70), (0, 0), (0, SCREEN_H), 2)
        lines = (("HIGHSCORE", 10), (f"{self.highscore:010d}", 25),
                 ("SCORE", 50), (f"{self.score:010d}", 65))
        for text, y in lines:
            image.blit(self._font.render(text, True, self._colour), (12, y))
        for text, y in (("LIVES", 92), ("BOMBS", 136)):
            image.blit(self._font.render(text, True, WHITE), (12, y))
        for i in range(MAX_LIVES):
            icon = self._life_icons[1 if self.lives > i else 0]
            image.blit(icon, (12 + 26 * i, 108))
        for i in range(MAX_BOMBS):
            icon = self._bomb_icons[1 if self.bombs > i else 0]
            image.blit(icon, (12 + 26 * i, 152))
        # Power: four segments, each one level, plus the exact number.
        label = "POWER  MAX" if self.power >= POWER_MAX else f"POWER  {self.power / 10:.1f}"
        image.blit(self._font.render(label, True, WHITE), (12, 184))
        for i in range(POWER_LEVELS - 1):
            fill = max(0, min(POWER_PER_LEVEL, self.power - i * POWER_PER_LEVEL))
            box = pygame.Rect(12 + 44 * i, 202, 40, 10)
            pygame.draw.rect(image, (30, 30, 30), box)
            pygame.draw.rect(image, (255, 120, 90) if self.power < POWER_MAX else (255, 215, 90),
                             (box.x, box.y, round(box.w * fill / POWER_PER_LEVEL), box.h))
            pygame.draw.rect(image, (200, 200, 200), box, 1)
        name = "REIMU" if self.character_key == "reimu" else "MARISA"
        image.blit(self._font.render(name, True, (255, 235, 150)), (12, 218))
        logo = touhou_logo()
        image.blit(logo, ((PANEL_W - logo.get_width()) // 2,
                          LOGO_Y + (SCREEN_H - LOGO_Y - logo.get_height()) // 2))
        self._image = image

    def draw(self, surface):
        if self._image is None:
            self.update()
        surface.blit(self._image, self.rect)


class BossBar:
    """Boss health along the top of the playfield: name, phase HP, remaining
    phase pips, countdown and the spell card name."""

    X, W, Y, H = 24, 392, 34, 6

    def __init__(self):
        self._font = assets.font(24)
        self._name_cache = {}

    def _text(self, text, colour):
        key = (text, colour)
        if key not in self._name_cache:
            self._name_cache[key] = self._font.render(text, True, colour)
        return self._name_cache[key]

    def draw(self, surface, boss):
        spec = boss.spec
        surface.blit(self._text(spec.name, WHITE), (self.X, 10))
        frac = max(0.0, boss.phase_hp / boss.phase_max_hp)
        pygame.draw.rect(surface, (40, 20, 20), (self.X, self.Y, self.W, self.H))
        colour = (255, 215, 90) if boss.phase.name else (240, 80, 80)
        if boss.state == boss.ACTIVE:
            pygame.draw.rect(surface, colour, (self.X, self.Y, round(self.W * frac), self.H))
        pygame.draw.rect(surface, WHITE, (self.X - 1, self.Y - 1, self.W + 2, self.H + 2), 1)
        for i in range(boss.phases_left):               # one pip per phase to go
            pygame.draw.circle(surface, (255, 215, 90), (self.X + self.W - 6 - 14 * i, 19), 4)
        seconds = max(0, boss.time_left // 30)
        timer = self._text(f"{seconds:02d}", WHITE if seconds > 10 else TOMATO)
        surface.blit(timer, (self.X + self.W - timer.get_width() - 14 * boss.phases_left - 8, 10))
        if boss.phase.name and boss.state == boss.ACTIVE:
            y = self.Y + 9
            for part in wrap_text(self._font, boss.phase.name, self.W - 60):
                text = self._text(part, (255, 235, 150))
                surface.blit(text, (self.X + self.W - text.get_width(), y))
                y += text.get_height() + 2


class Banner:
    """Short centred announcements ("Boss name", spell card captured, ...)."""

    def __init__(self):
        self._items = []        # [surfaces, frames_left, total_frames, y]
        self._big = assets.font(40)
        self._small = assets.font(24)

    def show(self, title, subtitle="", frames=90, y=150, colour=WHITE):
        limit = PLAY_W - 40                 # long spell names wrap instead of clipping
        lines = [self._big.render(t, True, colour) for t in wrap_text(self._big, title, limit)]
        if subtitle:
            lines += [self._small.render(t, True, (255, 235, 150))
                      for t in wrap_text(self._small, subtitle, limit)]
        # Never draw on top of an announcement that is still up: slide below it.
        height = sum(line.get_height() + 2 for line in lines)
        moved = True
        while moved:
            moved = False
            for other_lines, _, _, other_y in self._items:
                other_h = sum(line.get_height() + 2 for line in other_lines)
                if y < other_y + other_h and other_y < y + height:
                    y = other_y + other_h + 6
                    moved = True
        self._items.append([lines, frames, frames, y])

    def update(self):
        for item in self._items:
            item[1] -= 1
        self._items = [i for i in self._items if i[1] > 0]

    def draw(self, surface):
        for lines, left, total, y in self._items:
            alpha = 255 if left > 20 else round(255 * left / 20)
            for line in lines:
                line.set_alpha(alpha)
                surface.blit(line, ((PLAY_W - line.get_width()) // 2, y))
                y += line.get_height() + 2
