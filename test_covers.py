import os
import subprocess
import tempfile
import time
import unittest
import wave
from io import BytesIO
from pathlib import Path
from threading import Event
from types import SimpleNamespace
from unittest.mock import patch

os.environ["QT_QPA_PLATFORM"] = "offscreen"
from mutagen.flac import FLAC, Picture
from mutagen.mp3 import MP3
from mutagen.mp4 import MP4, MP4Cover
from mutagen.wave import WAVE
from mutagen.id3 import APIC, TALB, TIT2, TPE1
from PIL import Image
from PyQt6.QtWidgets import QApplication, QStyleOptionViewItem
from PyQt6.QtGui import QPixmap, QPainter
from PyQt6.QtCore import QRect, QThread, QThreadPool

import covers
import player

APP = QApplication([])
QUERY = ("artist", "record")
RELEASE = {"title": "Record", "artist-credit": [{"name": "Artist"}],
           "release-group": {"id": "group"}, "id": "12345678-1234-1234-1234-123456789abc"}


def png(color):
    data = BytesIO()
    Image.new("RGB", (36, 48), color).save(data, "PNG")
    return data.getvalue()


class CoverTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.enterContext(patch.object(covers, "CACHE", self.root / "cache"))
        self.net = self.enterContext(patch.object(covers, "urlopen", side_effect=AssertionError))
        self.path = self.root / "private.wav"
        with wave.open(str(self.path), "wb") as w:
            w.setparams((1, 2, 8000, 0, "NONE", ""))
            w.writeframes(bytes(16000))
        audio = WAVE(self.path)
        audio.add_tags()
        for tag in (TALB(text="Record"), TPE1(text="Artist"), TIT2(text="Song")):
            audio.tags.add(tag)
        audio.save()

    def read(self):
        return covers.read_track(str(self.path), player.ALL_EXTS)

    def test_unknown_container_uses_filename_and_sidecar(self):
        (self.root / "film.png").write_bytes(png("blue"))
        with patch.object(covers, "MutagenFile", return_value=None), patch.object(covers, "_diagnose") as log:
            track = covers.read_track(str(self.root / "film.mkv"), player.ALL_EXTS)
        log.assert_not_called()
        self.assertEqual(track.title, "film")
        self.assertIsNotNone(track.image)

    def test_priority(self):
        (self.root / "cover.png").write_bytes(png("blue"))
        track = self.read()
        self.assertEqual((track.title, track.artist, track.album, track.seconds), ("Song", "Artist", "Record", 1))
        self.assertEqual(track.image.pixelColor(0, 0).blue(), 255)
        (self.root / "other.mp3").touch()
        self.assertIsNone(self.read().image)
        self.path.with_suffix(".png").write_bytes(png("red"))
        self.assertEqual(self.read().image.pixelColor(0, 0).red(), 255)
        audio = WAVE(self.path)
        audio.tags.add(APIC(type=3, mime="image/png", data=png("lime")))
        audio.save()
        self.assertEqual(self.read().image.pixelColor(0, 0).green(), 255)
        self.net.assert_not_called()

    def test_lookup_and_disk(self):
        self.net.side_effect = [BytesIO(covers.json.dumps({"releases": [RELEASE]}).encode()), BytesIO(png("red"))]
        self.assertIsNotNone(covers.Archive().lookup(self.read().query, Event()))
        self.assertEqual(self.net.call_count, 2)
        for args, kwargs in self.net.call_args_list:
            self.assertNotIn("private", args[0].full_url)
            self.assertIsNone(args[0].data)
            self.assertEqual(kwargs["timeout"], 5)
        self.assertIsNotNone(self.read().image)
        self.assertEqual(self.net.call_count, 2)

    def test_mismatch_and_failures(self):
        for releases in ([dict(RELEASE, title="Other")], [dict(RELEASE, **{"artist-credit": [{"name":"Other"}]})],
                         [RELEASE, dict(RELEASE, **{"release-group":{"id":"other"}})]):
            self.net.side_effect = [BytesIO(covers.json.dumps({"releases": releases}).encode())]
            self.assertIsNone(covers.Archive().lookup(QUERY, Event()))
        self.assertEqual(self.net.call_count, 3)
        for error in (TimeoutError(), OSError(), BytesIO(b"bad")):
            self.net.side_effect = [error]
            self.assertIsNone(covers.Archive().lookup(QUERY, Event()))

    def test_private_tags(self):
        audio = WAVE(self.path)
        audio.tags.add(TALB(text="/private/record"))
        audio.save()
        self.assertFalse(self.read().query)

    def test_async_and_dedup(self):
        c = covers.Covers(None, player.ALL_EXTS)
        c.current = str(self.path)
        def drain():
            deadline = time.monotonic() + 3
            while any(c.active) and time.monotonic() < deadline:
                QThreadPool.globalInstance().waitForDone(20)
                APP.processEvents()
            self.assertFalse(any(c.active))
        with patch.object(covers, "read_track", wraps=covers.read_track) as read:
            for _ in range(50):
                c.get(c.current)
            drain()
            self.assertEqual(read.call_count, 1)
        self.net.assert_not_called()
        with patch.object(c.archive, "lookup", return_value=covers.decode(BytesIO(png("red")))) as lookup:
            c.enable(True)
            for _ in range(50):
                c.get(c.current)
            drain()
            self.assertIsNotNone(c.get(c.current).image)
            lookup.assert_called_once()

    def test_large_scroll(self):
        c = covers.Covers(None, player.ALL_EXTS)
        with patch.object(c, "start"):
            for i in range(5000):
                c.get(str(i))
            self.assertEqual(len(c.pending[0]), 64)
            for i in range(5000):
                c.complete(False, str(i), covers.Track("title"), None)
            self.assertEqual(len(c.tracks), 128)

    def test_delegate(self):
        track = self.read()
        win = SimpleNamespace(is_current_row=lambda row: row == 0, covers=SimpleNamespace(get=lambda path: track))
        delegate = player.TrackDelegate(win, None)
        opt = QStyleOptionViewItem()
        opt.rect = QRect(0, 0, 320, 56)
        index = SimpleNamespace(row=lambda: 0, data=lambda role: str(self.path))
        for win.th in player.THEMES.values():
            for track.image in (None, covers.decode(BytesIO(png("lime")))):
                pix = QPixmap(320, 56)
                pix.fill()
                with QPainter(pix) as painter:
                    delegate.paint(painter, opt, index)
                if track.image is not None:
                    self.assertEqual(pix.toImage().pixelColor(24, 26).name(), "#00ff00")

    def test_scroll_discards_stale_requests(self):
        c = covers.Covers(None, player.ALL_EXTS, True)
        c.scrolled()
        for i in range(10):
            c.tracks[str(i)] = covers.Track("title", query=("artist", str(i)))
            c.get(str(i))
        self.assertEqual(len(c.pending[1]), 10)
        c.scrolled()
        self.assertFalse(c.pending[1])
        self.assertIsNone(c.active[1])
        self.net.assert_not_called()

    def test_disable_in_flight(self):
        c = covers.Covers(None, player.ALL_EXTS, True)
        token = c.cancelled
        def disable(request, **kwargs):
            c.enable(False)
            return BytesIO(covers.json.dumps({"releases": [RELEASE]}).encode())
        self.net.side_effect = disable
        self.assertIsNone(c.archive.lookup(QUERY, token))
        self.net.assert_called_once()
        c.complete(True, QUERY, covers.decode(BytesIO(png("red"))), token)
        self.assertFalse(c.results)

    def test_rate_limit(self):
        archive = covers.Archive()
        self.net.side_effect = [BytesIO(b'{"releases":[]}'), BytesIO(b'{"releases":[]}')]
        token = Event()
        with patch.object(token, "wait", return_value=False) as wait, patch.object(covers.time, "monotonic", return_value=100):
            archive.lookup(QUERY, token)
            archive.lookup(QUERY, token)
            self.assertAlmostEqual(wait.call_args.args[0], 1.1)

    def test_settings(self):
        path = self.root / "settings.json"
        with patch.object(player, "SETTINGS_PATH", path):
            player.save_setting("online_covers", True)
            player.save_setting("theme", "barra_drago")
            self.assertEqual(covers.json.loads(path.read_text()), {"online_covers": True, "theme": "barra_drago"})

    def test_current_cover_and_late_result(self):
        track = self.read()
        track.image = covers.decode(BytesIO(png("lime")))
        c = covers.Covers(None, player.ALL_EXTS)
        c.current = str(self.path)
        c.tracks[c.current] = track
        win = SimpleNamespace(_closing=False, covers=c, lt=player.QLabel(), la=player.QLabel(),
                              lb=player.QLabel(), cov=player.QLabel(), pl_panel=SimpleNamespace(list=player.QListWidget()),
                              _style_cover=lambda: None, bar=SimpleNamespace(sync=lambda: None), publish_art=lambda pix: None, _sync_mpris=lambda: None)
        player.MediaPlayer._cover_changed(win, c.current)
        self.assertEqual(win.lt.text(), track.title)
        self.assertEqual(win.cov.pixmap().toImage().pixelColor(90, 90), c.get(c.current).image.pixelColor(24, 26))
        c.current = "next.wav"
        c.tracks[c.current] = covers.Track("Next")
        player.MediaPlayer._cover_changed(win, c.current)
        player.MediaPlayer._cover_changed(win, str(self.path))
        self.assertEqual(win.lt.text(), "Next")
        self.assertEqual(win.cov.text(), "♪")

    def sample(self, suffix):
        path = self.path.with_suffix(suffix)
        if path != self.path:
            subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-i", str(self.path),
                            "-map_metadata", "-1", str(path)], check=True)
        data = png("lime")
        if suffix == ".flac":
            audio = FLAC(path)
            audio["artist"], audio["album"] = "Artist", "Record"
            for kind, blob in [(4, png("red")), (3, data)]:
                picture = Picture()
                picture.type, picture.mime, picture.data = kind, "image/png", blob
                audio.add_picture(picture)
        elif suffix == ".m4a":
            audio = MP4(path)
            audio["covr"] = [MP4Cover(data, imageformat=MP4Cover.FORMAT_PNG)]
        else:
            audio = MP3(path) if suffix == ".mp3" else WAVE(path)
            if audio.tags is None:
                audio.add_tags()
            audio.tags.add(APIC(type=3, mime="image/png", data=data))
        audio.save()
        return str(path)

    def test_embedded_formats(self):
        for suffix in (".flac", ".mp3", ".m4a", ".wav"):
            with self.subTest(suffix=suffix):
                track = covers.read_track(self.sample(suffix), player.ALL_EXTS)
                self.assertIsNotNone(track.image)
                self.assertEqual(track.image.pixelColor(10, 10).name(), "#00ff00")

    def test_independent_sources_and_private_diagnostics(self):
        class BrokenTags(dict):
            def keys(self):
                raise ValueError("private /home/secret")

        audio = FLAC(self.sample(".flac"))
        with patch.object(covers, "_reported", set()), self.assertLogs("covers") as logs:
            for _ in range(2):
                self.assertEqual(list(covers.embedded(audio, BrokenTags()))[0], png("lime"))
            broken = SimpleNamespace(pictures=[None])
            self.assertEqual(list(covers.embedded(broken, {"APIC:": APIC(type=3, data=b"x")})), [b"x"])
        self.assertEqual(len(logs.output), 2)
        self.assertNotIn("private", str(logs.output))
        self.assertNotIn("secret", str(logs.output))

    def test_async_flac_display_after_negative_cache(self):
        path = self.sample(".flac")
        c = covers.Covers(None, player.ALL_EXTS, True)
        c.complete(False, path, covers.Track("Missing", query=QUERY), None)
        c.complete(True, QUERY, None, Event())
        self.assertIsNone(c.get(path).image)
        c.tracks[path].retry_at = time.monotonic() - 1
        c.current = path
        rows = player.QListWidget()
        win = SimpleNamespace(is_current_row=lambda row: row == 0, th=next(iter(player.THEMES.values())), _closing=False,
                              covers=c, lt=player.QLabel(), la=player.QLabel(), lb=player.QLabel(),
                              cov=player.QLabel(), pl_panel=SimpleNamespace(list=rows),
                              bar=SimpleNamespace(sync=lambda: None), publish_art=lambda pix: None, _sync_mpris=lambda: None)
        win._style_cover = lambda: player.MediaPlayer._style_cover(win)
        rows.setItemDelegate(player.TrackDelegate(win, rows))
        item = player.QListWidgetItem()
        item.setData(player.Qt.ItemDataRole.UserRole, path)
        rows.addItem(item)
        delivered = []

        def changed(key):
            delivered.append((key, QThread.currentThread() == APP.thread()))
            player.MediaPlayer._cover_changed(win, key)

        c.changed.connect(changed)
        player.MediaPlayer._cover_changed(win, path)
        self.assertEqual(win.cov.text(), "♪")
        self.assertTrue(QThreadPool.globalInstance().waitForDone(3000))
        APP.processEvents()
        self.assertEqual(delivered, [(path, True)])
        self.assertEqual(c.tracks[path].query, QUERY)
        self.assertEqual(win.cov.pixmap().width(), player.COVER)
        self.assertEqual(win.cov.pixmap().toImage().pixelColor(90, 90).name(), "#00ff00")
        self.assertEqual(rows.viewport().grab().toImage().pixelColor(24, 26).name(), "#00ff00")
        self.net.assert_not_called()

    def test_flac_with_complete_or_broken_text_tags(self):
        path = self.sample(".flac")
        audio = FLAC(path)
        audio["title"] = "Song"
        audio.save()
        track = covers.read_track(path, player.ALL_EXTS)
        self.assertEqual((track.title, track.query), ("Song", QUERY))
        self.assertEqual(track.image.pixelColor(10, 10).name(), "#00ff00")
        broken = SimpleNamespace(tags={"TIT2": []}, pictures=audio.pictures)
        with patch.object(covers, "MutagenFile", return_value=broken), self.assertLogs("covers"):
            track = covers.read_track(path, player.ALL_EXTS)
        self.assertEqual(track.image.pixelColor(10, 10).name(), "#00ff00")
