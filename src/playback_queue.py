"""Playback order is independent of the playlist currently being edited."""
from language import tr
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
            raise ValueError(tr("Posizione di riproduzione non valida"))
        self.index = index
        self.modified = False
        self.detached = False
        self.successor = None
        self.priority = ()
        self.reset_shuffle()

    @property
    def current(self):
        return self.items[self.index] if self.items else None

    @classmethod
    def from_playlist(cls, entry, index):
        return cls((QueueItem(uuid4().hex, path, source)
                    for path, source in zip(entry["items"], entry["ids"], strict=True)), index)

    @property
    def visible(self):
        if self.detached:
            return self.items[:self.index] + self.items[self.index + 1:]
        return self.items

    def state(self):
        return dict(modified=self.modified, detached=self.detached,
                    successor=self.successor, priority=self.priority)

    def restore_state(self, state):
        if not isinstance(state, dict) or not isinstance(state.get("priority", []), list):
            raise ValueError(tr("Stato coda non valido"))
        if (not isinstance(state.get("successor"), (str, type(None)))
                or any(not isinstance(i, str) for i in state.get("priority", []))):
            raise ValueError(tr("Riferimento coda non valido"))
        self.modified = bool(state.get("modified"))
        self.detached = bool(state.get("detached") and self.current)
        ids = {x.id for x in self.visible}
        self.successor = state.get("successor") if state.get("successor") in ids else None
        self.priority = tuple(i for i in state.get("priority", ()) if i in ids)

    def edit(self, rows, playing, priority=()):
        """Keep a removed playing item alive until the next transport command."""
        current = self.current
        rows = list(rows)
        ids = [row.id for row in rows]
        live = set(ids)
        if len(live) != len(ids):
            raise ValueError(tr("Identificativo coda duplicato"))
        keep = current and current.id in live
        detached = bool(current and playing and not keep)
        if detached:
            if not self.detached:
                following = self.items[self.index + 1:]
                self.successor = next((x.id for x in following if x.id in live), None)
            if self.successor not in live:
                self.successor = ids[0] if ids else None
            rows.append(current)
            self.index = len(rows) - 1
        else:
            self.successor = None
            self.index = ids.index(current.id) if keep else (0 if rows else -1)
        self.detached = detached
        self.items = tuple(rows)
        self.priority = tuple(dict.fromkeys(i for i in (*priority, *self.priority) if i in live))
        self.modified = True
        self.reset_shuffle()

    def enqueue(self, pairs, playing, after=False, pos=None):
        rows = list(self.visible)
        added = [QueueItem(uuid4().hex, path, source) for source, path in pairs]
        if after:
            pos = self.index + 1 if playing and not self.detached else 0
        if pos is None:
            pos = len(rows)
        rows[pos:pos] = added
        self.edit(rows, playing, [x.id for x in added] if after else ())
        if after and not playing and added:
            self.select(0)

    def select(self, index):
        target = self.visible[index]
        self.items = self.visible
        self.index = index
        self.detached = False
        self.successor = None
        self.priority = tuple(i for i in self.priority if i != target.id)
        self.reset_shuffle()

    def reset_shuffle(self):
        self._remaining = None
        self._history = []
        self._forward = []

    def step(self, direction, shuffle=False, excluded=()):
        """Visit an occurrence at most once per cycle, including duplicate paths."""
        if self.detached:
            self.items = self.visible
            self.detached = False
            self.index = -1
            if not self.items:
                self.successor = None
                return False
            target = self.priority[0] if direction > 0 and self.priority else self.successor
            index = next((i for i, x in enumerate(self.items) if x.id == target), 0)
            self.select(index if direction > 0 else (index - 1) % len(self.items))
            return True
        if direction > 0 and self.priority:
            uid, self.priority = self.priority[0], self.priority[1:]
            target = next(i for i, x in enumerate(self.items) if x.id == uid)
            if shuffle:
                self._history.append(self.index)
                if self._remaining is None:
                    self._remaining = [i for i in range(len(self.items)) if i != self.index]
                    random.shuffle(self._remaining)
                if target in self._remaining:
                    self._remaining.remove(target)
            self.index = target
            return True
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
