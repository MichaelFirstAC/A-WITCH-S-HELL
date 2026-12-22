import pygame

from .. import assets
from ..settings import PLAY_H, PLAY_W
from ..sprites import ButtonMenu
from .base import Scene


class OverlayScene(Scene):
    """Dimmed freeze-frame of the playfield with a title image and a menu.

    Pause and Game Over are both just configurations of this; the scene
    underneath is left untouched on the stack so resuming is a plain pop."""

    TITLE_IMAGE = ""

    def __init__(self, game, spec, character):
        super().__init__(game)
        self.spec = spec
        self.character = character
        self.snapshot = game.screen.copy()
        dim = pygame.Surface((PLAY_W, PLAY_H))
        dim.fill((50, 50, 50))
        self.snapshot.blit(dim, (0, 0), special_flags=pygame.BLEND_RGB_SUB)
        title = assets.image(self.TITLE_IMAGE)
        self.snapshot.blit(title, ((PLAY_W - title.get_width()) // 2, PLAY_H - 300))
        cx = PLAY_W // 2
        self.menu = ButtonMenu([(text, (cx, PLAY_H - 200 + 50 * i), cb)
                                for i, (text, cb) in enumerate(self.options())])

    def options(self):
        """Return a list of ``(label, callback)``."""
        raise NotImplementedError

    def handle_event(self, event):
        result = self.menu.handle_event(event)
        if result == "move":
            assets.sound("select").play()
        elif result == "confirm":
            assets.sound("ok").play()
            self.menu.selected.callback()

    def draw(self, surface):
        surface.blit(self.snapshot, (0, 0))
        self.menu.draw(surface)


class PauseScene(OverlayScene):
    TITLE_IMAGE = "ui/paused"

    def options(self):
        return [("Resume", self.resume), ("Level Select", self.to_levels),
                ("Main Menu", self.to_menu)]

    def on_enter(self):
        assets.sound("pause").play()
        pygame.mixer.music.pause()

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.resume()
        else:
            super().handle_event(event)

    def resume(self):
        pygame.mixer.music.unpause()
        self.game.pop()

    def to_menu(self):
        from .menu import MenuScene
        self.game.reset_to(MenuScene(self.game))

    def to_levels(self):
        from .levelselect import LevelSelectScene
        from ..bosses import STAGES
        self.game.reset_to(LevelSelectScene(self.game, STAGES.index(self.spec)))


class GameOverScene(OverlayScene):
    TITLE_IMAGE = "ui/game_over"

    def options(self):
        return [("Restart?", self.restart), ("Level Select", self.to_levels),
                ("Main Menu", self.to_menu)]

    def restart(self):
        from .play import PlayScene
        self.game.reset_to(PlayScene(self.game, self.spec, self.character))

    def to_levels(self):
        from .levelselect import LevelSelectScene
        from ..bosses import STAGES
        self.game.reset_to(LevelSelectScene(self.game, STAGES.index(self.spec)))

    def to_menu(self):
        from .menu import MenuScene
        self.game.reset_to(MenuScene(self.game))
