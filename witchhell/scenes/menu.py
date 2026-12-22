from functools import lru_cache

import pygame

from .. import assets
from ..settings import SCREEN_H, SCREEN_W
from .base import Scene

ART_OFFSET = 70               # how far into the scaled artwork the window starts
SELECTED = (255, 150, 120)
NORMAL = (215, 215, 225)


@lru_cache(maxsize=None)
def backdrop(gradient=False, dim=0):
    """The title artwork scaled to the window, framed to show most of the
    characters. ``gradient`` darkens the left for the title text; ``dim``
    (0-255) darkens everything, for screens with a lot of text on them."""
    art = assets.opaque_image("ui/title_art")
    scale = SCREEN_H / art.get_height()
    art = pygame.transform.smoothscale(art, (round(art.get_width() * scale), SCREEN_H))
    out = art.subsurface((ART_OFFSET, 0, SCREEN_W, SCREEN_H)).copy()
    shade = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
    if gradient:
        for x in range(SCREEN_W):
            alpha = max(0, round(170 * (1 - x / (SCREEN_W * 0.7))))
            pygame.draw.line(shade, (10, 8, 20, alpha), (x, 0), (x, SCREEN_H))
    if dim:
        shade.fill((10, 8, 20, dim), special_flags=pygame.BLEND_RGBA_MAX)
    out.blit(shade, (0, 0))
    return out


class MenuScene(Scene):
    """Opening screen: key art, the title in the Touhou 10 bitmap font, and a
    small menu. Up / Down / Z, like every other menu."""

    def on_enter(self):
        self.font = assets.bitmap_font()
        self.background = self._build_background()
        self.entries = [("Start", self.start), ("Credits", self.credits),
                        ("Erase Data", self.erase), ("Quit", self.game.quit)]
        self.index = 0
        self.flash = 0
        assets.play_music("Bad Apple Lite.mp3", 0.3)

    @staticmethod
    def _build_background():
        return backdrop(gradient=True)

    def start(self):
        from .levelselect import LevelSelectScene
        self.game.replace(LevelSelectScene(self.game))

    def credits(self):
        from .credits import CreditsScene
        self.game.replace(CreditsScene(self.game))

    def erase(self):
        self.game.scores.reset()
        assets.sound("reset").play()
        self.flash = 45

    def handle_event(self, event):
        if event.type != pygame.KEYDOWN:
            return
        if event.key == pygame.K_UP and self.index > 0:
            self.index -= 1
            assets.sound("select").play()
        elif event.key == pygame.K_DOWN and self.index < len(self.entries) - 1:
            self.index += 1
            assets.sound("select").play()
        elif event.key == pygame.K_z:
            label, callback = self.entries[self.index]
            if callback != self.erase:
                assets.sound("ok").play()
            callback()

    def update(self):
        if self.flash:
            self.flash -= 1

    def draw(self, surface):
        surface.blit(self.background, (0, 0))
        f = self.font
        surface.blit(f.render("A Witch's", 4, (255, 245, 225)), (28, 36))
        surface.blit(f.render("Hell", 4, (255, 120, 90)), (28, 36 + 14 * 4 + 6))
        surface.blit(f.render("A Touhou Fangame", 2, (255, 235, 150)), (30, 36 + 2 * 14 * 4 + 22))
        surface.blit(f.render("by MichaelFirstAC", 1, NORMAL), (32, 36 + 2 * 14 * 4 + 56))

        y = 270
        for i, (label, _) in enumerate(self.entries):
            selected = i == self.index
            text = f.render(("> " if selected else "  ") + label, 2,
                            SELECTED if selected else NORMAL)
            surface.blit(text, (34, y))
            y += 40
        if self.flash:
            surface.blit(f.render("Highscores erased", 1, (255, 235, 150)), (34, SCREEN_H - 56))
        surface.blit(f.render("Z: select    Arrows: move", 1, NORMAL), (34, SCREEN_H - 28))
