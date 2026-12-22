class Scene:
    """One screen of the game. The Game owns a stack of these and only
    forwards events/updates to the top one."""

    def __init__(self, game):
        self.game = game

    def on_enter(self):
        pass

    def on_exit(self):
        pass

    def handle_event(self, event):
        pass

    def update(self):
        pass

    def draw(self, surface):
        pass
