from language import tr
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

os.environ["QT_QPA_PLATFORM"] = "offscreen"
from PyQt6.QtCore import QMimeData, QPointF, QThreadPool, QUrl, Qt, QItemSelectionModel
from PyQt6.QtGui import QDropEvent, QImage
from PyQt6.QtTest import QTest
import player
from collections_store import Collections, HISTORY_LIMIT
from covers import Track
from library_store import SQLiteLibrary
from playlist_models import MIME, moved


class AdvancedTests(unittest.TestCase):
    def test_device_volume_switch_and_stale_result(self):
        device = self.win.navigation.catalogs["Dispositivi"]
        device.timer.stop()
        QThreadPool.globalInstance().waitForDone(3000)
        self.app.processEvents()
        first, second = self.root / "one", self.root / "two"
        first.mkdir()
        second.mkdir()
        device.phones.volumes = {first: "iPhone 17", second: "Pixel 8"}
        with patch("devices.media", return_value=[]) as scan:
            device.receive(((first, second), ("USB",)))
            old = device.token
            device.selector.setCurrentIndex(1)
            self.assertTrue(old.is_set())
            device.add(old, (first, "stale", False, "stale", None))
            QThreadPool.globalInstance().waitForDone(3000)
            self.app.processEvents()
            self.assertEqual(device.list.count(), 0)
            self.assertFalse(device.scanning)
            self.assertIn(tr("Nessun brano riproducibile trovato. I contenuti protetti da DRM non sono supportati."), device.summary.text())
            self.assertEqual(device.selector.currentData(), second)
            self.assertEqual({call.args[0] for call in scan.call_args_list}, {(first,), (second,)})

    def test_device_readonly_disconnect(self):
        from devices import media
        from threading import Event
        from covers import Track
        w = self.win
        device = w.navigation.catalogs["Dispositivi"]
        before = w.queue.items
        (self.root / "link.wav").symlink_to(self.paths[0])
        with patch("devices.inspect_file", return_value={"audio": {}}), patch(
                "devices.read_track", return_value=Track("Test")):
            rows = list(media([self.root], Event()))
        self.assertEqual(len(rows), 4)
        device.add(device.token, rows[0])
        item = device.list.item(0)
        device.search.setText("missing")
        self.assertTrue(item.isHidden())
        device.search.clear()
        device.kind.setCurrentIndex(1)
        self.assertTrue(item.isHidden())
        device.kind.setCurrentIndex(0)
        self.assertFalse(item.isHidden())
        device.play(item)
        self.assertEqual(w.library.external_root, self.root)
        self.assertEqual(self.restored().queue.items, before)
        device.receive(((), ()))
        self.assertFalse(w.has_session)
        self.assertEqual(w.queue.items, before)

    init_tray = staticmethod(player.MediaPlayer._init_tray)
    def setUp(self):
        self.app = player.QApplication.instance() or player.QApplication([])
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.object(Path, "home", return_value=self.root))
        self.enterContext(patch.object(player, "SETTINGS_PATH", self.root / "settings.json"))
        self.enterContext(patch.object(player.mpv, "MPV"))
        self.enterContext(patch.object(player.MediaPlayer, "_init_tray"))
        bus = self.enterContext(patch.object(player, "QDBusConnection"))
        bus.sessionBus.return_value.isConnected.return_value = False
        self.win = w = player.MediaPlayer()
        self.addCleanup(w.close)
        w.tmr.stop()
        w.p.command.return_value = {"playlist_entry_id": 1}
        w.p.duration = 90
        w.p.seeking = w.p.paused_for_cache = False
        self.enterContext(patch.object(w.covers, "get", return_value=None))
        self.paths = [str(self.root / f"{name}.wav") for name in ("Èco", "B", "Èco", "D", "E")]
        for path in self.paths:
            Path(path).write_bytes(b"untouched")
        w._append_tracks(self.paths)
        w._handle_playback((1, None, None, None))
        if not w.expanded:
            w.toggle_playlist()
        w.navigation.open("Playlist")
        self.panel = w.pl_panel
        w.show()
        self.app.processEvents()

    def tearDown(self):
        QThreadPool.globalInstance().waitForDone(2000)
        self.app.processEvents()
        for path in self.paths:
            self.assertEqual(Path(path).read_bytes(), b"untouched")

    def restored(self):
        self.win.library.flush()
        saved = SQLiteLibrary(self.win.library.database.parent)
        saved.load()
        return saved

    def select(self, *positions):
        p = self.panel
        p.list.clearSelection()
        for pos in positions:
            p.list.selectionModel().select(p.proxy.index(pos, 0), QItemSelectionModel.SelectionFlag.Select |
                                           QItemSelectionModel.SelectionFlag.Rows)

    def test_filter_duplicates_selection_and_undo(self):
        p = self.panel
        old = self.win.library.current["ids"]
        self.select(0, 1, 2, 4)
        p.search.setText("ÈCO")
        p.filter()
        self.assertEqual(p.proxy.rowCount(), 2)
        self.assertEqual([x[0] for x in p.selected()], [old[0], old[2]])
        p._remove()
        self.assertEqual(self.win.playlist, [self.paths[i] for i in [1, 3, 4]])
        self.assertTrue(self.win.playing)
        self.assertEqual(len(self.win.queue.items), 5)
        p.undo_remove()
        self.assertEqual(self.restored().current["ids"], old)

    def test_search_artist_album_and_title(self):
        p = self.panel
        self.win.covers.tracks[self.paths[1]] = Track("Il CIELO", "ÉLÈNE", "Autunno")
        p.search.setText("autunno e\u0301lène cielo")
        QTest.qWait(220)
        self.assertEqual(p.proxy.rowCount(), 1)
        p.play_row(p.proxy.index(0, 0))
        self.assertEqual(self.win.queue.index, 1)
        self.assertEqual(len(self.win.queue.items), 5)
        p.escape()
        self.assertEqual(p.proxy.rowCount(), 5)

    def test_drag_block_and_copy(self):
        p = self.panel
        old = p.tracks.rows
        self.select(0, 2)
        pairs = p.selected()
        p.drag = (b"valid", p.destination(), old, pairs)
        mime = QMimeData()
        mime.setData(MIME, b"valid")
        event = QDropEvent(QPointF(0, 0), Qt.DropAction.CopyAction, mime,
                           Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier)
        p.drop(event, p.destination(), 5)
        self.assertTrue(event.isAccepted())
        self.assertEqual(p.tracks.rows, [old[i] for i in (1, 3, 4, 0, 2)])
        self.assertEqual(self.win.idx, 3)
        p.drop(event, p.destination(), 0)
        self.assertFalse(event.isAccepted())
        self.assertEqual(p.selected(), pairs)
        p.copy_to(("favorites", None), pairs)
        self.assertEqual(self.restored().collections.favorites, (self.paths[0],))
        self.assertEqual(moved(old, [old[0][0], old[1][0]], 1), old)
        self.assertEqual(self.win.p.command.call_count, 1)

    def test_url_drop_does_not_start_playback(self):
        p = self.panel
        mime = QMimeData()
        mime.setUrls([QUrl.fromLocalFile(self.paths[4]), QUrl.fromLocalFile(self.paths[1])])
        event = QDropEvent(QPointF(), Qt.DropAction.CopyAction, mime,
                           Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier)
        p.drop(event, p.destination(), 1)
        QThreadPool.globalInstance().waitForDone(2000)
        self.app.processEvents()
        self.assertEqual(self.win.playlist[1:3], [self.paths[4], self.paths[1]])
        self.assertEqual(self.win.p.command.call_count, 1)

    def test_queue_priority_detach_and_empty(self):
        w, p = self.win, self.panel
        self.select(3, 4)
        w.toggle_shuf()
        p.enqueue(p.selected(), after=True)
        self.assertEqual(w.p.command.call_count, 1)
        w.next()
        self.assertEqual(w.queue.current.path, self.paths[3])
        w.next()
        self.assertEqual(w.queue.current.path, self.paths[4])
        w.toggle_shuf()
        p.switch("queue")
        w.toggle_rep()
        self.select(w.queue.index)
        current = w.queue.current
        p._remove()
        self.assertTrue(w.queue.detached)
        self.assertEqual(w.queue.current, current)
        self.assertFalse(w.rep)
        self.assertTrue(self.restored().queue.detached)
        self.assertNotIn(current, w.queue.visible)
        w._handle_playback((1, player.mpv.MpvEventEndFile.EOF, 0, None))
        self.assertEqual(w.queue.current.path, self.paths[1])
        p._remove(all_rows=True)
        self.assertEqual(len(w.queue.visible), 0)
        w._handle_playback((1, player.mpv.MpvEventEndFile.EOF, 0, None))
        self.assertIsNone(self.restored().queue.current)
        self.assertFalse(w.has_session)

    def test_custom_covers_and_reset(self):
        w, p = self.win, self.panel
        path = self.root / "cover.png"
        image = QImage(100, 150, QImage.Format.Format_RGB32)
        image.fill(player.QColor("red"))
        image.save(str(path))
        with patch.object(player.QFileDialog, "getOpenFileName", return_value=(str(path), "")):
            p.choose_art("track", self.paths[:2])
            p.choose_art("playlist", [w.library.active])
        self.assertEqual(len(self.restored().collections.artwork), 3)
        self.assertGreater(w.cov.pixmap().toImage().pixelColor(80, 80).red(), 240)
        w._on_theme_changed("barra")
        self.assertFalse(w.bar.cov.pixmap().isNull())
        p.set_art("track", self.paths[:2], None)
        self.assertTrue(w.cov.pixmap().isNull())
        self.assertEqual(len(self.restored().collections.artwork), 1)
        self.assertTrue(path.exists())

    def test_favorites_and_history(self):
        w, p = self.win, self.panel
        p.favorite(self.paths, True)
        p.switch("favorites")
        self.assertEqual(p.proxy.rowCount(), 4)
        self.select(0, 2)
        p._remove()
        self.assertEqual(p.proxy.rowCount(), 2)
        p.undo_remove()
        self.assertEqual(p.proxy.rowCount(), 4)
        w.record_listen(eof=True)
        self.assertFalse(w.library.collections.history)
        p.switch("history")
        p.toggle_history()
        with patch("player.time.monotonic") as clock:
            for i in range(7):
                clock.return_value = i
                w.record_listen(i + (30 if i >= 2 else 0))
            self.assertEqual(len(w.library.collections.history), 1)
            w.record_listen(38)
        self.assertEqual(len(self.restored().collections.history), 1)
        self.assertEqual(p.proxy.rowCount(), 1)
        self.select(0)
        p._remove()
        self.assertFalse(self.restored().collections.history)
        self.assertEqual(len(self.restored().collections.favorites), 4)

    def test_history_limit(self):
        data = Collections(enabled=True)
        for _ in range(HISTORY_LIMIT+2):
            data = data.listen(self.win.queue.current)
        self.assertEqual(len(data.history), HISTORY_LIMIT)

    def test_history_partial_undo_preserves_order(self):
        w, p = self.win, self.panel
        data = Collections(enabled=True)
        for item in w.queue.items:
            data = data.listen(item)
        w.library.collections = data
        p.switch("history")
        p.save_changes()
        self.select(1, 3)
        p.remove.click()
        self.assertEqual(len(self.restored().collections.history), 3)
        p.undo_remove()
        self.assertEqual(self.restored().collections.history, data.history)

    def test_export_cannot_replace_audio(self):
        for export in (self.win.library.export, self.win.library.export_v1):
            with self.assertRaises(ValueError):
                export(Path(self.paths[0]))

    def test_queue_undo_and_source_identity(self):
        w, p = self.win, self.panel
        p.switch("queue")
        original = w.queue.items
        self.select(0, 3)
        p._remove()
        self.assertTrue(w.queue.detached)
        p.undo_remove()
        self.assertEqual(self.restored().queue.items, original)
        self.select(2, 4)
        p.play_selected()
        self.assertEqual([x.source for x in w.queue.items], [original[i].source for i in (2, 4)])

    def test_copy_menu_and_filter_reorder(self):
        w, p = self.win, self.panel
        first = w.library.active
        w.library.create("Altra")
        other = w.library.active
        w.library.active = first
        p.search.setText("Èco")
        p.filter()
        self.select(0, 1)
        p.nudge(1)
        self.assertEqual(w.playlist, self.paths)
        menu = player.QMenu(p)
        p.populate(menu)
        copy = next(a.menu() for a in menu.actions() if a.text() == tr("Copia in playlist"))
        next(a for a in copy.actions() if a.text() == "Altra").trigger()
        entry = self.restored().entries[other]
        self.assertEqual(entry["items"], [self.paths[0]] * 2)
        self.assertEqual(len(set(entry["ids"])), 2)
        move = next(a.menu() for a in menu.actions() if a.text() == tr("Sposta in playlist"))
        queue = w.queue.items
        move.actions()[0].trigger()
        restored = self.restored()
        self.assertEqual(restored.entries[other]["items"], [self.paths[0]] * 4)
        self.assertEqual(len(restored.entries[first]["items"]), len(self.paths)-2)
        self.assertEqual(w.queue.items, queue)

    def test_cancel_import_and_ignore_stale_search(self):
        p = self.panel
        stale = p.tracks.cancel
        p.import_files([str(self.root)], p.destination(), 0)
        p.escape()
        p.switch("queue")
        p.tracks._receive(stale, {self.paths[0]: "obsolete"})
        QThreadPool.globalInstance().waitForDone(2000)
        self.app.processEvents()
        self.assertNotEqual(p.tracks.keys[self.paths[0]], "obsolete")
        self.assertEqual(self.win.playlist, self.paths)

    def test_explicit_stop_ignores_late_eof(self):
        w, p = self.win, self.panel
        p.switch("queue")
        p._remove(all_rows=True)
        self.assertTrue(w.has_session)
        w.stop_playback()
        w._handle_playback((1, player.mpv.MpvEventEndFile.EOF, 0, None))
        self.assertFalse(w.has_session)
        self.assertFalse(self.restored().queue.items)
        self.assertIsNone(w.covers.current)
        self.assertEqual(w.sl.value(), 0)
        w.p.command.assert_called_with("stop")

    def test_tray_commands_keep_queue(self):
        w, p = self.win, self.panel
        with patch.object(player.QSystemTrayIcon, "isSystemTrayAvailable", return_value=True), \
                patch.object(player.QSystemTrayIcon, "show"):
            self.init_tray(w)
            toggle, previous, following = w.tray.contextMenu().actions()[:3]
            p.switch("favorites")
            toggle.trigger()
            self.assertTrue(w.p.pause)
            following.trigger()
            self.assertEqual(w.queue.index, 1)
            previous.trigger()
            self.assertEqual(w.queue.index, 0)

    def test_short_eof_and_no_buffering(self):
        w = self.win
        self.panel.toggle_history()
        w.p.duration = 2
        w._handle_playback((1, None, None, None))
        w.p.paused_for_cache = True
        for n in range(10):
            w.record_listen(n)
        self.assertFalse(w.library.collections.history)
        w._handle_playback((1, player.mpv.MpvEventEndFile.EOF, 0, None))
        self.assertEqual(len(self.restored().collections.history), 1)


