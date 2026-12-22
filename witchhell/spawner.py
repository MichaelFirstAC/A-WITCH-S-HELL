import random

from .sprites import make_enemy


class Spawner:
    """Counts down and hands back a new enemy when its timer fires.

    The timer is paused while the screen already holds its limit of that kind
    of enemy. The caller supplies the current difficulty each frame, so the
    spawner holds no difficulty logic of its own."""

    def __init__(self, enhanced):
        self.enhanced = enhanced
        self._timer = None

    def update(self, on_screen, limit, interval, types):
        if on_screen >= limit:
            return None
        if self._timer is None:
            self._timer = interval
        self._timer -= 1
        if self._timer > 0:
            return None
        self._timer = interval
        return make_enemy(random.choice(types))
