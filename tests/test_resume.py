import os
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

os.environ["QT_QPA_PLATFORM"] = "offscreen"
import player
from library_store import ResumePoint, SQLiteLibrary, _SCHEMA


class ResumeTests(unittest.TestCase):
    def setUp(self):
        self.app = player.QApplication.instance() or player.QApplication([])
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.object(Path, "home", return_value=self.root))
        self.enterContext(patch.object(player, "SETTINGS_PATH", self.root / "settings.json"))
        self.enterContext(patch.object(player.MediaPlayer, "_init_tray"))
        self.enterContext(patch.object(player.Covers, "get", return_value=None))
        bus = self.enterContext(patch.object(player, "QDBusConnection"))
        bus.sessionBus.return_value.isConnected.return_value = False
        self.mpv = self.enterContext(patch.object(player.mpv, "MPV")).return_value
        self.mpv.command.return_value = {"playlist_entry_id": 1}
        self.mpv.duration = 90.0
        self.mpv.time_pos = 0.0
        self.mpv.eof_reached = self.mpv.seeking = False
        self.mpv.seekable = True
        self.media = self.root / "track.wav"
        self.media.write_bytes(b"test")
        self.directory = self.root / ".config/beatframe"
        store = SQLiteLibrary(self.directory)
        store.load()
        store.append([str(self.media), str(self.media)])
        store.start_queue(1)
        self.point = ResumePoint(store.queue.current.id, 21.89352, *player.MediaPlayer._stamp(self.media))
        store.resume = self.point
        store.save()
        store.close()

    def open(self):
        w = player.MediaPlayer()
        self.addCleanup(w.close)
        w.tmr.stop()
        return w

    def read(self):
        lib = SQLiteLibrary(self.directory)
        lib.load()
        return lib

    def loaded(self, w):
        w._handle_playback((1, None, None, None))

    def test_exact_restore_stays_paused_without_writes(self):
        w = self.open()
        self.assertTrue(self.mpv.pause)
        self.assertFalse(w.play_requested)
        self.loaded(w)
        self.mpv.command.assert_called_with("seek", str(self.point.seconds), "absolute+exact")
        self.assertEqual(w.mpris_status(), "Paused")
        self.mpv.time_pos = 21.89
        w._checkpoint_due = 0
        w._prog()
        w.close()
        lib = self.read()
        self.assertEqual(lib.resume, self.point)
        self.assertEqual(lib._revision, 1)

    def test_checkpoint_interval_dedup_and_final(self):
        w = self.open()
        self.loaded(w)
        w.toggle()
        self.mpv.time_pos = 26.0
        with patch("player.time.monotonic", return_value=w._checkpoint_due - 1):
            w._prog()
        self.assertEqual(w.library.resume, self.point)
        with patch("player.time.monotonic", return_value=w._checkpoint_due):
            w._prog()
            for _ in range(40):
                w._prog()
        w.library.flush()
        self.assertEqual(self.read()._revision, 2)
        w.toggle()
        w._checkpoint_due = 0
        w._prog()
        w.library.flush()
        self.assertEqual(self.read()._revision, 2)
        w.toggle()
        self.mpv.time_pos = 28.173
        w.close()
        self.assertEqual(self.read().resume.seconds, 28.173)

    def test_missing_then_reconnected(self):
        moved = self.root / "offline"
        self.media.rename(moved)
        w = self.open()
        self.mpv.command.assert_not_called()
        self.assertFalse(w.has_session)
        self.assertEqual(self.read().resume, self.point)
        moved.rename(self.media)
        w.toggle()
        self.assertTrue(self.mpv.pause)
        self.loaded(w)
        self.assertTrue(w.playing)
        self.mpv.command.assert_called_with("seek", str(self.point.seconds), "absolute+exact")

    def test_replaced_media_ignores_old_time(self):
        self.media.write_bytes(b"replacement")
        w = self.open()
        w.library.flush()
        self.mpv.command.assert_not_called()
        self.assertIsNone(self.read().resume)

    def test_stale_load_after_next_duplicate(self):
        w = self.open()
        self.mpv.command.return_value = {"playlist_entry_id": 2}
        w.next()
        self.loaded(w)
        w._handle_playback((2, None, None, None))
        self.assertEqual(w.queue.index, 0)
        self.assertEqual(self.mpv.command.call_count, 2)
        w.library.flush()
        self.assertIsNone(self.read().resume)

    def test_seek_outside_duration(self):
        self.mpv.duration = 2
        w = self.open()
        self.loaded(w)
        self.assertEqual(self.mpv.command.call_count, 1)
        self.assertTrue(self.mpv.pause)
        w.library.flush()
        self.assertIsNone(self.read().resume)

    def test_no_autoplay_on_startup_eof(self):
        w = self.open()
        self.loaded(w)
        w._handle_playback((1, player.mpv.MpvEventEndFile.EOF, 0, None))
        self.assertFalse(w.has_session)
        self.assertEqual(w.queue.index, 1)
        w.library.flush()
        self.assertIsNone(self.read().resume)

    def test_close_during_explicit_seek(self):
        w = self.open()
        self.loaded(w)
        w._seek_to_val(500)
        self.mpv.seeking = True
        w.close()
        self.assertEqual(self.read().resume.seconds, 45)

    def test_upgrade_v2_and_backup(self):
        old = SQLiteLibrary(self.root)
        db = sqlite3.connect(old.database)
        try:
            db.executescript(_SCHEMA)
            db.execute("INSERT INTO playlists VALUES('A',0,'Test',0)")
            db.execute("INSERT INTO tracks VALUES(1,'x.wav')")
            db.execute("INSERT INTO entries VALUES('e','A',0,1)")
            db.execute("INSERT INTO queue VALUES('q',0,1,'e')")
            db.execute("INSERT INTO session VALUES(1,'A',0,7,'{}')")
            db.commit()
        finally:
            db.close()
        old.load()
        self.assertIsNone(old.resume)
        self.assertEqual(old.queue.current.path, "x.wav")
        self.assertEqual(old._revision, 7)
        old.resume = ResumePoint("q", 2.5, 1, 2)
        old.save()
        copy = SQLiteLibrary(self.root / "restored")
        copy.database.parent.mkdir()
        old.backup(copy.database)
        old.close()
        copy.load()
        self.assertEqual(copy.resume, old.resume)
        self.assertEqual(copy.entries, old.entries)

    def test_non_seekable_stays_paused(self):
        self.mpv.seekable = False
        w = self.open()
        self.loaded(w)
        w.library.flush()
        self.assertIsNone(self.read().resume)
        self.assertTrue(self.mpv.pause)
        self.assertEqual(self.mpv.command.call_count, 1)

    def test_checkpoint_does_not_write_playlist_rows(self):
        w = self.open()
        self.loaded(w)
        w.toggle()
        db = sqlite3.connect(w.library.database)
        try:
            for table in ("playlists", "tracks", "queue", "entries"):
                for action in ("UPDATE", "DELETE", "INSERT"):
                    db.execute(f"CREATE TRIGGER forbid_{table}_{action} BEFORE {action} ON {table} "
                               "BEGIN SELECT RAISE(FAIL, 'unexpected write'); END")
        finally:
            db.close()
        self.mpv.time_pos = 34.375
        w._checkpoint_due = 0
        w._prog()
        w.library.flush()
        self.assertEqual(self.read().resume.seconds, 34.375)
