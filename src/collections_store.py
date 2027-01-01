"""Local collections. Snapshots handed to the SQLite writer are never mutated."""
from language import tr
from dataclasses import dataclass, field, replace
from datetime import datetime, timezone
from typing import NamedTuple
from uuid import uuid4

HISTORY_LIMIT = 1000


class Listen(NamedTuple):
    id: str
    path: str
    started: str


@dataclass(frozen=True)
class Collections:
    favorites: tuple = ()
    history: tuple = ()
    enabled: bool = False
    artwork: dict = field(default_factory=dict)
    last_item: str = ""

    def favorite(self, paths, enabled):
        paths = tuple(dict.fromkeys(paths))
        if enabled:
            result = tuple(dict.fromkeys(self.favorites + paths))
        else:
            removed = set(paths)
            result = tuple(p for p in self.favorites if p not in removed)
        return replace(self, favorites=result)

    def with_art(self, scope, keys, data):
        art = self.artwork.copy()
        for key in keys:
            if data:
                art[scope, key] = data
            else:
                art.pop((scope, key), None)
        return replace(self, artwork=art)

    def listen(self, item):
        if not self.enabled:
            return self
        event = Listen(uuid4().hex, item.path, datetime.now(timezone.utc).isoformat())
        return replace(self, history=(event,) + self.history[:HISTORY_LIMIT-1], last_item=item.id)

    def remove_events(self, ids):
        return replace(self, history=tuple(row for row in self.history if row.id not in ids))


def upgrade_collections(db):
    db.execute("CREATE TABLE favorites(path TEXT PRIMARY KEY NOT NULL, pos INTEGER NOT NULL)")
    db.execute("CREATE TABLE history(id TEXT PRIMARY KEY NOT NULL, path TEXT NOT NULL, started TEXT NOT NULL)")
    db.execute("CREATE TABLE artwork(scope TEXT, target TEXT, image BLOB NOT NULL, PRIMARY KEY(scope,target))")
    db.execute("ALTER TABLE session ADD COLUMN history_enabled INTEGER NOT NULL DEFAULT 0")
    db.execute("ALTER TABLE session ADD COLUMN last_item TEXT NOT NULL DEFAULT ''")
    db.execute("ALTER TABLE session ADD COLUMN queue_state TEXT NOT NULL DEFAULT '{}'")
    db.execute("PRAGMA user_version=4")


def read_collections(db):
    enabled, last = db.execute("SELECT history_enabled,last_item FROM session").fetchone()
    favorites = tuple(row[0] for row in db.execute("SELECT path FROM favorites ORDER BY pos"))
    history = tuple(Listen(*row) for row in db.execute(
        "SELECT id,path,started FROM history ORDER BY started DESC,rowid DESC LIMIT ?", (HISTORY_LIMIT,)))
    for event in history:
        if not isinstance(event.started, str) or datetime.fromisoformat(event.started).tzinfo is None:
            raise ValueError(tr("Data della cronologia non valida"))
    images = {}
    artwork = {(scope, key): images.setdefault(image, image)
               for scope, key, image in db.execute("SELECT * FROM artwork")}
    return Collections(favorites, history, bool(enabled), artwork, last)


def write_collections(db, old, new):
    if old is new:
        return
    if old.favorites != new.favorites:
        db.execute("DELETE FROM favorites")
        db.executemany("INSERT INTO favorites VALUES(?,?)", ((p, i) for i, p in enumerate(new.favorites)))
    if old.history != new.history:
        # Keep the insertion order of surviving events, including after an undo.
        before = {e.id for e in old.history}
        after = {e.id for e in new.history}
        db.executemany("DELETE FROM history WHERE id=?", ((uid,) for uid in before - after))
        db.executemany("INSERT INTO history VALUES(?,?,?)",
                       (e for e in reversed(new.history) if e.id not in before))
    if old.artwork is not new.artwork:
        db.executemany("DELETE FROM artwork WHERE scope=? AND target=?", old.artwork.keys() - new.artwork.keys())
        db.executemany("INSERT OR REPLACE INTO artwork VALUES(?,?,?)",
                       ((*key, data) for key, data in new.artwork.items() if old.artwork.get(key) != data))
