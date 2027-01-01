import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from library_store import SQLiteLibrary
from playlists import Library


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.store = SQLiteLibrary(self.root)
        self.paths = ["non presente/è.mp3", "x.wav", "non presente/è.mp3"]
        self.v1 = {"version": 1, "active": "β", "playlists": {
            "β": {"name": "Prima", "items": self.paths, "idx": 2},
            "123": {"name": "Vuota", "items": [], "idx": -1},
        }}

    def reload(self):
        lib = SQLiteLibrary(self.root)
        lib.load()
        return lib

    def test_round_trip_v1_and_legacy_precedence(self):
        lib = self.store
        raw = json.dumps(self.v1, ensure_ascii=False).encode()
        lib.path.write_bytes(raw)
        lib.legacy.write_bytes(b'{"items":["old"]}')
        lib.load()
        self.assertEqual(list(lib.entries), ["β", "123"])
        self.assertEqual([x.path for x in lib.queue.items], self.paths)
        self.assertEqual(len(set(lib.current["ids"])), 3)
        self.assertEqual(lib.queue.current.source, lib.current["ids"][2])
        self.assertEqual(lib.path.read_bytes(), raw)
        backup, = self.root.glob("backup-v1-*")
        for path in (lib.path, lib.legacy):
            self.assertEqual((backup / path.name).read_bytes(), path.read_bytes())
        lib.export_v1(self.root / "all.json")
        self.assertEqual(json.loads((self.root / "all.json").read_text()), self.v1)
        old = Library(self.root / "old")
        old.path.parent.mkdir()
        lib.export_v1(old.path)
        old.load()
        self.assertEqual(old.entries, self.v1["playlists"])
        self.assertEqual(old.active, "β")
        for path in (lib.path, lib.legacy, lib.database, backup / lib.path.name,
                     self.root / "settings.json", Path(str(lib.database) + "-wal")):
            with self.assertRaises(ValueError):
                lib.export(path)
        lib.path.write_bytes(b"{}")
        restored = self.reload()
        self.assertTrue(restored.source_changed)
        self.assertEqual(restored.queue.items, lib.queue.items)
        self.assertEqual(len(list(self.root.glob("backup-v1-*"))), 1)

    def test_legacy_and_interrupted_publication(self):
        lib = self.store
        raw = json.dumps(dict(items=self.paths, idx=99)).encode()
        lib.legacy.write_bytes(raw)
        with patch("library_store.os.link", side_effect=OSError), self.assertRaises(OSError):
            lib.load()
        self.assertFalse(lib.database.exists())
        self.assertFalse(lib.writable)
        lib.load()
        self.assertEqual(lib.current["idx"], 2)
        self.assertFalse(lib.path.exists())
        self.assertEqual(lib.legacy.read_bytes(), raw)

    def test_corrupt_or_future_input_never_overwritten(self):
        lib = self.store
        lib.legacy.write_text('{"items":["fallback"]}')
        for raw in ('{', '{"version":2}', '{"version":1,"version":1}',
                    '{"version":1,"active":"x","playlists":{}}'):
            lib.path.write_text(raw)
            with self.assertRaises(ValueError):
                lib.load()
            with self.assertRaises(ValueError):
                lib.save()
            self.assertFalse(lib.database.exists())
            self.assertEqual(lib.path.read_text(), raw)
        lib.database.write_bytes(b"invalid sqlite")
        with self.assertRaises(OSError):
            lib.load()
        self.assertEqual(lib.database.read_bytes(), b"invalid sqlite")

    def test_transaction_rollback_retry_and_stale_writer(self):
        a = self.reload()
        b = self.reload()
        a.append(self.paths)
        a.start_queue(2)
        with patch("library_store._write_queue", side_effect=sqlite3.OperationalError("full")):
            with self.assertRaises(OSError):
                a.save()
        self.assertFalse(self.reload().current["items"])
        a.save()
        b.rename("Obsoleta")
        with self.assertRaises(ValueError):
            b.save()
        self.assertFalse(b.writable)
        self.assertEqual(self.reload().queue.items, a.queue.items)

    def test_backup_restore_after_deleting_source(self):
        lib = self.reload()
        lib.append(self.paths)
        lib.start_queue(1)
        lib.save()
        lib.create("Copia", duplicate=True)
        self.assertTrue(set(lib.current["ids"]).isdisjoint(x.source for x in lib.queue.items))
        lib.active = next(iter(lib.entries))
        lib.delete()
        lib.remove(0)
        lib.save()
        directory = self.root / "restore"
        directory.mkdir()
        restored = SQLiteLibrary(directory)
        lib.backup(restored.database)
        restored.load()
        self.assertEqual(restored.queue.items, lib.queue.items)
        self.assertEqual(restored.queue.index, 1)
        self.assertEqual(restored.current["items"], self.paths[1:])
        self.assertEqual(restored.current["idx"], 0)

    def test_shuffle_visits_occurrences_and_retraces_steps(self):
        lib = self.reload()
        lib.append(self.paths)
        lib.start_queue(1)
        q = lib.queue
        visited = [q.current.id]
        for _ in range(2):
            self.assertTrue(q.step(1, True))
            visited.append(q.current.id)
        self.assertEqual(len(set(visited)), 3)
        q.step(-1, True)
        self.assertEqual(q.current.id, visited[1])
        q.step(1, True)
        self.assertEqual(q.current.id, visited[2])
        q.step(1, True)
        self.assertNotEqual(q.current.id, visited[2])
        self.assertFalse(q.step(1, True, {0, 1, 2}))

    def test_ordered_async_writes_and_close(self):
        lib = self.reload()
        lib.append(self.paths)
        lib.start_queue(2)
        first = lib.save_async()
        lib.remove(0)
        lib.queue.step(1)
        lib.create("Altra")
        second = lib.save_async()
        lib.append(["solo in memoria"])
        lib.close()
        first.result()
        second.result()
        restored = self.reload()
        self.assertEqual(restored.current["items"], [])
        self.assertEqual(restored.current["name"], "Altra")
        self.assertEqual(next(iter(restored.entries.values()))["items"], self.paths[1:])
        self.assertEqual(restored.queue.index, 0)
        self.assertEqual(restored.queue.items, lib.queue.items)

    def test_uncommitted_process_crash_and_future_schema(self):
        import subprocess
        import sys

        lib = self.reload()
        lib.append(self.paths)
        lib.start_queue(1)
        lib.save()
        lib.close()
        code = """
import os, sqlite3, sys
db = sqlite3.connect(sys.argv[1])
db.execute('BEGIN IMMEDIATE')
db.execute('DELETE FROM entries')
db.execute('DELETE FROM queue')
os._exit(17)
"""
        result = subprocess.run([sys.executable, "-B", "-c", code, str(lib.database)])
        self.assertEqual(result.returncode, 17)
        restored = self.reload()
        self.assertEqual(restored.queue.items, lib.queue.items)
        self.assertEqual(restored.entries, lib.entries)
        db = sqlite3.connect(lib.database)
        try:
            db.execute("PRAGMA user_version=999")
        finally:
            db.close()
        with self.assertRaises(ValueError):
            restored.load()
        with self.assertRaises(ValueError):
            restored.save()

    def test_queue_order_across_shuffle_cycles(self):
        lib = self.reload()
        lib.append(self.paths + ["d", "e"])
        lib.start_queue(0)
        q = lib.queue
        visited = [q.index]
        for _ in range(49):
            q.step(1, True)
            self.assertNotEqual(visited[-1], q.index)
            visited.append(q.index)
        for start in range(0, 50, 5):
            self.assertEqual(sorted(visited[start:start+5]), list(range(5)))

    def test_source_change_during_import_does_not_publish(self):
        lib = self.store
        lib.path.write_text(json.dumps(self.v1))
        old = lib._sources()
        with patch.object(lib, "_sources", side_effect=[old, {}]), self.assertRaises(ValueError):
            lib.load()
        self.assertFalse(lib.database.exists())
        self.assertFalse(lib.writable)
        self.assertEqual(lib.path.read_bytes(), old[lib.path])

    def test_rollback_export_keeps_other_files_and_duplicate_order(self):
        lib = self.reload()
        lib.append(self.paths)
        lib.start_queue(2)
        lib.create("Seconda")
        lib.append(["new.ogg"])
        lib.save()
        lib.close()
        export = self.root / "downgrade"
        export.mkdir()
        old = Library(export)
        lib.export_v1(old.path)
        old.load()
        self.assertEqual(old.active, lib.active)
        self.assertEqual(list(old.entries), list(lib.entries))
        self.assertEqual(old.current["items"], ["new.ogg"])
        self.assertEqual(next(iter(old.entries.values()))["items"], self.paths)
        self.assertEqual(next(iter(old.entries.values()))["idx"], 2)
