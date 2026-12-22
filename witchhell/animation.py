"""Tiny frame-animation helper shared by every animated sprite."""


class Animation:
    def __init__(self, frames, ticks_per_frame=3, loop=True):
        self.frames = tuple(frames)
        self.ticks_per_frame = ticks_per_frame
        self.loop = loop
        self.index = 0
        self._timer = 0
        self.finished = False

    def switch(self, frames):
        """Swap the frame set while keeping the current position."""
        self.frames = tuple(frames)

    @property
    def image(self):
        return self.frames[self.index % len(self.frames)]

    def tick(self):
        self._timer += 1
        if self._timer < self.ticks_per_frame:
            return self.image
        self._timer = 0
        if self.index + 1 >= len(self.frames) and not self.loop:
            self.finished = True
        else:
            self.index += 1
        return self.image
