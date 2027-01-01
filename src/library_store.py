"""Transactional playlist and queue storage. JSON is import/export only."""
from language import tr
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing, contextmanager
import hashlib
import json
import math
from typing import NamedTuple
import os
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory, mkdtemp
from uuid import uuid4

from collections_store import Collections, read_collections, upgrade_collections, write_collections
from playback_queue import PlaybackQueue, QueueItem
from playlists import Library, validate_tracks, write_json


_SCHEMA = """
PRAGMA user_version=2;
CREATE TABLE tracks(id INTEGER PRIMARY KEY, path TEXT UNIQUE NOT NULL);
CREATE TABLE playlists(id TEXT PRIMARY KEY NOT NULL, pos INTEGER UNIQUE NOT NULL,
                       name TEXT NOT NULL, cursor INTEGER NOT NULL);
CREATE TABLE entries(id TEXT PRIMARY KEY NOT NULL,
                     playlist TEXT NOT NULL REFERENCES playlists ON DELETE CASCADE,
                     pos INTEGER NOT NULL, track INTEGER NOT NULL REFERENCES tracks,
                     UNIQUE(playlist, pos));
CREATE TABLE queue(id TEXT PRIMARY KEY NOT NULL, pos INTEGER UNIQUE NOT NULL,
                   track INTEGER NOT NULL REFERENCES tracks, source TEXT NOT NULL);
CREATE TABLE session(singleton INTEGER PRIMARY KEY CHECK(singleton=1),
                     active TEXT NOT NULL REFERENCES playlists DEFERRABLE INITIALLY DEFERRED,
                     cursor INTEGER NOT NULL, revision INTEGER NOT NULL, sources TEXT NOT NULL);
"""


class ResumePoint(NamedTuple):
    item_id: str
    seconds: float
    size: int
    mtime_ns: int


def _upgrade_session(db):
    # Keep the original database filename. All ALTERs belong to one transaction.
    for field in ("resume_id TEXT", "seconds REAL", "file_size INTEGER", "mtime_ns INTEGER"):
        db.execute(f"ALTER TABLE session ADD COLUMN {field}")
    db.execute("PRAGMA user_version=3")


@contextmanager
def _connect(path, mode):
    try:
        with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=" + mode,
                                     uri=True, timeout=0.25)) as db:
            db.execute("PRAGMA foreign_keys=ON")
            with db:
                yield db
    except sqlite3.Error as exc:
        raise OSError(f"{tr('Archivio SQLite: ')}{exc}") from exc


def _fingerprint(files):
    return json.dumps({path.name: hashlib.sha256(raw).hexdigest()
                       for path, raw in files.items()}, sort_keys=True)


def _write_tracks(db, paths):
    db.executemany("INSERT INTO tracks(path) VALUES(?) ON CONFLICT(path) DO NOTHING",
                   ((path,) for path in paths))


def _write_entries(db, key, entry):
    _write_tracks(db, entry["items"])
    db.executemany("INSERT INTO entries VALUES(?,?,?,(SELECT id FROM tracks WHERE path=?))",
                   ((uid, key, pos, path) for pos, (uid, path) in
                    enumerate(zip(entry["ids"], entry["items"], strict=True))))


def _write_queue(db, items):
    db.execute("DELETE FROM queue")
    _write_tracks(db, (item.path for item in items))
    db.executemany("INSERT INTO queue VALUES(?,?,(SELECT id FROM tracks WHERE path=?),?)",
                   ((item.id, pos, item.path, item.source) for pos, item in enumerate(items)))


