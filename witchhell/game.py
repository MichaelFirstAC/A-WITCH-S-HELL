import os

import pygame

from . import assets
from .highscore import HighScores
from .scenes import MenuScene
from .settings import FPS, ROOT, SCREEN_H, SCREEN_W, TITLE


class Game:
    """Owns the window, the main loop and a stack of scenes.

    Scenes never talk to pygame's display directly; they call ``push`` /
    ``pop`` / ``replace`` / ``reset_to`` here to move between screens."""

    def __init__(self, debug=False):
        # Scale the 640x480 canvas with nearest-neighbour, never a blurry filter.
        os.environ.setdefault("SDL_HINT_RENDER_SCALE_QUALITY", "0")
        pygame.mixer.pre_init(44100, -16, 2, 512)   # small buffer = low latency
        pygame.init()
        pygame.mixer.set_num_channels(24)           # fixes dropped sound effects
        self.screen = self._open_window()
        pygame.display.set_caption(TITLE)
        pygame.display.set_icon(
            pygame.transform.smoothscale(assets.image("ui/icon"), (64, 64)))
        self.clock = pygame.time.Clock()
        self.scores = HighScores()
        self.running = True
        self.debug = debug      # enables witchhell.debug tools in the play scene
        self.fps = FPS          # the debug tools can slow this down
        self._scenes = []

    @staticmethod
    def _open_window():
        """Native 640x480 canvas, scaled up by pygame in whole-number steps
        (nearest-neighbour), so pixel art stays sharp and undistorted. The
        window is resizable and letterboxes instead of stretching."""
        try:
            return pygame.display.set_mode(
                (SCREEN_W, SCREEN_H), pygame.SCALED | pygame.RESIZABLE)
        except pygame.error:                # e.g. headless test drivers
            return pygame.display.set_mode((SCREEN_W, SCREEN_H))

    # -- scene stack ------------------------------------------------------
    @property
    def scene(self):
        return self._scenes[-1]

    def push(self, scene):
        self._scenes.append(scene)
        scene.on_enter()

    def pop(self):
        self._scenes.pop().on_exit()

    def replace(self, scene):
        self.pop()
        self.push(scene)

    def reset_to(self, scene):
        """Tear down the whole stack, then start fresh with ``scene``."""
        while self._scenes:
            self.pop()
        self.push(scene)

    def quit(self):
        self.running = False

    # -- main loop --------------------------------------------------------
    def run(self):
        self.push(MenuScene(self))
        while self.running and self._scenes:
            self.clock.tick(self.fps)
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.quit()
                elif event.type == pygame.KEYDOWN and event.key == pygame.K_F11:
                    pygame.display.toggle_fullscreen()
                elif self._scenes:
                    self.scene.handle_event(event)
            if not self._scenes:
                break
            self.scene.update()
            if not self._scenes:
                break
            self.scene.draw(self.screen)
            pygame.display.flip()
        while self._scenes:         # let scenes save state on the way out
            self.pop()
        pygame.quit()
