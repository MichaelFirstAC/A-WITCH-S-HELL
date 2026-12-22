"""Persistent high scores, one per level.

Stored as JSON. Missing, unreadable or corrupt files read as "no scores"
(the original crashed on a missing file because of ``except IOError and
ValueError``)."""

import json

from .settings import HIGHSCORE_FILE


class HighScores:
    def __init__(self, path=HIGHSCORE_FILE):
        self.path = path
        self.values = self._read()

    def _read(self):
        try:
            data = json.loads(self.path.read_text())
            return {str(k): max(0, int(v)) for k, v in data.items()}
        except (OSError, ValueError, AttributeError, TypeError):
            return {}

    def get(self, key):
        return self.values.get(key, 0)

    def submit(self, key, score):
        """Remember ``score`` for ``key`` if it beats the record."""
        if score > self.get(key):
            self.values[key] = score
            return True
        return False

    def save(self):
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(json.dumps(self.values, indent=2))
        except OSError:
            pass  # a read-only install shouldn't crash the game

    def mark_cleared(self, key):
        """Remember that ``key`` was cleared once (it unlocks the Extra stage)."""
        self.values[f"cleared:{key}"] = 1

    def is_cleared(self, key):
        return self.values.get(f"cleared:{key}", 0) == 1

    def reset(self):
        self.values = {}
        self.save()