def _read(db):
    version = db.execute("PRAGMA user_version").fetchone()[0]
    if version not in (2, 3, 4):
        raise ValueError(tr("Versione SQLite non supportata"))
    if db.execute("PRAGMA integrity_check").fetchone() != ("ok",) or db.execute(
            "PRAGMA foreign_key_check").fetchone():
        raise ValueError(tr("Archivio SQLite danneggiato"))
    session = db.execute("SELECT active,cursor,revision,sources FROM session WHERE singleton=1").fetchone()
    if not session:
        raise ValueError(tr("Sessione mancante"))
    active, index, revision, sources = session
    entries = {key: dict(name=name, idx=cursor, items=[], ids=[])
               for key, name, cursor in db.execute("SELECT id,name,cursor FROM playlists ORDER BY pos")}
    if type(revision) is not int or revision < 0 or not isinstance(sources, str):
        raise ValueError(tr("Revisione archivio non valida"))
    if not isinstance(active, str) or active not in entries:
        raise ValueError(tr("Playlist attiva mancante"))
    for key, uid, path in db.execute(
            "SELECT e.playlist,e.id,t.path FROM entries e JOIN tracks t ON e.track=t.id ORDER BY e.playlist,e.pos"):
        entries[key]["ids"].append(uid)
        entries[key]["items"].append(path)
    for entry in entries.values():
        idx = entry["idx"]
        validate_tracks(entry)
        if entry["idx"] != idx or not isinstance(entry["name"], str) or not entry["name"].strip():
            raise ValueError(tr("Playlist non valida"))
    rows = db.execute("SELECT q.id,t.path,q.source FROM queue q JOIN tracks t ON q.track=t.id ORDER BY q.pos")
    queue = PlaybackQueue((QueueItem(*row) for row in rows), index)
    for item in queue.items:
        if (not isinstance(item.path, str) or not isinstance(item.source, str)
                or not isinstance(item.id, str) or not item.id.isascii() or not item.id.isalnum()):
            raise ValueError(tr("Voce di riproduzione non valida"))
    resume = None
    if version >= 3 and queue.current:
        row = db.execute("SELECT resume_id,seconds,file_size,mtime_ns FROM session WHERE singleton=1").fetchone()
        uid, seconds, size, mtime = row
        if (uid == queue.current.id and isinstance(seconds, (float, int))
                and math.isfinite(seconds) and seconds > 0
                and type(size) is int and size >= 0 and type(mtime) is int):
            resume = ResumePoint(*row)
    if version >= 4:
        queue.restore_state(json.loads(db.execute("SELECT queue_state FROM session").fetchone()[0]))
    return entries, active, queue, revision, sources, resume


