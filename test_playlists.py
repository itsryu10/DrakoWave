import json
import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

os.environ["QT_QPA_PLATFORM"] = "offscreen"
import player
from playlists import Library
from library_store import SQLiteLibrary


class PlaylistTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.lib = Library(self.root)

    def test_migration_and_export(self):
        original = '{"items":["/z.mp3","/è.wav","/z.mp3"],"idx":2}'
        self.lib.legacy.write_text(original)
        self.lib.load()
        self.lib.export(self.root / "export.json")
        self.assertEqual(json.loads((self.root / "export.json").read_text()), json.loads(original))
        self.lib.rename("Viaggio")
        self.lib.save()
        another = Library(self.root)
        another.load()
        self.assertEqual(another.entries, self.lib.entries)
        self.assertEqual(another.active, self.lib.active)
        with self.assertRaises(ValueError):
            another.export(self.lib.legacy)
        self.assertEqual(self.lib.legacy.read_text(), original)

    def test_invalid_archive_is_preserved(self):
        for path in (self.lib.legacy, self.lib.path):
            path.write_text("{")
            with self.assertRaises(ValueError):
                self.lib.load()
            with self.assertRaises(ValueError):
                self.lib.save()
            self.assertEqual(path.read_text(), "{")

    def test_failed_replace_preserves_previous_save(self):
        self.lib.load()
        previous = self.lib.path.read_bytes()
        self.lib.create()
        with patch.object(Path, "replace", side_effect=OSError), self.assertRaises(OSError):
            self.lib.save()
        self.assertEqual(self.lib.path.read_bytes(), previous)

    def test_names_and_last_deletion(self):
        self.lib.load()
        first = self.lib.active
        self.lib.create()
        self.assertEqual(self.lib.current["name"], "Playlist 2")
        for name in (" playlist 1 ", "  "):
            with self.assertRaises(ValueError):
                self.lib.rename(name)
        self.lib.delete()
        self.lib.delete()
        self.assertNotEqual(first, self.lib.active)
        self.assertEqual(self.lib.current["items"], [])

    def test_sidebar(self):
        self.app = player.QApplication.instance() or player.QApplication([])
        with patch.object(Path, "home", return_value=self.root), patch.object(player.mpv, "MPV"), \
                patch.object(player.MediaPlayer, "_init_tray"), patch.object(player, "QDBusConnection"), \
                patch.object(player, "SETTINGS_PATH", self.root / "settings.json"):
            player.QDBusConnection.sessionBus.return_value.isConnected.return_value = False
            win = player.MediaPlayer()
            self.addCleanup(win.close)
            covers = patch.object(win.covers, "get", return_value=None)
            covers.start()
            self.addCleanup(covers.stop)
            win.p.command.return_value = {"playlist_entry_id": 1}
            win.toggle_playlist()
            panel = win.pl_panel
            first = win.library.active
            win._append_tracks(["/a.mp3", "/b.mp3"])
            with patch.object(player.QInputDialog, "getText", return_value=("Copia", True)):
                panel._name("Duplica")
            self.assertTrue(win.play_requested)
            win.remove_i(0)
            self.assertEqual(win.playlist, ["/b.mp3"])
            panel.selector.activated.emit(0)
            self.assertEqual(win.playlist, ["/a.mp3", "/b.mp3"])
            win.library.flush()
            saved = SQLiteLibrary(win.library.path.parent)
            saved.load()
            self.assertEqual(saved.active, first)
            self.assertEqual(saved.entries, win.library.entries)
            for answer, count in (("No", 2), ("Yes", 1)):
                with patch.object(player.QMessageBox, "question",
                                  return_value=getattr(player.QMessageBox.StandardButton, answer)):
                    panel._delete()
                self.assertEqual(panel.selector.count(), count)
            win.library.flush()
            restored = SQLiteLibrary(win.library.path.parent)
            restored.load()
            self.assertEqual(restored.active, win.library.active)
            self.assertEqual(restored.current["items"], ["/b.mp3"])
            self.assertNotIn(first, restored.entries)
