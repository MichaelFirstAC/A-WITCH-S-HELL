import pygame

from .. import assets
from ..bosses import STAGES
from ..settings import GREY, PLAY_H, SCREEN_H, SCREEN_W, WHITE
from ..sprites import ButtonMenu
from .base import Scene


def _spell_cards(stage):
    return sum(1 for boss in stage.bosses for p in boss.phases if p.name)


class LevelSelectScene(Scene):
    """One entry per stage. Shows the stage boss and that stage's record."""

    def __init__(self, game, selected=0):
        super().__init__(game)
        self._start_index = selected

    def on_enter(self):
        self.menu = ButtonMenu([
            (self._label(st), (30, 84 + 40 * i), (lambda st=st: self.play(st)))
            for i, st in enumerate(STAGES)], colour=GREY, left=True)
        self.menu.index = self._start_index
        self.menu._refresh()
        self._portraits = {}
        self._title = assets.font(40).render("SELECT STAGE", True, WHITE)
        self._small = assets.font(24)

    def locked(self, stage):
        """Extra opens once Stage 6 has been cleared (always open in debug mode)."""
        return stage.key == "extra" and not (self.game.debug
                                             or self.game.scores.is_cleared("stage6"))

    def _label(self, stage):
        return f"{stage.label}  {'???' if self.locked(stage) else stage.place}"

    def play(self, stage):
        if self.locked(stage):
            assets.sound("select").play()
            return
        from .charselect import CharacterSelectScene
        self.game.replace(CharacterSelectScene(self.game, stage))

    def back(self):
        from .menu import MenuScene
        self.game.replace(MenuScene(self.game))

    @property
    def spec(self):
        return STAGES[self.menu.index]

    def _portrait(self, key):
        """Artwork if ``portraits/<key>.png`` exists, else the boss sprite
        blown up (nearest-neighbour keeps the pixel art crisp)."""
        if key not in self._portraits:
            try:
                for folder in ("portraits/", "faces/"):
                    try:
                        img = assets.image(f"{folder}{key}" + ("_0" if folder == "faces/" else ""))
                        break
                    except (FileNotFoundError, pygame.error):
                        img = None
                if img is None:
                    raise FileNotFoundError(key)
                scale = (SCREEN_H - 30) / img.get_height()
                img = pygame.transform.smoothscale(
                    img, (round(img.get_width() * scale), round(img.get_height() * scale)))
            except (FileNotFoundError, pygame.error):
                img = assets.image(f"bosses/{key}_0_0")
                img = pygame.transform.scale(img, (img.get_width() * 5, img.get_height() * 5))
            self._portraits[key] = img
        return self._portraits[key]

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key in (pygame.K_ESCAPE, pygame.K_x):
            assets.sound("select").play()
            self.back()
            return
        result = self.menu.handle_event(event)
        if result == "move":
            assets.sound("select").play()
        elif result == "confirm":
            assets.sound("ok").play()
            self.menu.selected.callback()

    def draw(self, surface):
        from .menu import backdrop
        surface.blit(backdrop(dim=190), (0, 0))
        stage = self.spec
        # Main boss in front; a sub-boss stands behind, shifted left. The pair
        # is centred as a group in the space right of the menu.
        pics = [self._portrait(b.key) for b in reversed(stage.bosses)]     # front first
        if len(pics) > 1:                      # a pair is drawn a little smaller
            pics = [pygame.transform.smoothscale(p, (round(p.get_width() * 0.85),
                                                     round(p.get_height() * 0.85))) for p in pics]
        shift = 160
        group_w = pics[0].get_width() + shift * (len(pics) - 1)
        left = 490 - group_w // 2
        for i in reversed(range(len(pics))):                                # back to front
            portrait = pics[i]
            if self.locked(stage):
                portrait = portrait.copy()
                portrait.fill((0, 0, 0), special_flags=pygame.BLEND_RGB_MULT)
            x = left + shift * (len(pics) - 1 - i)
            surface.blit(portrait, (x, SCREEN_H - portrait.get_height() - 6))
        surface.blit(self._title, (30, 28))

        self.menu.draw(surface)

        best = self.game.scores.get(stage.key)
        if self.locked(stage):
            lines = (("???", (255, 235, 150)), ("Clear Stage 6 to unlock", WHITE),
                     (f"Highscore  {best:010d}", WHITE), ("Z: start     Esc: back", GREY))
        else:
            names = " + ".join(b.name.split()[0] for b in stage.bosses)
            titles = [b.title + (" +" if i < len(stage.bosses) - 1 else "")
                      for i, b in enumerate(stage.bosses)]
            lines = (
                *((t, (255, 235, 150)) for t in titles),
                (f"{names} / {_spell_cards(stage)} Spell Cards", WHITE),
                (f"Highscore  {best:010d}", WHITE),
                ("Z: start     Esc: back", GREY),
            )
        step = 22 if len(lines) > 4 else 26
        y = PLAY_H - 112 - 4 * (len(lines) - 4) if len(lines) > 4 else PLAY_H - 112
        for text, colour in lines:
            surface.blit(self._small.render(text, True, colour), (30, y))
            y += step