class SQLiteLibrary(Library):
    def __init__(self, directory):
        super().__init__(directory)
        self.database = directory / "library-v2.sqlite3"
        self.collections = Collections()
        self.queue = PlaybackQueue()
        self.resume = None
        self._executor = None
        self._pending = None
        self.source_changed = False

    def create(self, name=None, duplicate=False):
        source = self.active if duplicate else None
        super().create(name, duplicate)
        self.current["ids"] = [uuid4().hex for _ in self.current["items"]]
        if duplicate:
            self.create_copy_art(source)

    def create_copy_art(self, source):
        data = self.collections.artwork.get(("playlist", source))
        if data:
            self.collections = self.collections.with_art("playlist", [self.active], data)

    def delete(self):
        self.collections = self.collections.with_art("playlist", [self.active], None)
        super().delete()

    def set_rows(self, key, rows):
        entry = self.entries[key]
        old = entry["ids"][entry["idx"]] if entry["ids"] else None
        entry["ids"] = [uid for uid, path in rows]
        entry["items"] = [path for uid, path in rows]
        entry["idx"] = (entry["ids"].index(old) if old in entry["ids"]
                        else min(max(0, entry["idx"]), len(rows) - 1))

    def insert(self, key, paths, pos=None):
        entry = self.entries[key]
        rows = list(zip(entry["ids"], entry["items"]))
        if pos is None:
            pos = len(rows)
        rows[pos:pos] = [(uuid4().hex, path) for path in paths]
        self.set_rows(key, rows)

    def append(self, paths):
        paths = list(paths)
        if not all(isinstance(path, str) for path in paths):
            raise ValueError(tr("Percorso non valido"))
        entry = self.current
        # Replace both lists together. Already submitted snapshots keep the old lists.
        entry["items"] = entry["items"] + paths
        entry["ids"] = entry["ids"] + [uuid4().hex for _ in paths]
        if entry["items"] and entry["idx"] < 0:
            entry["idx"] = 0

    def remove(self, index):
        entry = self.current
        if not 0 <= index < len(entry["items"]):
            raise IndexError(index)
        for key in ("items", "ids"):
            entry[key] = entry[key][:index] + entry[key][index + 1:]
        entry["idx"] = min(entry["idx"] - (index < entry["idx"]), len(entry["items"]) - 1)

    @property
    def queue(self):
        return self._queue

    @queue.setter
    def queue(self, value):
        self._queue = value
        self.saved_session = None
        self.external_root = None

    def preview(self, queue, root=None):
        if self.saved_session is None:
            self.saved_session = self.queue, self.resume
        self._queue = queue
        self.resume = None
        self.external_root = root

    def end_preview(self):
        if self.saved_session is not None:
            self.queue, self.resume = self.saved_session

    def start_queue(self, index):
        self.queue = PlaybackQueue.from_playlist(self.current, index)
        self.current["idx"] = index
        self.resume = None

    def update_source_cursor(self):
        item = self.queue.current
        if not item:
            return
        for key, entry in self.entries.items():
            try:
                index = entry["ids"].index(item.source)
            except ValueError:
                continue
            entry["idx"] = index
            return key

    def _sources(self):
        files = {}
        for path in (self.path, self.legacy):
            try:
                files[path] = path.read_bytes()
            except FileNotFoundError:
                if path.is_symlink():
                    raise
        return files

    def _migrate(self, files):
        directory = self.database.parent
        source = Library(directory)
        if files:
            legacy = self.path not in files
            source.read_archive(files[self.legacy if legacy else self.path], legacy)
        for entry in source.entries.values():
            entry["ids"] = [uuid4().hex for _ in entry["items"]]
        queue = PlaybackQueue.from_playlist(source.current, source.current["idx"])
        directory.mkdir(parents=True, exist_ok=True)
        if files:
            backup = Path(mkdtemp(prefix="backup-v1-", dir=directory))
            for path, raw in files.items():
                target = backup / path.name
                with target.open("xb") as out:
                    out.write(raw)
                    out.flush()
                    os.fsync(out.fileno())
                if target.read_bytes() != raw:
                    raise OSError(tr("Backup JSON non verificato"))
        with TemporaryDirectory(dir=directory) as tmp:
            candidate = Path(tmp) / self.database.name
            with _connect(candidate, "rwc") as db:
                db.executescript(_SCHEMA)
                for pos, (key, entry) in enumerate(source.entries.items()):
                    db.execute("INSERT INTO playlists VALUES(?,?,?,?)", (key, pos, entry["name"], entry["idx"]))
                    _write_entries(db, key, entry)
                _write_queue(db, queue.items)
                db.execute("INSERT INTO session VALUES(1,?,?,0,?)",
                           (source.active, queue.index, _fingerprint(files)))
                _upgrade_session(db)
                upgrade_collections(db)
            with _connect(candidate, "ro") as db:
                entries, active, restored, _, _, _ = _read(db)
            if (list(entries.items()) != list(source.entries.items()) or active != source.active
                    or restored.items != queue.items or restored.index != queue.index):
                raise ValueError(tr("Verifica della migrazione non riuscita"))
            if self._sources() != files:
                raise ValueError(tr("I file JSON sono cambiati durante la migrazione"))
            candidate.chmod(0o600)
            os.link(candidate, self.database)  # Atomic, never replace a concurrent archive.

    def load(self):
        self.flush()
        self.writable = False
        files = self._sources()
        if not self.database.exists():
            self._migrate(files)
        with _connect(self.database, "rw") as db:
            db.execute("BEGIN")
            entries, active, queue, revision, sources, resume = _read(db)
            if db.execute("PRAGMA user_version").fetchone() == (2,):
                _upgrade_session(db)
            if db.execute("PRAGMA user_version").fetchone() == (3,):
                upgrade_collections(db)
            self.collections = self._saved_collections = read_collections(db)
        self.resume = resume
        self._saved_meta = self._metadata(entries)
        self.entries, self.active, self.queue = entries, active, queue
        self.source_changed = sources != _fingerprint(files)
        self._revision = revision
        self._saved_ids = {key: entry["ids"] for key, entry in entries.items()}
        self._saved_queue = queue.items
        self.writable = True

    def save_async(self):
        if not self.writable:
            raise ValueError(tr("Archivio non caricato o non aggiornato. Salvataggio disabilitato."))
        if self._executor is None:
            self._executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="playlist")
        # Entry metadata is mutable, lists are copy-on-write and queue items are frozen.
        entries = {key: entry.copy() for key, entry in self.entries.items()}
        if self.resume and (not self.queue.current or self.resume.item_id != self.queue.current.id):
            self.resume = None
        queue, resume = self.saved_session or (self.queue, self.resume)
        self._pending = self._executor.submit(self._commit, entries, self.active,
                                              queue.items, queue.index, resume,
                                              self.collections, json.dumps(queue.state()))
        return self._pending

    def save(self):
        self.save_async().result()

    def flush(self):
        if self._pending is not None:
            self._pending.result()

    def close(self):
        if self._executor is not None:
            self._executor.shutdown()
            self._executor = None

    @staticmethod
    def _metadata(entries):
        return {key: (pos, entry["name"], entry["idx"])
                for pos, (key, entry) in enumerate(entries.items())}

    def _commit(self, entries, active, items, index, resume, collections, queue_state):
        # Only the single writer advances the revision and the committed snapshot.
        with _connect(self.database, "rw") as db:
            values = resume or (None, None, None, None)
            changed = db.execute("UPDATE session SET active=?,cursor=?,revision=revision+1,"
                                 "resume_id=?,seconds=?,file_size=?,mtime_ns=?,"
                                 "history_enabled=?,last_item=?,queue_state=? "
                                 "WHERE singleton=1 AND revision=?",
                                 (active, index, *values, collections.enabled, collections.last_item,
                                  queue_state, self._revision))
            if changed.rowcount != 1:
                self.writable = False
                raise ValueError(tr("Archivio modificato da un'altra istanza. Esportare prima di riaprire."))
            write_collections(db, self._saved_collections, collections)
            deleted = self._saved_ids.keys() - entries.keys()
            db.executemany("DELETE FROM playlists WHERE id=?", ((key,) for key in deleted))
            cleanup = bool(deleted)
            meta = self._metadata(entries)
            for key, entry in entries.items():
                if self._saved_meta.get(key) != meta[key]:
                    db.execute("INSERT INTO playlists VALUES(?,?,?,?) ON CONFLICT(id) DO UPDATE SET "
                           "pos=excluded.pos,name=excluded.name,cursor=excluded.cursor",
                           (key, *meta[key]))
                if self._saved_ids.get(key) is not entry["ids"]:
                    db.execute("DELETE FROM entries WHERE playlist=?", (key,))
                    _write_entries(db, key, entry)
                    cleanup = True
            if items is not self._saved_queue:
                _write_queue(db, items)
                cleanup = True
            if cleanup:
                db.execute("DELETE FROM tracks WHERE id NOT IN (SELECT track FROM entries) "
                           "AND id NOT IN (SELECT track FROM queue)")
        self._saved_collections = collections
        self._revision += 1
        self._saved_meta = meta
        self._saved_ids = {key: entry["ids"] for key, entry in entries.items()}
        self._saved_queue = items

    def _check_destination(self, path):
        target = path.resolve()
        root = self.database.parent.resolve()
        if (target in (self.path.resolve(), self.legacy.resolve(), (root / "settings.json").resolve())
                or (target.parent == root and target.name.startswith(self.database.name))
                or any(p.parent == root and p.name.startswith("backup-v1-") for p in target.parents)):
            raise ValueError(tr("Destinazione riservata agli archivi di DrakoWave"))

    def _check_json(self, path):
        self._check_destination(path)
        if path.suffix.lower() != ".json" or path.is_symlink():
            raise ValueError(tr("Scegli un file JSON per l’esportazione"))

    def export(self, path):
        self._check_json(path)
        super().export(path)

    def export_v1(self, path):
        """Export all playlists in the old format without changing the original files."""
        self._check_json(path)
        entries = {key: {k: entry[k] for k in ("name", "items", "idx")}
                   for key, entry in self.entries.items()}
        write_json(path, {"version": 1, "active": self.active, "playlists": entries})

    def backup(self, path):
        self.flush()
        self._check_destination(path)
        with TemporaryDirectory(dir=path.parent) as tmp:
            copy = Path(tmp) / "backup.sqlite3"
            with _connect(self.database, "ro") as src, _connect(copy, "rwc") as dst:
                src.backup(dst)
                _read(dst)
                if dst.execute("PRAGMA user_version").fetchone() == (4,):
                    read_collections(dst)
            copy.chmod(0o600)
            os.link(copy, path)


def main():
    """Offline backup and downgrade, without starting the player or migrating a profile."""
    import argparse
    parser = argparse.ArgumentParser(description="Backup SQLite o esportazione completa per DrakoWave v0.1")
    parser.add_argument("action", choices=("backup", "export-v1"))
    parser.add_argument("directory", type=Path, help="Cartella contenente library-v2.sqlite3")
    parser.add_argument("destination", type=Path, help="Nuovo file da creare")
    args = parser.parse_args()
    library = SQLiteLibrary(args.directory)
    try:
        if args.action == "backup":
            library.backup(args.destination)
        else:
            with _connect(library.database, "ro") as db:
                db.execute("BEGIN")
                library.entries, library.active, *_ = _read(db)
            library._check_destination(args.destination)
            with TemporaryDirectory(dir=args.destination.parent) as tmp:
                candidate = Path(tmp) / "playlists.json"
                library.export_v1(candidate)
                os.link(candidate, args.destination)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
