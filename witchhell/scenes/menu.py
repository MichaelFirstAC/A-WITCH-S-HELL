from .. import assets
from ..settings import GREY, SCREEN_H, SCREEN_W
from ..sprites import ButtonMenu
from .base import Scene


class MenuScene(Scene):
    def on_enter(self):
        self.background = assets.opaque_image("title")
        self.menu = ButtonMenu([
            ("Start", (SCREEN_W - 50, SCREEN_H - 120), self.start),
            ("Erase Data", (SCREEN_W - 85, SCREEN_H - 80), self.erase),
            ("Quit", (SCREEN_W - 40, SCREEN_H - 40), self.game.quit),
        ], colour=GREY)
        assets.play_music("Bad Apple Lite.mp3", 0.3)

    def start(self):
        from .levelselect import LevelSelectScene
        self.game.replace(LevelSelectScene(self.game))

    def erase(self):
        self.game.scores.reset()
        assets.sound("reset").play()

    def handle_event(self, event):
        result = self.menu.handle_event(event)
        if result == "move":
            assets.sound("select").play()
        elif result == "confirm":
            if self.menu.selected.callback != self.erase:
                assets.sound("ok").play()
            self.menu.selected.callback()

    def draw(self, surface):
        surface.blit(self.background, (0, 0))
        self.menu.draw(surface)
