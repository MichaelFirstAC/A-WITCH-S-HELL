import pygame

from .. import assets
from ..settings import SCREEN_H, SCREEN_W
from .base import Scene

HEAD = (255, 235, 150)
BODY = (230, 230, 238)
DIM = (170, 170, 185)

# (heading, [lines]) - plain text; edit freely.
SECTIONS = [
    ("A WITCH'S HELL", [
        "Created by MichaelFirstAC",
        "Originally an AlgoProg final project at BINUS.",
    ]),
    ("TOUHOU PROJECT", [
        "All characters, music themes and game art belong to",
        "ZUN / Team Shanghai Alice.",
        "This is an unofficial, non-commercial fan work.",
    ]),
    ("SPRITES", [
        "Touhou 10 ~ Mountain of Faith sprite sheets",
        "from The Spriters Resource.",
        "Enemies, bosses, characters, portraits, objects,",
        "backgrounds, spell card art and the bitmap font.",
        "Fonts sheet ripped by Saigyou R.",
    ]),
    ("ARTWORK", [
        "Title screen: Touhou fan art from Zerochan",
        "(Touhou.full.2136719). Artist not identified;",
        "contact the author if you know who to credit.",
        "Touhou Project logo: official series logo.",
    ]),
    ("MUSIC", [
        "Menu: Bad Apple (Touhou Project arrangement)",
        "It's Going Down Now - Persona 3 Reload",
        "Young Girl A - Siinamota",
        "Kingslayer - Bring Me The Horizon ft. BABYMETAL",
    ]),
    ("SOUND EFFECTS", ["Touhou Project"]),
    ("TOOLS", ["Python and pygame-ce"]),
    ("THANK YOU FOR PLAYING", []),
]


class CreditsScene(Scene):
    """Auto-scrolling credits. Up / Down scroll, Esc / X / Z go back."""

    SPEED = 0.8

    def on_enter(self):
        self.font = assets.bitmap_font()
        self.pos = float(SCREEN_H)
        self.manual = 0
        self.lines = self._layout()
        self.height = self.lines[-1][1] + 40 if self.lines else 0
        self.art = None

    def _layout(self):
        lines, y = [], 0
        lines.append(("CREDITS", y, 3, HEAD))
        y += 14 * 3 + 36
        for heading, body in SECTIONS:
            lines.append((heading, y, 2, HEAD))
            y += 14 * 2 + 10
            for text in body:
                lines.append((text, y, 1, BODY))
                y += 14 + 8
            y += 26
        return lines

    def back(self):
        from .menu import MenuScene
        self.game.replace(MenuScene(self.game))

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key in (pygame.K_ESCAPE, pygame.K_x, pygame.K_z):
            assets.sound("select").play()
            self.back()

    def update(self):
        keys = pygame.key.get_pressed()
        self.pos -= self.SPEED + 4 * (keys[pygame.K_DOWN] - keys[pygame.K_UP])
        self.pos = min(self.pos, float(SCREEN_H))
        if self.pos + self.height < 0:                     # finished: loop back
            self.pos = float(SCREEN_H)

    def draw(self, surface):
        surface.fill((12, 12, 24))
        for text, y, scale, colour in self.lines:
            top = self.pos + y
            if -60 < top < SCREEN_H:
                img = self.font.render(text, scale, colour)
                surface.blit(img, ((SCREEN_W - img.get_width()) // 2, top))
        pygame.draw.rect(surface, (12, 12, 24), (0, SCREEN_H - 30, SCREEN_W, 30))
        hint = self.font.render("Esc / Z: back    Up / Down: scroll", 1, DIM)
        surface.blit(hint, ((SCREEN_W - hint.get_width()) // 2, SCREEN_H - 20))
