import pygame

from .. import assets
from ..characters import CHARACTERS
from ..settings import GREY, SCREEN_H, SCREEN_W, TOMATO, WHITE
from .base import Scene
from .dialogue import _wrap


class CharacterSelectScene(Scene):
    """Pick Reimu or Marisa for the chosen stage. Left / Right to switch."""

    def __init__(self, game, stage, selected=0):
        super().__init__(game)
        self.stage = stage
        self.index = selected

    def on_enter(self):
        self._title = assets.font(40).render("SELECT CHARACTER", True, WHITE)
        self._font = assets.font(24)
        self._big = assets.font(40)
        self._faces = {}

    @property
    def character(self):
        return CHARACTERS[self.index]

    def _face(self, key):
        if key not in self._faces:
            img = assets.image(f"faces/{key}_0")
            scale = 270 / img.get_height()
            self._faces[key] = pygame.transform.smoothscale(
                img, (round(img.get_width() * scale), 270))
        return self._faces[key]

    def start(self):
        from .play import PlayScene
        pygame.mixer.music.stop()
        self.game.replace(PlayScene(self.game, self.stage, self.character))

    def back(self):
        from .levelselect import LevelSelectScene
        from ..bosses import STAGES
        self.game.replace(LevelSelectScene(self.game, STAGES.index(self.stage)))

    def handle_event(self, event):
        if event.type != pygame.KEYDOWN:
            return
        if event.key in (pygame.K_LEFT, pygame.K_UP) and self.index > 0:
            self.index -= 1
            assets.sound("select").play()
        elif event.key in (pygame.K_RIGHT, pygame.K_DOWN) and self.index < len(CHARACTERS) - 1:
            self.index += 1
            assets.sound("select").play()
        elif event.key == pygame.K_z:
            assets.sound("ok").play()
            self.start()
        elif event.key in (pygame.K_ESCAPE, pygame.K_x):
            assets.sound("select").play()
            self.back()

    def draw(self, surface):
        from .menu import backdrop
        surface.blit(backdrop(dim=200), (0, 0))
        surface.blit(self._title, (30, 24))
        sub = self._font.render(f"{self.stage.label}  {self.stage.place}", True, GREY)
        surface.blit(sub, (30, 62))

        for i, char in enumerate(CHARACTERS):
            face = self._face(char.key)
            x = 30 + i * 205
            chosen = i == self.index
            tint = face.copy()
            if not chosen:
                tint.fill((90, 90, 90), special_flags=pygame.BLEND_RGB_MULT)
            surface.blit(tint, (x, 100))
            name = self._big.render(char.name.split()[0], True, TOMATO if chosen else GREY)
            surface.blit(name, (x + 10, 380))
            if chosen:
                pygame.draw.rect(surface, TOMATO, (x - 6, 94, face.get_width() + 12, 282), 2)

        char = self.character
        x, y = 450, 100
        surface.blit(self._font.render(char.title, True, (255, 235, 150)), (x, y))
        y += 36
        for text in char.blurb:
            for line in _wrap(self._font, text, SCREEN_W - x - 12):
                surface.blit(self._font.render(line, True, WHITE), (x, y))
                y += 24
            y += 10
        surface.blit(self._font.render("Z: start   Esc: back", True, GREY), (30, SCREEN_H - 40))
