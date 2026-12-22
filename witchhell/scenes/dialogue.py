import pygame

from .. import assets
from ..settings import PANEL_W, PLAY_H, PLAY_W, SCREEN_H, SCREEN_W, WHITE
from .base import Scene

# (boss sprite key, stage number of the BossSpec) -> [(speaker, face, line)]
# speaker: "p" is the player's character, "b" the boss. Face = expression index
# into assets/images/faces/<name>_<n>.png (clamped to what exists).
SCRIPTS = {
    ("shizuha", 1): [
        ("b", 0, "Hm? The mountain is closed to visitors until the leaves have turned."),
        ("p", 1, "Closed? Nobody told me. I'm going up anyway."),
        ("b", 0, "Then let me show you how autumn says goodbye.")],
    ("minoriko", 2): [
        ("b", 0, "Oh, a guest! Did you bring something to eat?"),
        ("p", 0, "I brought plenty of bullets. Is that okay?"),
        ("b", 2, "Hmm. Not very filling. I'll have to fix that.")],
    ("hina", 2): [
        ("b", 0, "Please stay back. Bad luck clings to anyone who comes too close."),
        ("p", 0, "I've had plenty already. One more spin won't hurt."),
        ("b", 1, "You say that now... but don't say I didn't warn you.")],
    ("nitori", 3): [
        ("b", 0, "Hold it! Nobody crosses the valley without a survey. Hee hee."),
        ("p", 0, "I'm not here to be surveyed. I'm here to get through."),
        ("b", 2, "Then I'll test my newest gadgets on you for free.")],
    ("momiji", 4): [
        ("b", 0, "Stop. This is a lookout post, and visitors are not welcome."),
        ("p", 0, "I'm only passing by. Can't you look the other way?"),
        ("b", 0, "My eyes see far, but my orders are clear. En garde.")],
    ("aya", 4): [
        ("b", 0, "What luck, a new face! Do you have time for a quick interview?"),
        ("p", 0, "Not really. I'm in a hurry."),
        ("b", 3, "Then I'll write it from your reaction. Smile for the camera!")],
    ("sanae", 5): [
        ("b", 0, "Welcome to the shrine! Did you come to pray?"),
        ("p", 0, "More like to have a word with whoever lives here."),
        ("b", 1, "Oh dear. Then a miracle may be needed after all.")],
    ("kanako", 6): [
        ("b", 0, "So you are the one who has been making all this noise."),
        ("p", 0, "That's just what happens when I go somewhere."),
        ("b", 1, "How amusing. Let us see how much faith you can muster.")],
    ("kanako", 7): [
        ("b", 0, "Back again? Good. The first round was only a warm-up."),
        ("p", 0, "I figured you'd say that."),
        ("b", 1, "Then show me something I haven't seen yet.")],
    ("suwako", 7): [
        ("b", 0, "Ah, a visitor. It has been quiet around here for ages."),
        ("p", 0, "Then let's liven things up a little."),
        ("b", 2, "Hee hee. Don't blame me if the pond swallows you whole.")],
}


def script_for(spec):
    return SCRIPTS.get((spec.key, spec.stage))


def _faces(name):
    n = 0
    while (assets.ASSETS / "images" / "faces" / f"{name}_{n}.png").exists():
        n += 1
    return n


def _wrap(font, text, width):
    lines, line = [], ""
    for word in text.split():
        trial = f"{line} {word}".strip()
        if font.size(trial)[0] <= width:
            line = trial
        else:
            lines.append(line)
            line = word
    return lines + [line]


class DialogueScene(Scene):
    """A short exchange before a boss. The play scene stays frozen underneath;
    Z advances, X / Esc skips the rest."""

    def __init__(self, game, spec, player_key, player_name):
        super().__init__(game)
        self.spec = spec
        self.script = script_for(spec) or []
        self.player_key, self.player_name = player_key, player_name
        self.i = 0
        self.snapshot = game.screen.copy()
        dim = pygame.Surface((PLAY_W, PLAY_H))
        dim.fill((60, 60, 60))
        self.snapshot.blit(dim, (0, 0), special_flags=pygame.BLEND_RGB_SUB)
        self._font = assets.font(24)
        self._name_font = assets.font(40)
        self._cache = {}

    def _portrait(self, name, face):
        face = min(face, max(0, _faces(name) - 1))
        key = (name, face)
        if key not in self._cache:
            try:
                try:
                    img = assets.image(f"faces/{name}_{face}")
                except (FileNotFoundError, pygame.error):
                    img = assets.image(f"portraits/{name}")
                scale = 270 / img.get_height()
                img = pygame.transform.smoothscale(
                    img, (round(img.get_width() * scale), 270))
            except (FileNotFoundError, pygame.error):
                img = assets.image(f"bosses/{name}_0_0")          # no portrait: use the sprite
                img = pygame.transform.scale(img, (img.get_width() * 4, img.get_height() * 4))
            self._cache[key] = img
        return self._cache[key]

    def handle_event(self, event):
        if event.type != pygame.KEYDOWN:
            return
        if event.key == pygame.K_z:
            assets.sound("select").play()
            self.i += 1
            if self.i >= len(self.script):
                self.game.pop()
        elif event.key in (pygame.K_x, pygame.K_ESCAPE):
            self.game.pop()

    def update(self):
        if not self.script:
            self.game.pop()

    def draw(self, surface):
        surface.blit(self.snapshot, (0, 0))
        if not self.script:
            return
        who, face, text = self.script[min(self.i, len(self.script) - 1)]
        p_img = self._portrait(self.player_key, 0 if who == "b" else face)
        b_img = self._portrait(self.spec.key, face if who == "b" else 0)
        for img, x, active in ((p_img, 6, who == "p"),
                               (b_img, PLAY_W - b_img.get_width() - 6, who == "b")):
            shown = img if active else img.copy()
            if not active:
                shown.fill((110, 110, 110), special_flags=pygame.BLEND_RGB_MULT)
            surface.blit(shown, (x, 330 - img.get_height()))

        box = pygame.Surface((PLAY_W - 20, 120), pygame.SRCALPHA)
        box.fill((10, 14, 24, 215))
        pygame.draw.rect(box, (220, 220, 230), box.get_rect(), 2)
        surface.blit(box, (10, 340))
        name = self.player_name if who == "p" else self.spec.name
        surface.blit(self._name_font.render(name, True, (255, 235, 150)), (24, 346))
        y = 380
        for line in _wrap(self._font, text, PLAY_W - 60):
            surface.blit(self._font.render(line, True, WHITE), (26, y))
            y += 24
        hint = self._font.render("Z: next    X: skip", True, (160, 160, 170))
        surface.blit(hint, (PLAY_W - hint.get_width() - 20, 442))
