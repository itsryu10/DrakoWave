from itertools import count
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

os.environ["QT_QPA_PLATFORM"] = "offscreen"
import player


class PlaybackTests(unittest.TestCase):
    def setUp(self):
        self.app = player.QApplication.instance() or player.QApplication([])
        root = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.object(Path, "home", return_value=root))
        self.enterContext(patch.object(player, "SETTINGS_PATH", root / "settings.json"))
        self.enterContext(patch.object(player.mpv, "MPV"))
        self.enterContext(patch.object(player.MediaPlayer, "_init_tray"))
        bus = self.enterContext(patch.object(player, "QDBusConnection"))
        bus.sessionBus.return_value.isConnected.return_value = False
        self.w = w = player.MediaPlayer()
        self.addCleanup(w.close)
        w.tmr.stop()
        self.enterContext(patch.object(w.covers, "get", return_value=None))
        ids = count(1)
        w.p.command.side_effect = lambda *args: {"playlist_entry_id": next(ids)}
        w._append_tracks(["a.mp3", "a.mp3", "v.mp4"])
        self.end = player.mpv.MpvEventEndFile

    def event(self, reason=None):
        self.w._handle_playback((self.w._active_entry_id, reason, -1, None))

    def test_switch_while_loading_pause_and_delete(self):
        w = self.w
        original = w.library.active
        w.library.create()
        w.playlist_changed()
        self.assertTrue(w._loading)
        self.event()
        self.assertTrue(w.playing)
        track = w.mpris_metadata()["mpris:trackid"].path()
        self.assertTrue(w.has_tracks)
        w.toggle()
        w.library.active = original
        w.playlist_changed()
        self.assertTrue(w.is_current_row(0))
        w.remove_i(0)
        self.assertFalse(w.is_current_row(0))
        w.library.delete()
        w.playlist_changed()
        self.assertEqual(w.mpris_status(), "Paused")
        self.assertEqual(track, w.mpris_metadata()["mpris:trackid"].path())
        self.assertEqual(w.p.command.call_count, 1)
        w.toggle()
        self.event(self.end.EOF)
        self.event()
        self.assertEqual(w.queue.index, 1)
        self.assertNotEqual(track, w.mpris_metadata()["mpris:trackid"].path())
        self.event(self.end.EOF)
        w.p.track_list = [{"type": "video"}]
        self.event()
        self.assertTrue(w.video.isVisible())
        w.p.track_list = [{"type": "video", "albumart": True}]
        self.event(self.end.EOF)
        self.assertEqual(w.queue.index, 2)
        self.assertFalse(w.has_session)
        self.assertFalse(w.video.isVisible())
        w.prev()
        self.assertEqual(w.queue.index, 1)

    def test_stale_events_and_repeat(self):
        w = self.w
        old = w._active_entry_id
        w.next()
        w._handle_playback((old, self.end.EOF, 0, None))
        w._handle_playback((old, None, None, None))
        self.assertTrue(w._loading)
        self.assertEqual(w.queue.index, 1)
        w.toggle_rep()
        self.assertEqual(w.p.loop_file, "inf")
        self.event(self.end.EOF)
        self.assertEqual(w.queue.index, 1)
        w.next()
        self.assertEqual(w.queue.index, 2)
        w.toggle_rep()
        self.assertEqual(w.p.loop_file, "no")

    def test_all_missing_stop_and_explicit_play_wins(self):
        w = self.w
        self.event(self.end.EOF)
        for _ in range(3):
            self.event(self.end.ERROR)
            self.app.processEvents()
        self.assertFalse(w.has_session)
        self.assertEqual(w.p.command.call_count, 4)
        self.assertEqual(len(w.playlist), 3)
        w.play_i(0)
        self.event(self.end.EOF)
        self.event(self.end.ERROR)
        w.play_i(0)
        self.app.processEvents()
        self.assertEqual(w.queue.index, 0)
        self.assertTrue(w._loading)

    def test_add_to_another_list_and_resume_after_restart(self):
        w = self.w
        self.event()
        w.library.create()
        w.playlist_changed()
        with patch.object(player.QFileDialog, "getOpenFileNames", return_value=(["d.mp3"], "")):
            w.add_tracks()
        self.assertEqual(w.playlist, ["d.mp3"])
        self.assertEqual(w.p.command.call_count, 1)
        self.assertEqual(w.queue.current.path, "a.mp3")
        w.next()
        w.library.flush()
        saved = player.SQLiteLibrary(w.library.database.parent)
        saved.load()
        self.assertEqual(saved.queue.index, 1)
        self.assertEqual(saved.current["items"], ["d.mp3"])
        self.assertEqual(saved.queue.current, w.queue.current)
        w.play_i(0)
        self.assertEqual(w.queue.current.path, "d.mp3")
        self.assertEqual(len(w.queue.items), 1)
        w.toggle_shuf()
        w.next()
        self.assertEqual(w.queue.current.path, "d.mp3")

    def test_redirect_followed_by_late_end(self):
        w = self.w
        old = w._active_entry_id
        w._handle_playback((old, self.end.REDIRECT, 0, 88))
        w._handle_playback((old, self.end.EOF, 0, None))
        self.assertEqual(w._active_entry_id, 88)
        self.event()
        self.assertEqual(w.mpris_status(), "Playing")
        self.assertEqual(w.p.command.call_count, 1)
