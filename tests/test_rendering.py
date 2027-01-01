from language import tr
import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

os.environ["QT_QPA_PLATFORM"] = "offscreen"
import player


class RenderingTests(unittest.TestCase):
    def test_shell_pixels_and_slider(self):
        from preferences import Preferences
        w = self.win
        w.show()
        dialog = Preferences(w, player.SETTINGS_PATH)
        for expanded in (False, True):
            w.expanded = expanded
            for key in player.THEMES:
                dialog.change(key)
                dialog.fade.setSliderDown(True)
                for value in (0, 76):
                    dialog.fade.setValue(value)
                    image = w.grab().toImage()
                    self.assertEqual(image.pixelColor(0, 0).alpha(), 0)
                    self.assertEqual(image.pixelColor(image.width()//2, 3).alpha(), 255-value)
                dialog.fade.setSliderDown(False)
                saved = player.settings.read(player.SETTINGS_PATH)
                self.assertEqual(saved["appearance"][key]["alpha"], 179)
        dialog.close()

    def test_art_urls(self):
        from PyQt6.QtCore import QUrl
        w = self.win
        w._mpris_ok = True
        pix = player.QPixmap(20, 20)
        pix.fill(player.QColor("blue"))
        w.publish_art(pix)
        first = w._art_url
        self.assertTrue(Path(QUrl(first).toLocalFile()).is_file())
        w.publish_art(pix)
        self.assertNotEqual(first, w._art_url)
        w.publish_art(None)
        self.assertFalse(w._art_url)
        w._mpris_ok = False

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
        self.win._on_theme_changed("barra")
        self.bar = self.win.bar

    def test_artwork_reused_until_source_changes(self):
        pix = player.QPixmap(190, 190)
        pix.fill(player.QColor("red"))
        self.win.cov.setPixmap(pix)
        with patch.object(player, "round_pix", wraps=player.round_pix) as convert:
            for _ in range(40):
                self.bar.sync()
            self.win._on_theme_changed("barra")
            self.assertEqual(convert.call_count, 1)
            self.win._on_theme_changed("ipod_classic")
            pix.fill(player.QColor("blue"))
            self.win.cov.setPixmap(pix)
            self.bar.sync()
            self.assertEqual(convert.call_count, 1)
            self.win._on_theme_changed("barra")
            self.assertEqual(convert.call_count, 2)
            self.assertEqual(self.bar.cov.pixmap().toImage().pixelColor(75, 75), player.QColor("blue"))
            self.win.cov.setText("♪")
            self.bar.sync()
            self.assertTrue(self.bar.cov.pixmap().isNull())
            self.win._on_theme_changed("barra")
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
        w.tray.toolTip.return_value = "DrakoWave — " + w.lt.text()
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
        for skin in ("barra", "ipod_classic", "vetro"):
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
        self.assertEqual(len(player.THEMES), 4)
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
        w._on_theme_changed("vetro")
        w.show()
        w.library.append(["uno.wav", "due.mp4", "tre.flac"])
        w.playlist_changed()
        p = w.pl_panel
        nav = w.navigation
        nav.links["Video"][0].click()
        from PyQt6.QtCore import QThreadPool
        QThreadPool.globalInstance().waitForDone(3000)
        self.app.processEvents()
        self.assertTrue(p.isHidden())
        self.assertTrue(nav.shelf.isHidden())
        self.assertFalse(hasattr(p, "manage"))
        self.assertTrue(nav.catalogs["Video"].isVisible())
        self.assertEqual(nav.catalogs["Video"].list.count(), 0)
        nav.links["Musica"][0].click()
        self.assertTrue(nav.catalogs["Musica"].isVisible())
        self.assertTrue(nav.catalogs["Video"].isHidden())
        self.assertEqual(set(nav.links), {"Home", "Playlist", "Musica", "Video", "Dispositivi", "Impostazioni"})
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
        w._on_theme_changed("vetro")
        w.toggle_playlist()
        self.assertTrue(nav.rail.isHidden())
        self.assertEqual(p.width(), 300)

    def test_dragon_icons(self):
        from branding import application_icon
        icon = application_icon()
        sizes = {16, 24, 32, 48, 64, 128, 256, 512}
        self.assertEqual({s.width() for s in icon.availableSizes()}, sizes)
        for size in sizes:
            pix = icon.pixmap(size, size)
            self.assertEqual(pix.width(), pix.height())
            self.assertFalse(pix.isNull())

    def test_home_cards(self):
        w = self.win
        if not w.expanded:
            w.toggle_playlist()
        nav = w.navigation
        self.assertEqual(nav.active, "Home")
        self.assertIn("DrakoWave", w.windowTitle())
        w.library.create("Test")
        w.playlist_changed()
        self.assertEqual(nav.home.cards.count(), len(w.library.entries))
        nav.home.visit(nav.home.cards.item(0))
        self.assertFalse(w.pl_panel.isHidden())
        nav.open("Home")
        nav.home.buttons["Musica"].click()
        self.assertEqual(nav.active, "Musica")

    def test_preferences_presets_and_mode(self):
        from preferences import Preferences
        w = self.win
        dialog = Preferences(w, player.SETTINGS_PATH)
        dialog.show()
        self.app.processEvents()
        engine = w.p
        for key in player.THEMES:
            dialog.change(key)
            dialog.edit("shell", "#334455")
            dialog.edit("accent", "#abcdef")
            dialog.fade.setValue(60)
            self.assertEqual(w.th[2], (51, 68, 85, 195))
            self.assertEqual(w.th[5], "#abcdef")
            with patch("preferences.QInputDialog.getText", return_value=(key, True)):
                dialog.store()
            dialog.reset()
            self.assertEqual(w.th, player.THEMES[key])
            dialog.recall()
            self.assertEqual(w.th[5], "#abcdef")
            w.toggle_playlist()
            self.assertTrue(w.pl_panel.isHidden())
            if key == "barra":
                self.assertLess(w.height(), 200)
            else:
                self.assertLess(w.width(), 500)
            w.toggle_playlist()
            self.assertFalse(w.navigation.home.isHidden())
            self.assertTrue(w.pl_panel.isHidden())
        self.assertIs(w.p, engine)
        engine.command.assert_not_called()
        dialog.close()
        data = player.settings.read(player.SETTINGS_PATH)
        self.assertEqual(set(data["presets"]), set(player.THEMES))
        self.assertTrue(data["expanded"])

    def test_legacy_migration_retains_consent(self):
        from themes import LEGACY, palette
        for old, (expected, color, accent, alpha) in LEGACY.items():
            data = dict(theme=old, online_covers=False, beta_channel=True)
            key = player.settings.theme(data)
            self.assertEqual(key, expected)
            result = palette(key, data["appearance"][key])
            self.assertEqual(player.QColor(*result[2]).name(), color)
            self.assertEqual(result[2][3], alpha)
            self.assertEqual(result[5], accent)
            self.assertFalse(data["online_covers"])
            self.assertTrue(data["beta_channel"])

    def test_probe_filter_ignores_attached_art(self):
        from PyQt6.QtCore import QThreadPool
        w = self.win
        folder = player.SETTINGS_PATH.parent / "media"
        folder.mkdir()
        for name in ("art.mp4", "movie.m4a", "empty.ts"):
            (folder / name).touch()
        w.prefs.update(folders=[str(folder)], video_folders=[str(folder)])
        def inspect(path):
            if path.endswith("empty.ts"):
                return {}
            return {"video": {"index": 1}} if path.endswith(".m4a") else {"audio": {}}
        with patch("media_library.inspect_file", side_effect=inspect), patch("media_library.preview", return_value=b""):
            for name, title in (("Video", "movie"), ("Musica", "art")):
                w.navigation.links[name][0].click()
                QThreadPool.globalInstance().waitForDone(3000)
                self.app.processEvents()
                catalog = w.navigation.catalogs[name]
                self.assertEqual(catalog.list.count(), 1)
                self.assertEqual(catalog.list.item(0).text().splitlines()[0], title)
        self.assertFalse(w.playlist)

    def test_factory_and_personal_colors(self):
        from themes import PRESETS
        from preferences import Preferences
        w = self.win
        d = Preferences(w, player.SETTINGS_PATH)
        self.assertEqual(d.saved.count(), 9)
        for key in player.THEMES:
            d.change(key)
            for i, (name, (shell, accent)) in enumerate(PRESETS.items()):
                d.saved.setCurrentIndex(i)
                d.recall()
                self.assertEqual(w.theme_mode, key)
                self.assertEqual(player.QColor(*w.th[2]).name(), shell)
                self.assertEqual(w.th[5], accent)
                self.assertFalse(d.remove.isEnabled())
        with patch("preferences.QInputDialog.getText", side_effect=[("A", True), ("B", True)]):
            d.store()
            d.rename_saved()
        self.assertIn("B", w.prefs["presets"])
        with patch("preferences.QMessageBox.question", return_value=player.QMessageBox.StandardButton.Yes):
            d.remove_saved()
        self.assertEqual(w.prefs["presets"], {})
        self.assertEqual(d.saved.count(), 9)

    def test_settings_controls_and_restart(self):
        from preferences import Preferences
        w = self.win
        d = Preferences(w, player.SETTINGS_PATH)
        c = d.controls
        channel = c["beta_channel"]
        self.assertEqual([channel.itemText(i) for i in range(channel.count())], ["Stable", "Beta"])
        channel.setCurrentIndex(1)
        channel.activated.emit(1)
        c["startup_check"].click()
        c["autoplay"].click()
        c["resume"].click()
        self.assertFalse(c["autoplay"].isEnabled())
        c["bass"].setValue(3)
        c["mid"].setValue(-2)
        c["high"].setValue(5)
        c["normalize"].click()
        self.assertIn("dynaudnorm", w.p.af)
        self.assertEqual(w.p.af.count("equalizer="), 3)
        for key in ("hwdec", "replaygain", "video_aspect_override"):
            c[key].setCurrentIndex(1)
            c[key].activated.emit(1)
            self.assertEqual(getattr(w.p, key), c[key].currentData())
        c["sub_visibility"].click()
        self.assertFalse(w.p.sub_visibility)
        for key in ("alang", "slang"):
            c[key].setText("ita,eng")
            c[key].editingFinished.emit()
            self.assertEqual(getattr(w.p, key), "ita,eng")
        c["online_covers"].click()
        self.assertTrue(w.covers.online)
        c["online_covers"].click()
        self.assertFalse(w.covers.online)
        d.change("ipod_nano")
        d.edit("shell", "#0c1122")
        d.fade.setValue(60)
        w.toggle_playlist()
        with patch("updates.UpdateDialog.check") as check:
            d.check_updates()
            check.assert_called_once_with(True, False)
            w.close()
            restored = player.MediaPlayer()
            self.app.processEvents()
            check.assert_called_with(True, True)
            self.assertFalse(restored.expanded)
            self.assertEqual(restored.theme_mode, "ipod_nano")
            self.assertEqual(restored.th[2], (12, 17, 34, 195))
            self.assertEqual(restored.p.alang, "ita,eng")
            self.assertEqual(restored.p.af.count("equalizer="), 3)
            restored.close()

    def test_update_consent_and_no_downgrade(self):
        import updates
        d = updates.UpdateDialog(self.win)
        with patch.object(d, "fetch") as fetch:
            d.result(dict(tag_name="v0.1.0", body=""), True)
            self.assertTrue(d.install.isHidden())
            self.assertTrue(d.isHidden())
            d.result(dict(tag_name="v0.3.0", body=""), False)
            self.assertTrue(d.install.isHidden())
            d.install.show()
            with patch.object(updates.QMessageBox, "question", return_value=updates.QMessageBox.StandardButton.No) as confirm:
                d.download()
                confirm.assert_called_once()
            fetch.assert_not_called()

    def test_video_folders_restart_and_scanning(self):
        from preferences import Preferences
        from PyQt6.QtCore import QThreadPool
        w = self.win
        d = Preferences(w, player.SETTINGS_PATH)
        folder = player.SETTINGS_PATH.parent / "films"
        folder.mkdir()
        (folder / "test.mkv").touch()
        with patch("preferences.QFileDialog.getExistingDirectory", return_value=str(folder)):
            d.add_folder(True)
        with patch("media_library.inspect_file", return_value={"video": {"index": 0}}), patch("media_library.preview", return_value=b""):
            d.scan_video()
            QThreadPool.globalInstance().waitForDone(3000)
            self.app.processEvents()
            self.assertTrue(w.root_view.isHidden())
            self.assertTrue(w.bar.isHidden())
            self.assertTrue(w.pl_panel.isHidden())
            self.assertEqual(w.navigation.catalogs["Video"].list.count(), 1)
        w.close()
        other = player.MediaPlayer()
        self.addCleanup(other.close)
        self.assertEqual(other.prefs["video_folders"], [str(folder)])
        self.assertFalse(other.prefs.get("folders"))
        d2 = Preferences(other, player.SETTINGS_PATH)
        d2.remove_folder(True)
        self.assertTrue((folder / "test.mkv").exists())
        self.assertEqual(other.prefs["video_folders"], [])

    def test_technical_metadata_labels(self):
        from diagnostics import hdr
        self.assertEqual(hdr({}), tr("n/d"))
        self.assertEqual(hdr({"color_transfer": "arib-std-b67"}), "HLG")
        source = {"color_transfer": "smpte2084", "side_data_list": [
            {"dv_profile": 8, "dv_bl_signal_compatibility_id": 1},
            {"side_data_type": "HDR Dynamic Metadata SMPTE2094-40"}]}
        self.assertIn(tr("Dolby Vision profilo ") + "8", hdr(source))
        self.assertIn("HDR10+", hdr(source))
        self.assertIn("PQ", hdr(source))

    def test_player_row_clearance(self):
        w = self.win
        w.show()
        for expanded in (False, True):
            w.expanded = expanded
            for skin in player.THEMES:
                w._on_theme_changed(skin)
                for size in ((1, 1), (1024, 800), (1440, 960), (760, 640)):
                    w.resize(*size)
                    for title in ("Song", "Long title " * 30, "字" * 4096 + "\nSecond line"):
                        with self.subTest(expanded=expanded, skin=skin, size=size, length=len(title)):
                            w.lt.setText(title)
                            w.la.setText(title)
                            self.app.processEvents()
                            if skin == "barra":
                                b = w.bar
                                b.sync()
                                self.assertLess(b.cov.geometry().right(), b.lt.x())
                                self.assertEqual(b.lt.toolTip(), title)
                                rows = [b.lt, b.la, b.sl, b.times]
                            else:
                                self.assertEqual(w.lt.text(), title)
                                self.assertEqual(w.lt.toolTip(), title)
                                shown = player.QLabel.text(w.lt)
                                self.assertNotIn("\n", shown)
                                if title == "Song":
                                    self.assertEqual(shown, title)
                                else:
                                    self.assertTrue(shown.endswith("…"))
                                rows = [w.cov, w.lt, w.la, w.lb, w.sl, w.le, w.dial, w.vs, w.bo]
                            bottom = -4
                            for widget in rows:
                                if widget.isHidden():
                                    continue
                                self.assertTrue(widget.isVisible())
                                y = widget.mapTo(w, widget.rect().topLeft()).y()
                                self.assertGreaterEqual(y - bottom, 4)
                                bottom = y + widget.height()
                                self.assertLessEqual(bottom, w.height())

    def test_title_motion_visibility(self):
        w = self.win
        w.show()
        for skin in player.THEMES:
            w._on_theme_changed(skin)
            w.lt.setText("W" * 10000)
            self.app.processEvents()
            w.bar.sync()
            label = w.bar.lt if skin == "barra" else w.lt
            self.assertTrue(label.motion.isActive())
            label.scroll = False
            label.refresh()
            self.assertFalse(label.motion.isActive())
            label.scroll = True
            label.setText("A")
            self.assertFalse(label.motion.isActive())
        w.hide()
        self.assertFalse(w.lt.motion.isActive() or w.bar.lt.motion.isActive())

    def test_skin_json(self):
        import json
        from preferences import Preferences
        from themes import read_preset
        dialog = Preferences(self.win, player.SETTINGS_PATH)
        path = player.SETTINGS_PATH.with_name("skin.json")
        dialog.edit("title", "#123456")
        with patch("preferences.QFileDialog.getSaveFileName", return_value=(str(path), "")):
            dialog.export_preset()
        skin, options = read_preset(path)
        self.assertEqual(skin, "barra")
        self.assertEqual(options["title"], "#123456")
        dialog.change("vetro")
        self.assertNotEqual(self.win.colors["title"], "#123456")
        options["play"] = "invalid"
        path.write_text(json.dumps(dict(skin=skin, colors=options)))
        with self.assertRaises(ValueError):
            read_preset(path)

    def test_change_language_live(self):
        from preferences import Preferences
        w = self.win
        d = Preferences(w, player.SETTINGS_PATH)
        engine = w.p
        w._loaded = True
        w.lt.setText("Impostazioni")
        engine.reset_mock()
        for code, text in (("it", "Impostazioni"), ("en", "Settings"), ("it", "Impostazioni")):
            d.set("language", code)
            self.assertIn(text, d.windowTitle())
            self.assertEqual(w.btheme.toolTip(), text)
            self.assertEqual(w.lt.text(), "Impostazioni")
            self.assertEqual(player.settings.read(player.SETTINGS_PATH)["language"], code)
            self.assertTrue(all(b.toolTip() for b in (*d.controls.values(), *d.colors.values())))
            self.assertIs(w.p, engine)
            engine.command.assert_not_called()
        w._loaded = False

    def test_catalog(self):
        import ast
        import language
        for path in Path(player.__file__).parent.glob("*.py"):
            for node in ast.walk(ast.parse(path.read_text())):
                if not isinstance(node, ast.Call) or not node.args:
                    continue
                call = getattr(node.func, "id", "") == "tr" or getattr(node.func, "attr", "") == "show_status"
                if call and isinstance(node.args[0], ast.Constant):
                    self.assertTrue(language.EN.get(node.args[0].value), (path, node.lineno))
        self.assertTrue(all(source.strip() and text.strip() for source, text in language.EN.items()))
        from string import Formatter
        def fields(message):
            return sorted(key for _, key, _, _ in Formatter().parse(message) if key)
        for source, target in language.EN.items():
            self.assertEqual(fields(source), fields(target), source)

    def test_locale_and_saved_override(self):
        import language
        from PyQt6.QtCore import QLocale
        from preferences import Preferences
        with patch.object(QLocale, "system", return_value=QLocale("fr_FR")):
            self.assertEqual(language.select(), "en")
        with patch.object(QLocale, "system", return_value=QLocale("it_IT")):
            self.assertEqual(language.select(), "it")
            d = Preferences(self.win, player.SETTINGS_PATH)
            d.set("language", "en")
            restored = player.MediaPlayer()
            self.addCleanup(restored.close)
            self.assertEqual(restored.prefs["language"], "en")
            self.assertEqual(restored.bp.toolTip(), "Previous")

    def test_settings_strings_and_preserved_names(self):
        from preferences import Preferences
        from PyQt6.QtWidgets import QCheckBox, QPushButton
        import language
        w = self.win
        w.prefs.update(presets={"Lingua": ["barra", {}]}, folders=["Impostazioni"])
        d = Preferences(w, player.SETTINGS_PATH)
        for code in ("en", "it", "en"):
            d.set("language", code)
            self.assertEqual(d.sections.count(), 9)
            self.assertEqual(d.folders.currentText(), "Impostazioni")
            self.assertGreaterEqual(d.saved.findText("Lingua"), 0)
            for cls in (QCheckBox, QPushButton, player.QLabel):
                for widget in d.findChildren(cls):
                    if code == "en":
                        self.assertNotIn(widget.text(), language.EN)
                    if cls != player.QLabel and widget.text():
                        self.assertTrue(widget.toolTip(), widget.text())

    def test_dynamic_messages_and_tooltips(self):
        from preferences import Preferences
        from updates import UpdateDialog
        from help_text import HELP
        import language
        w = self.win
        d = Preferences(w, player.SETTINGS_PATH)
        w.updater = UpdateDialog(w)
        w.updater.result(dict(tag_name="v0.2.4-rc1", body="Musica"), False)
        w.pl_panel.show_import_result(3, 5)
        for code in ("en", "it", "en"):
            d.set("language", code)
            self.assertIn("Available" if code == "en" else "Disponibile", w.updater.status.text())
            self.assertIn("v0.2.4-rc1", w.updater.status.text())
            self.assertEqual(w.updater.notes.toPlainText(), "Musica")
            self.assertEqual(w.pl_panel.count.text(), "3 added · 5 skipped" if code == "en" else "3 aggiunti · 5 ignorati")
            for widget, key in d.tips.items():
                self.assertEqual(widget.toolTip(), HELP[key][code == "en"])
                self.assertNotEqual(*HELP[key])
            self.assertTrue(all(b.toolTip() for b in (w.bar.sl, w.bar.vs, w.video.seek, w.video.volume)))
            self.assertEqual(language.current, code)
        w.updater.show_status("Aggiornamento interrotto. {error}", error="API {404}")
        d.set("language", "it")
        self.assertEqual(w.updater.status.text(), "Aggiornamento interrotto. API {404}")

    def test_full_skin_round_trip(self):
        from preferences import Preferences
        from themes import COLOR_LABELS
        w = self.win
        w.show()
        d = Preferences(w, player.SETTINGS_PATH)
        path = player.SETTINGS_PATH.with_name("colors.json")
        for i, skin in enumerate(player.THEMES):
            d.change(skin)
            expected = {key: f"#{index + 16 * i:06x}" for index, key in enumerate(COLOR_LABELS)}
            for key, value in expected.items():
                d.edit(key, value)
            d.edit("alpha", 202)
            with patch("preferences.QFileDialog.getSaveFileName", return_value=(str(path), "")):
                d.export_preset()
            d.reset()
            with patch("preferences.QFileDialog.getOpenFileName", return_value=(str(path), "")), \
                    patch("preferences.QInputDialog.getText", return_value=(skin, True)):
                d.import_preset()
            self.assertEqual(w.colors, expected)
            self.assertEqual(w.grab().toImage().pixelColor(0, 0).alpha(), 0)
            self.assertEqual(w.th[2][3], 202)
        saved = player.settings.read(player.SETTINGS_PATH)
        for skin in player.THEMES:
            self.assertEqual(saved["presets"][skin], [skin, saved["appearance"][skin]])
        d.set("scroll_titles", False)
        other = player.MediaPlayer()
        self.addCleanup(other.close)
        self.assertFalse(other.lt.scroll or other.bar.lt.scroll)
        self.assertEqual(other.appearance, saved["appearance"])
