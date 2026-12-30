import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

os.environ["QT_QPA_PLATFORM"] = "offscreen"
import player


class RenderingTests(unittest.TestCase):
    def setUp(self):
        self.app = player.QApplication.instance() or player.QApplication([])
        root = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.object(Path, "home", return_value=root))
        self.enterContext(patch.object(player, "SETTINGS_PATH", root / "settings.json"))
        self.enterContext(patch.object(player.mpv, "MPV"))
        self.enterContext(patch.object(player.MediaPlayer, "_init_tray"))
        bus = self.enterContext(patch.object(player, "QDBusConnection"))
        bus.sessionBus.return_value.isConnected.return_value = False
        self.win = player.MediaPlayer()
        self.addCleanup(self.win.close)
        self.win.tmr.stop()
        self.win._on_theme_changed("barra_scuro")
        self.bar = self.win.bar

    def test_artwork_reused_until_source_changes(self):
        pix = player.QPixmap(190, 190)
        pix.fill(player.QColor("red"))
        self.win.cov.setPixmap(pix)
        with patch.object(player, "round_pix", wraps=player.round_pix) as convert:
            for _ in range(40):
                self.bar.sync()
            self.win._on_theme_changed("barra_drago")
            self.assertEqual(convert.call_count, 1)
            self.win._on_theme_changed("ghiera_notte")
            pix.fill(player.QColor("blue"))
            self.win.cov.setPixmap(pix)
            self.bar.sync()
            self.assertEqual(convert.call_count, 1)
            self.win._on_theme_changed("barra_scuro")
            self.assertEqual(convert.call_count, 2)
            self.assertEqual(self.bar.cov.pixmap().toImage().pixelColor(75, 75), player.QColor("blue"))
            self.win.cov.setText("♪")
            self.bar.sync()
            self.assertTrue(self.bar.cov.pixmap().isNull())
            self.win._on_theme_changed("barra_drago")
            self.assertIn(self.win.th[5], self.bar.cov.styleSheet())
            self.win.cov.setPixmap(pix)
            self.bar.sync()
            self.assertEqual(convert.call_count, 3)

    def test_title_tracks_width_and_metadata(self):
        title = "Titolo molto lungo " * 8
        self.win.lt.setText(title)
        self.bar.lt.resize(120, 25)
        self.bar.sync()
        short = self.bar.lt.text()
        self.assertNotEqual(short, title)
        self.assertEqual(self.bar.lt.toolTip(), title)
        self.bar.lt.resize(500, 25)
        self.bar.sync()
        self.assertNotEqual(self.bar.lt.text(), short)
        self.win.lt.setText("Nuovo")
        self.bar.sync()
        self.assertEqual(self.bar.lt.text(), "Nuovo")
        self.assertEqual(self.bar.lt.toolTip(), "Nuovo")

    def test_idle_sync_and_seek(self):
        w = self.win
        w._loaded = True
        w.p.time_pos, w.p.duration = 15, 60
        w.tray = Mock()
        w.tray.toolTip.return_value = "DracoWave — " + w.lt.text()
        w._prog()
        self.bar.sync()
        self.assertEqual(self.bar.sl.value(), 250)
        self.assertEqual(self.bar.times.text(), "0:15 / -0:45")
        with patch.object(self.bar.cov, "setStyleSheet") as style, \
                patch.object(self.bar.times, "setText") as text, \
                patch.object(w.sl, "setValue") as slider:
            w._prog()
            self.bar.sync()
            style.assert_not_called()
            text.assert_not_called()
            slider.assert_not_called()
            w.tray.setToolTip.assert_not_called()
        w._seek = True
        self.bar.sl.setValue(500)
        self.bar.sync()
        self.assertEqual(self.bar.sl.value(), 500)
        w.vs.setValue(37)
        self.assertEqual(self.bar.vs.value(), 37)
        self.bar.vs.setValue(54)
        self.assertEqual(w.vs.value(), 54)

    def test_toggle_styles_preserve_window_size(self):
        w = self.win
        for skin in ("barra_scuro", "ghiera_notte", "vetro_chiaro"):
            w._on_theme_changed(skin)
            w.resize(w.width() + 100, w.height() + 50)
            size = w.size()
            for toggle, main, bar in ((w.toggle_shuf, w.bs, w.bar.bs),
                                      (w.toggle_rep, w.br, w.bar.br)):
                original = main.styleSheet(), bar.styleSheet()
                toggle()
                self.assertNotEqual(main.styleSheet(), original[0])
                self.assertNotEqual(bar.styleSheet(), original[1])
                toggle()
                self.assertEqual((main.styleSheet(), bar.styleSheet()), original)
                self.assertEqual(w.size(), size)

    def test_theme_resize(self):
        self.assertEqual(len(player.THEMES), 14)
        self.win.show()
        for key in player.THEMES:
            with self.subTest(key=key):
                self.win._on_theme_changed(key)
                for width, height in ((960, 720), (420, 560)):
                    self.win.resize(width, height)
                    self.app.processEvents()
                    self.assertFalse(self.win.grab().isNull())
                    self.assertEqual(self.win.th, player.THEMES[key])

    def test_draco_navigation_and_filters(self):
        w = self.win
        w._on_theme_changed("draco_default")
        w.show()
        w.library.append(["uno.wav", "due.mp4", "tre.flac"])
        w.playlist_changed()
        p = w.pl_panel
        nav = w.navigation
        nav.links["Video"][0].click()
        self.assertEqual(p.proxy.rowCount(), 1)
        self.assertEqual(p.proxy.index(0, 0).data(), "due")
        nav.links["Musica"][0].click()
        self.assertEqual(p.proxy.rowCount(), 2)
        nav.links["Coda"][0].click()
        self.assertEqual(p.view, "queue")
        nav.links["Playlist"][0].click()
        self.assertEqual(p.proxy.rowCount(), 3)
        w.library.create("Seconda")
        w.playlist_changed()
        nav.search.setText("seconda")
        self.assertTrue(nav.lists.item(0).isHidden())
        nav.search.clear()
        nav.choose(nav.lists.item(0))
        self.assertEqual(p.proxy.rowCount(), 3)
        w.resize(790, 660)
        self.app.processEvents()
        self.assertTrue(nav.shelf.isHidden())
        self.assertTrue(p.selector.isVisible())
        w._on_theme_changed("vetro_chiaro")
        self.assertTrue(nav.rail.isHidden())
        self.assertEqual(p.width(), 300)