class CollectionStorageTests(unittest.TestCase):
    def test_locked_and_failed_writes_retry(self):
        import sqlite3
        with TemporaryDirectory() as td:
            lib = SQLiteLibrary(Path(td))
            lib.load()
            lib.collections = lib.collections.favorite(["x"], True)
            lock = sqlite3.connect(lib.database)
            try:
                lock.execute("BEGIN IMMEDIATE")
                with self.assertRaises(OSError):
                    lib.save()
            finally:
                lock.close()
            for error in (PermissionError("denied"), sqlite3.OperationalError("disk full")):
                with patch("library_store.write_collections", side_effect=error):
                    with self.assertRaises(OSError):
                        lib.save()
                other = SQLiteLibrary(Path(td))
                other.load()
                self.assertFalse(other.collections.favorites)
            lib.save()
            lib.close()
            other.load()
            self.assertEqual(other.collections.favorites, ("x",))

    def test_v3_resume_and_full_backup(self):
        import sqlite3
        from library_store import _SCHEMA, _upgrade_session, ResumePoint
        with TemporaryDirectory() as td:
            lib = SQLiteLibrary(Path(td))
            db = sqlite3.connect(lib.database)
            try:
                db.executescript(_SCHEMA)
                db.execute("INSERT INTO playlists VALUES('A',0,'Test',0)")
                db.execute("INSERT INTO tracks VALUES(1,'x.wav')")
                db.execute("INSERT INTO entries VALUES('e','A',0,1)")
                db.execute("INSERT INTO queue VALUES('q',0,1,'e')")
                db.execute("INSERT INTO session VALUES(1,'A',0,7,'{}')")
                _upgrade_session(db)
                db.execute("UPDATE session SET resume_id='q', seconds=8.5, file_size=20, mtime_ns=1")
                db.commit()
            finally:
                db.close()
            lib.load()
            self.assertEqual(lib.resume, ResumePoint("q", 8.5, 20, 1))
            self.assertFalse(lib.collections.enabled)
            lib.collections = Collections(enabled=True).listen(lib.queue.current).favorite(["x.wav"], True)
            lib.queue.enqueue([("y", "y.wav")], playing=True, after=True)
            lib.save()
            copy = SQLiteLibrary(Path(td) / "backup")
            copy.database.parent.mkdir()
            lib.backup(copy.database)
            lib.close()
            copy.load()
            self.assertEqual(copy.collections, lib.collections)
            self.assertEqual(copy.queue.state(), lib.queue.state())
            self.assertEqual(copy.resume, lib.resume)
            copy.queue.step(1, shuffle=True)
            self.assertEqual(copy.queue.current.path, "y.wav")
