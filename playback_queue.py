"""Playback order is independent of the playlist currently being edited."""
from dataclasses import dataclass
import random
from uuid import uuid4


@dataclass(frozen=True)
class QueueItem:
    id: str
    path: str
    source: str  # Original occurrence ID, which can outlive its playlist.


class PlaybackQueue:
    def __init__(self, items=(), index=-1):
        self.items = tuple(items)
        if type(index) is not int or not (0 <= index < len(self.items) or (not self.items and index == -1)):
            raise ValueError("Posizione di riproduzione non valida")
        self.index = index
        self.reset_shuffle()

    @property
    def current(self):
        return self.items[self.index] if self.items else None

    @classmethod
    def from_playlist(cls, entry, index):
        return cls((QueueItem(uuid4().hex, path, source)
                    for path, source in zip(entry["items"], entry["ids"], strict=True)), index)

    def reset_shuffle(self):
        self._remaining = None
        self._history = []
        self._forward = []

    def step(self, direction, shuffle=False, excluded=()):
        """Visit an occurrence at most once per cycle, including duplicate paths."""
        if not self.items or len(excluded) >= len(self.items):
            return False
        if not shuffle or len(self.items) == 1:
            for _ in self.items:
                self.index = (self.index + direction) % len(self.items)
                if self.index not in excluded:
                    return True
            return False
        if direction < 0:
            if not self._history:
                return False
            self._forward.append(self.index)
            self.index = self._history.pop()
            return True

        while True:
            if self._forward:
                target = self._forward.pop()
            else:
                if not self._remaining:
                    first_cycle = self._remaining is None
                    self._remaining = [i for i in range(len(self.items))
                                       if i not in excluded and (not first_cycle or i != self.index)]
                    if not self._remaining:
                        return False
                    random.shuffle(self._remaining)
                    # All occurrences participate again, without repeating at the boundary.
                    if len(self._remaining) > 1 and self._remaining[-1] == self.index:
                        self._remaining[0], self._remaining[-1] = self._remaining[-1], self._remaining[0]
                target = self._remaining.pop()
            if target not in excluded:
                break
        if self.index not in excluded:
            self._history.append(self.index)
            if len(self._history) > len(self.items):
                del self._history[0]
        self.index = target
        return True
