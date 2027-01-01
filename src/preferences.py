"""DrakoWave preferences. Changes are applied to the live player."""
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QIcon, QPixmap, QPainter
from PyQt6.QtWidgets import (QDialog, QScrollArea, QListWidgetItem, QVBoxLayout, QStackedWidget, QHBoxLayout, QListWidget, QFormLayout, QWidget,
    QPushButton, QCheckBox, QComboBox, QSlider, QLabel, QColorDialog, QInputDialog,
    QFileDialog, QLineEdit, QMessageBox, QSpinBox)
import json
from pathlib import Path
import settings
from help_text import HELP
import language
from language import tr
from themes import THEMES, PRESETS, COLOR_LABELS, read_preset


def apply_engine(p, prefs, key):
    if key in ("bass", "mid", "high", "normalize"):
        filters = ["lavfi=[dynaudnorm]"] if prefs.get("normalize") else []
        for band, hz in (("bass", 100), ("mid", 1000), ("high", 8000)):
            gain = prefs.get(band, 0)
            if gain:
                filters.append(f"lavfi=[equalizer=f={hz}:t=o:w=2:g={gain}]")
        p.af = ",".join(filters)
    else:
        setattr(p, key, prefs[key])


class Preferences(QDialog):
    def __init__(self, win, path):
        super().__init__(win)
        self.w, self.path, self.data = win, path, win.prefs
        self.setWindowTitle("DrakoWave · Impostazioni")
        layout = QVBoxLayout(self)
        body = QHBoxLayout()
        layout.addLayout(body)
        self.tabs = QStackedWidget()
        self.sections = QListWidget()
        self.sections.setFixedWidth(216)
        self.sections.setSpacing(3)
        self.sections.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.sections.currentRowChanged.connect(self.tabs.setCurrentIndex)
        body.addWidget(self.sections)
        body.addWidget(self.tabs, 1)
        self.resize(830, 620)
        self.controls = {}
        self.page("Audio")
        devices = {"Automatico": "auto"}
        for item in win.p.audio_device_list or []:
            if item["name"] != "auto":
                devices[item["description"] + " · " + item["name"]] = item["name"]
        self.choice("Uscita audio", "audio_device", devices)
        self.form.addRow(QLabel("Equalizzatore"))
        for key, label in (("bass", "Bassi"), ("mid", "Medi"), ("high", "Alti")):
            spin = QSpinBox()
            self.controls[key] = spin
            spin.setRange(-12, 12)
            spin.setSuffix(" dB")
            spin.setValue(self.data.get(key, 0))
            spin.valueChanged.connect(lambda value, k=key: self.set(k, value, True))
            self.form.addRow(label, spin)
        self.check("Normalizzazione dinamica", "normalize", engine=True)
        self.choice("ReplayGain", "replaygain", {"Disattivato": "no", "Brano": "track", "Album": "album"})
        self.choice("Continuità audio", "gapless_audio", {"Adattiva": "weak", "Mantieni uscita": "yes", "Disattivata": "no"})
        self.choice("Passthrough", "audio_spdif", {"Disattivato": "", "AC-3 / DTS": "ac3,dts",
                    "HDMI · Dolby e DTS HD": "ac3,eac3,truehd,dts,dts-hd"})
        self.form.addRow(QLabel("Solo con ricevitore compatibile. Può escludere volume ed effetti."))
        self.page("Video")
        self.choice("Accelerazione hardware", "hwdec", {"Automatica": "auto-safe", "VA-API con copia": "vaapi-copy", "NVDEC": "nvdec", "NVDEC con copia": "nvdec-copy", "Disattivata": "no"})
        self.choice("Curva di uscita", "target_trc", {"Automatica": "auto", "SDR · BT.1886": "bt.1886"})
        self.choice("Tone mapping", "tone_mapping", {"Automatico": "auto", "BT.2390": "bt.2390", "Reinhard": "reinhard"})
        self.choice("Sincronizzazione", "video_sync", {"Audio": "audio", "Schermo · salta fotogrammi": "display-vdrop"})
        self.choice("Proporzioni", "video_aspect_override", {"Originali": "-1", "16∶9": "16:9", "4∶3": "4:3"})
        self.check("Mostra sottotitoli", "sub_visibility", True, True)
        for label, key in (("Audio", "alang"), ("Sottotitoli", "slang")):
            field = QLineEdit(self.data.get(key, ""))
            self.controls[key] = field
            field.setPlaceholderText("es. ita,eng")
            field.editingFinished.connect(lambda k=key, f=field: self.set(k, f.text().strip(), True))
            self.form.addRow("Lingue · " + label, field)
        self.form.addRow(QLabel("Le lingue preferite si applicano dal prossimo file."))
        self.page("Riproduzione")
        self.check("Ripristina la posizione all’avvio", "resume", True)
        self.check("Avvia la riproduzione al ripristino", "autoplay")
        self.dependent("resume", "autoplay")
        self.page("Aspetto")
        self.check("Scorri titoli lunghi", "scroll_titles", True)
        self.skin = QComboBox()
        for key, theme in THEMES.items():
            self.skin.addItem(theme[0], key)
        self.skin.activated.connect(lambda: self.change(self.skin.currentData()))
        self.form.addRow("Skin", self.skin)
        self.colors = {}
        for key, label in COLOR_LABELS.items():
            b = QPushButton()
            b.clicked.connect(lambda _, k=key: self.pick(k))
            self.form.addRow(label, b)
            self.colors[key] = b
        self.fade = QSlider(Qt.Orientation.Horizontal)
        self.fade.setRange(0, 80)
        self.fade.sliderReleased.connect(lambda: self.set("appearance", self.w.appearance))
        self.fade.valueChanged.connect(lambda v: self.edit("alpha", 255-v))
        fade_row = QHBoxLayout()
        fade_row.addWidget(self.fade)
        self.percent = QLabel()
        fade_row.addWidget(self.percent)
        self.fade_row = fade_row
        self.form.addRow("Trasparenza", fade_row)
        self.saved = QComboBox()
        for name in PRESETS:
            self.saved.addItem(name, "factory")
        for name in self.data.get("presets", {}):
            self.saved.addItem(name, "personal")
        self.saved.setCurrentIndex(-1)
        self.saved.activated.connect(self.recall)
        self.form.addRow("Combinazioni", self.saved)
        self.button("Salva combinazione…", self.store)
        actions = QHBoxLayout()
        self.rename = QPushButton("Rinomina")
        self.remove = QPushButton("Elimina")
        self.restore = QPushButton("Ripristina preset")
        for b, fn in ((self.rename, self.rename_saved), (self.remove, self.remove_saved), (self.restore, self.recall)):
            actions.addWidget(b)
            b.clicked.connect(fn)
        self.form.addRow(actions)
        self.saved.currentIndexChanged.connect(self.actions)
        self.actions()
        self.button("Importa combinazione…", self.import_preset)
        self.button("Esporta combinazione…", self.export_preset)
        self.button("Ripristina questa skin", self.reset)
        self.page("Libreria e copertine")
        self.folders = QComboBox()
        self.folders.addItems(self.data.get("folders", []))
        self.form.addRow("Cartelle", self.folders)
        self.button("Aggiungi cartella…", self.add_folder)
        self.button("Rimuovi dall’elenco", self.remove_folder)
        self.button("Importa nella playlist attiva", self.load_folder)
        self.check("Cerca online con MusicBrainz e Cover Art Archive", "online_covers")
        self.page("Libreria video")
        self.video_folders = QComboBox()
        self.video_folders.addItems(self.data.get("video_folders", []))
        self.form.addRow("Cartelle video", self.video_folders)
        self.button("Aggiungi cartella video…", lambda: self.add_folder(True))
        self.button("Rimuovi dall’elenco", lambda: self.remove_folder(True))
        self.button("Scansiona e aggiorna Video", self.scan_video)
        self.form.addRow(QLabel("La scansione include le sottocartelle. I file restano sul disco."))
        self.page("Generali")
        self.choice("Lingua", "language", {"Italiano": "it", "English": "en"}, False)
        self.check("Icona nell’area di notifica", "tray", True)
        self.check("Notifica il brano tramite l’icona", "notifications")
        self.controls["tray"].setEnabled(bool(getattr(win, "tray", None)))
        self.dependent("tray", "notifications")
        self.form.addRow(QLabel("Ctrl+I   Diagnostica\nCtrl+L   Lista     Ctrl+F   Cerca     Ctrl+,   Impostazioni\n"
                                "Invio   Riproduci     Canc   Rimuovi\nVideo     F   Schermo intero     Spazio   Play / pausa"))
        self.page("Aggiornamenti")
        self.form.addRow("Versione installata", QLabel("v0.2.3 RC2"))
        self.button("Controlla aggiornamenti", self.check_updates)
        self.check("Controlla aggiornamenti all’avvio", "startup_check")
        self.choice("Canale", "beta_channel", {"Stable": False, "Beta": True}, False)
        self.page("Informazioni")
        self.form.addRow(QLabel("DrakoWave v0.2.3 RC2"))
        self.form.addRow(QLabel("GPL-3.0-only"))
        self.button("Informazioni", win.navigation.home.about)
        done = QPushButton("Fine")
        done.clicked.connect(self.accept)
        footer = QHBoxLayout()
        footer.addStretch()
        done.setObjectName("done")
        done.setMinimumWidth(116)
        footer.addWidget(done)
        layout.addLayout(footer)
        self.tips = {widget: key for key, widget in self.controls.items()}
        for key in ("skin", "fade", "saved", "folders", "video_folders"):
            self.tips[getattr(self, key)] = key
        for button in self.findChildren(QPushButton):
            if button.text() in HELP:
                self.tips[button] = button.text()
        self.messages = []
        for cls in (QLabel, QPushButton, QCheckBox):
            for widget in self.findChildren(cls):
                if widget.text() in language.EN:
                    self.messages.append((widget.setText, widget.text()))
        for key, box in self.controls.items():
            if isinstance(box, QComboBox):
                for i in range(box.count()):
                    if key != "audio_device" or i == 0:
                        self.messages.append((lambda text, b=box, j=i: b.setItemText(j, text), box.itemText(i)))
        self.translate()
        self.sections.setCurrentRow(3)
        self.refresh()

    def translate(self):
        self.setWindowTitle(tr("DrakoWave · Impostazioni"))
        english = language.current == "en"
        for widget, key in self.tips.items():
            widget.setToolTip(HELP[key][english])
        for key, button in self.colors.items():
            label = tr(COLOR_LABELS[key])
            button.setToolTip(f"{label} · RGB / HEX. Preview this skin immediately." if english else
                              f"{label} · RGB / HEX. Anteprima immediata sulla skin attiva.")
        for field in (*self.tips, *self.colors.values()):
            form = field.parentWidget().layout()
            if isinstance(form, QFormLayout):
                label = form.labelForField(self.fade_row if field is self.fade else field)
                if label:
                    label.setToolTip(field.toolTip())
        self.percent.setToolTip(self.fade.toolTip())
        for setter, source in self.messages:
            setter(tr(source))
        for i in range(self.sections.count()):
            item = self.sections.item(i)
            section = tr(item.data(Qt.ItemDataRole.UserRole))
            item.setText(item.text().split("   ")[0] + "   " + section)
            item.setToolTip(section)
        for key in ("alang", "slang"):
            self.controls[key].setPlaceholderText(tr("es. ita,eng"))

    def dependent(self, parent, child):
        source, target = self.controls[parent], self.controls[child]
        target.setEnabled(source.isEnabled() and source.isChecked())
        source.toggled.connect(target.setEnabled)

    def check_updates(self):
        self.accept()
        self.w.check_updates(False)

    def page(self, name):
        page = QWidget()
        icon = "♫ ▷ ⏵ ◐ ▤ ▣ ⚙ ↻ ⓘ".split()[self.tabs.count()]
        item = QListWidgetItem(f"{icon}   {name}", self.sections)
        item.setData(Qt.ItemDataRole.UserRole, name)
        area = QScrollArea()
        area.setWidgetResizable(True)
        area.setFrameShape(QScrollArea.Shape.NoFrame)
        area.setWidget(page)
        self.tabs.addWidget(area)
        self.form = QFormLayout(page)
        self.form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
        self.form.setContentsMargins(20, 16, 20, 20)
        self.form.setLabelAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self.form.setHorizontalSpacing(24)
        self.form.setVerticalSpacing(12)
        heading = QLabel(name)
        heading.setStyleSheet("font-size:20px;font-weight:bold;padding-bottom:8px")
        self.form.addRow(heading)

    def button(self, label, fn):
        b = QPushButton(label)
        b.clicked.connect(fn)
        self.form.addRow(b)

    def check(self, label, key, default=False, engine=False):
        box = QCheckBox(label)
        self.controls[key] = box
        box.setProperty("defaultValue", default)
        box.setChecked(self.data.get(key, default))
        box.toggled.connect(lambda value: self.set(key, value, engine))
        self.form.addRow(box)

    def choice(self, label, key, choices, engine=True):
        box = QComboBox()
        self.controls[key] = box
        for name, value in choices.items():
            box.addItem(name, value)
            if self.data.get(key) == value:
                box.setCurrentIndex(box.count()-1)
        box.activated.connect(lambda: self.set(key, box.currentData(), engine))
        self.form.addRow(label, box)

    def set(self, key, value, engine=False):
        if engine and not (key == "video_aspect_override" and self.w.video.isFullScreen()):
            try:
                apply_engine(self.w.p, {**self.data, key: value}, key)
            except Exception as exc:
                control = self.controls[key]
                control.blockSignals(True)
                if isinstance(control, QComboBox):
                    control.setCurrentIndex(max(0, control.findData(self.data.get(key))))
                elif isinstance(control, QCheckBox):
                    control.setChecked(self.data.get(key, control.property("defaultValue")))
                elif isinstance(control, QSpinBox):
                    control.setValue(self.data.get(key, 0))
                else:
                    control.setText(self.data.get(key, ""))
                control.blockSignals(False)
                QMessageBox.warning(self, tr("Opzione non disponibile"), str(exc))
                return
        if key == "language":
            language.switch(self.w, value)
            self.translate()
        if key == "scroll_titles":
            for label in (self.w.lt, self.w.bar.lt):
                label.scroll = value
                label.refresh()
        if key == "online_covers":
            self.w._online_covers(value)
        elif key == "tray" and getattr(self.w, "tray", None):
            if not value:
                self.w.show()
            self.w.tray.setVisible(value)
        self.data[key] = value
        settings.save(self.path, key, value)

    def refresh(self):
        w = self.w
        shell = QColor(*w.th[2])
        self.options = dict(shell=shell.name(), accent=w.th[5], alpha=shell.alpha())
        custom = w.appearance.get(w.theme_mode)
        if isinstance(custom, dict):
            self.options.update({key: w.colors[key] for key in custom if key in w.colors})
        self.colors["wheel"].setEnabled(w.dial.wheel)
        self.skin.setCurrentIndex(self.skin.findData(w.theme_mode))
        self.fade.blockSignals(True)
        self.fade.setValue(255-shell.alpha())
        self.fade.blockSignals(False)
        self.percent.setText(f"{100*self.fade.value()/255:.1f} %")
        self.setStyleSheet(f"""
            QWidget {{background:{shell.name()}; color:{w._rgba(255)}; font-size:13px}}
            QListWidget {{background:{w._rgba(10)};border:none;border-radius:12px;padding:5px}}
            QListWidget::item {{border:none;padding:12px 8px;border-radius:8px}}
            QListWidget::item:hover,QPushButton:hover {{background:{w._rgba(42)}}}
            QPushButton,QComboBox,QLineEdit,QSpinBox {{
                background:{w._rgba(17)};padding:9px 12px;border-radius:8px;border:1px solid {w._rgba(42)}
            }}
            QCheckBox {{spacing:9px;padding:5px 0}}
            QPushButton:disabled,QCheckBox:disabled {{color:{w._rgba(115)}}}
            QListWidget::item:selected,QPushButton#done {{
                background:{w.th[5]};color:{w.th[6]};font-weight:bold
            }}
            QScrollBar:vertical {{width:8px;background:transparent}}
            QScrollBar::handle:vertical {{background:{w._rgba(75)};border-radius:4px;min-height:32px}}
            QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical {{height:0}}
        """)
        for key, b in self.colors.items():
            b.setText(w.colors[key] + "      RGB / HEX")
            swatch = QPixmap(32, 32)
            swatch.fill(Qt.GlobalColor.transparent)
            painter = QPainter(swatch)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setPen(QColor(*w.th[3], 130))
            painter.setBrush(QColor(w.colors[key]))
            painter.drawRoundedRect(1, 1, 30, 30, 8, 8)
            painter.end()
            b.setIcon(QIcon(swatch))
            b.setStyleSheet("text-align:left")

    def change(self, key):
        self.w.remember_extent()
        self.w._on_theme_changed(key)
        self.refresh()

    def edit(self, key, value, preview=False):
        self.options[key] = value
        self.w.appearance[self.w.theme_mode] = self.options.copy()
        if key == "alpha":
            # Only repaint the shell while dragging. Restyling all children
            # here would interrupt the slider and restart view transitions.
            w = self.w
            w.th = (*w.th[:2], (*w.th[2][:3], value), *w.th[3:])
            self.percent.setText(f"{100*(255-value)/255:.1f} %")
            w.update()
            if not self.fade.isSliderDown():
                self.set("appearance", w.appearance)
            return
        self.apply(preview)

    def apply(self, preview=False):
        if not preview:
            self.set("appearance", self.w.appearance)
        self.w._apply_theme()
        self.refresh()

    def pick(self, key):
        old = self.w.appearance.copy()
        dialog = QColorDialog(QColor(self.w.colors[key]), self)
        dialog.setOption(QColorDialog.ColorDialogOption.DontUseNativeDialog)
        dialog.currentColorChanged.connect(lambda c: self.edit(key, c.name(), True))
        if not dialog.exec():
            self.w.appearance = old
        self.apply()
        dialog.deleteLater()

    def import_preset(self):
        path, _ = QFileDialog.getOpenFileName(self, tr("Importa combinazione…"), "", "JSON (*.json)")
        if not path:
            return
        try:
            skin, options = read_preset(Path(path))
        except (ValueError, OSError):
            QMessageBox.warning(self, tr("Combinazione"), tr("File non valido o illeggibile."))
            return
        self.w.appearance[skin] = options
        self.change(skin)
        self.apply()
        self.saved.setCurrentIndex(-1)
        self.store()

    def export_preset(self):
        path, _ = QFileDialog.getSaveFileName(self, tr("Esporta combinazione…"), "DrakoWave-skin.json", "JSON (*.json)")
        if path:
            try:
                Path(path).write_text(json.dumps(dict(skin=self.w.theme_mode, colors=self.options), indent=2))
            except OSError as error:
                QMessageBox.warning(self, tr("Combinazione"), str(error))

    def reset(self):
        self.w.appearance.pop(self.w.theme_mode, None)
        self.apply()

    def actions(self):
        personal = self.saved.currentData() == "personal"
        self.rename.setEnabled(personal)
        self.remove.setEnabled(personal)
        self.restore.setEnabled(self.saved.currentData() == "factory")

    def store(self):
        initial = self.saved.currentText() if self.rename.isEnabled() else ""
        name, ok = QInputDialog.getText(self, tr("Combinazione"), tr("Nome"), text=initial)
        name = name.strip()
        if not ok or not name:
            return
        presets = self.data.setdefault("presets", {})
        if name in PRESETS:
            QMessageBox.warning(self, tr("Nome riservato"), tr("Scegli un nome personale."))
            return
        if name in presets and name != initial:
            if QMessageBox.question(self, tr("Sovrascrivi"), name + "?") != QMessageBox.StandardButton.Yes:
                return
        if name not in presets:
            self.saved.addItem(name, "personal")
        presets[name] = [self.w.theme_mode, self.options.copy()]
        self.set("presets", presets)
        self.saved.setCurrentText(name)

    def rename_saved(self):
        old = self.saved.currentText()
        name, ok = QInputDialog.getText(self, tr("Rinomina"), tr("Nuovo nome"), text=old)
        name = name.strip()
        if not ok or not name or old == name:
            return
        presets = self.data["presets"]
        if name in PRESETS or name in presets:
            QMessageBox.warning(self, tr("Nome in uso"), tr("Scegli un altro nome."))
            return
        presets[name] = presets.pop(old)
        self.saved.setItemText(self.saved.currentIndex(), name)
        self.set("presets", presets)

    def remove_saved(self):
        name = self.saved.currentText()
        if QMessageBox.question(self, tr("Elimina combinazione"), name + "?") == QMessageBox.StandardButton.Yes:
            del self.data["presets"][name]
            self.set("presets", self.data["presets"])
            self.saved.removeItem(self.saved.currentIndex())
            self.saved.setCurrentIndex(-1)

    def recall(self):
        name = self.saved.currentText()
        if self.saved.currentData() == "factory":
            shell, accent = PRESETS[name]
            key = self.w.theme_mode
            options = dict(shell=shell, accent=accent, alpha=THEMES[key][2][3])
        else:
            key, options = self.data["presets"][name]
        self.w.appearance[key] = options.copy()
        self.set("appearance", self.w.appearance)
        self.change(key)

    def add_folder(self, video=False):
        box = self.video_folders if video else self.folders
        folder = QFileDialog.getExistingDirectory(self)
        if folder and box.findText(folder) < 0:
            box.addItem(folder)
            box.setCurrentText(folder)
            self.save_folders(video, box)

    def remove_folder(self, video=False):
        box = self.video_folders if video else self.folders
        box.removeItem(box.currentIndex())
        self.save_folders(video, box)

    def save_folders(self, video, box):
        self.set("video_folders" if video else "folders", [box.itemText(i) for i in range(box.count())])
        nav = self.w.navigation
        label = "Video" if video else "Musica"
        if nav.active in (label, "Home"):
            nav.catalogs[label].scan()

    def scan_video(self):
        if not self.w.expanded:
            self.w.toggle_playlist()
        nav = self.w.navigation
        nav.catalogs["Video"].snapshot = None
        nav.open("Video")
        self.accept()

    def load_folder(self):
        if self.folders.currentText():
            p = self.w.pl_panel
            p.import_files([self.folders.currentText()], ("playlist", p.lib.active), None, audio_only=True)
            self.accept()
