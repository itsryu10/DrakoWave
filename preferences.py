"""DracoWave preferences. Changes are applied to the live player."""
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QStackedWidget, QHBoxLayout, QListWidget, QFormLayout, QWidget,
    QPushButton, QCheckBox, QComboBox, QSlider, QLabel, QColorDialog, QInputDialog,
    QFileDialog, QLineEdit, QMessageBox, QSpinBox)
import settings
from themes import THEMES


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
        self.setWindowTitle("DracoWave · Impostazioni")
        layout = QVBoxLayout(self)
        body = QHBoxLayout()
        layout.addLayout(body)
        self.tabs = QStackedWidget()
        self.sections = QListWidget()
        self.sections.setFixedWidth(198)
        self.sections.currentRowChanged.connect(self.tabs.setCurrentIndex)
        body.addWidget(self.sections)
        body.addWidget(self.tabs, 1)
        self.resize(690, 440)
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
        self.page("Video")
        self.choice("Accelerazione hardware", "hwdec", {"Automatica": "auto-safe", "Disattivata": "no"})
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
        self.skin = QComboBox()
        for key, theme in THEMES.items():
            self.skin.addItem(theme[0], key)
        self.skin.activated.connect(lambda: self.change(self.skin.currentData()))
        self.form.addRow("Skin", self.skin)
        self.colors = {}
        for label, key in (("Scocca", "shell"), ("Controlli", "accent")):
            b = QPushButton()
            b.clicked.connect(lambda _, k=key: self.pick(k))
            self.form.addRow(label, b)
            self.colors[key] = b
        self.fade = QSlider(Qt.Orientation.Horizontal)
        self.fade.setRange(0, 80)
        self.fade.sliderReleased.connect(lambda: self.set("appearance", self.w.appearance))
        self.fade.valueChanged.connect(lambda v: self.edit("alpha", 255-v))
        self.form.addRow("Trasparenza", self.fade)
        self.saved = QComboBox()
        self.saved.addItems(self.data.get("presets", {}).keys())
        self.saved.setCurrentIndex(-1)
        self.saved.activated.connect(self.recall)
        self.form.addRow("Combinazioni", self.saved)
        self.button("Salva combinazione…", self.store)
        self.button("Ripristina questa skin", self.reset)
        self.page("Libreria e copertine")
        self.folders = QComboBox()
        self.folders.addItems(self.data.get("folders", []))
        self.form.addRow("Cartelle", self.folders)
        self.button("Aggiungi cartella…", self.add_folder)
        self.button("Rimuovi dall’elenco", self.remove_folder)
        self.button("Importa nella playlist attiva", self.load_folder)
        self.check("Cerca online con MusicBrainz e Cover Art Archive", "online_covers")
        self.page("Generali")
        self.check("Icona nell’area di notifica", "tray", True)
        self.check("Notifica il brano tramite l’icona", "notifications")
        self.controls["tray"].setEnabled(bool(getattr(win, "tray", None)))
        self.dependent("tray", "notifications")
        self.form.addRow(QLabel("Ctrl+L   Lista     Ctrl+F   Cerca     Ctrl+,   Impostazioni\n"
                                "Invio   Riproduci     Canc   Rimuovi\nVideo     F   Schermo intero     Spazio   Play / pausa"))
        self.page("Aggiornamenti")
        self.form.addRow("Versione installata", QLabel("v0.2.0-beta RC1"))
        self.button("Controlla aggiornamenti", self.check_updates)
        self.check("Controlla aggiornamenti all’avvio", "startup_check")
        self.choice("Canale", "beta_channel", {"Stable": False, "Beta": True}, False)
        done = QPushButton("Fine")
        done.clicked.connect(self.accept)
        layout.addWidget(done)
        self.sections.setCurrentRow(3)
        self.refresh()

    def dependent(self, parent, child):
        source, target = self.controls[parent], self.controls[child]
        target.setEnabled(source.isEnabled() and source.isChecked())
        source.toggled.connect(target.setEnabled)

    def check_updates(self):
        self.accept()
        self.w.check_updates(False)

    def page(self, name):
        page = QWidget()
        self.sections.addItem(name)
        self.tabs.addWidget(page)
        self.form = QFormLayout(page)
        self.form.setSpacing(14)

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
        if engine:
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
                QMessageBox.warning(self, "Opzione non disponibile", str(exc))
                return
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
        self.skin.setCurrentIndex(self.skin.findData(w.theme_mode))
        self.fade.blockSignals(True)
        self.fade.setValue(255-shell.alpha())
        self.fade.blockSignals(False)
        self.setStyleSheet(f"QWidget{{background:{shell.name()};color:{w._rgba(255)}}}"
                           "QPushButton,QComboBox,QLineEdit,QSpinBox,QListWidget::item{padding:9px;border-radius:6px;"
                           f"border:1px solid {w._rgba(80)}}}"
                           f"QListWidget::item:selected,QPushButton:hover{{background:{w.th[5]};color:{w.th[6]}}}")
        for key, b in self.colors.items():
            b.setText(self.options[key] + "   ·   RGB / HEX")
            b.setStyleSheet(f"border-left:28px solid {self.options[key]}")

    def change(self, key):
        self.w.remember_extent()
        self.w._on_theme_changed(key)
        self.refresh()

    def edit(self, key, value, preview=False):
        self.options[key] = value
        self.w.appearance[self.w.theme_mode] = self.options.copy()
        self.apply(preview or self.fade.isSliderDown())

    def apply(self, preview=False):
        if not preview:
            self.set("appearance", self.w.appearance)
        self.w._apply_theme()
        self.refresh()

    def pick(self, key):
        old = self.w.appearance.copy()
        dialog = QColorDialog(QColor(self.options[key]), self)
        dialog.setOption(QColorDialog.ColorDialogOption.DontUseNativeDialog)
        dialog.currentColorChanged.connect(lambda c: self.edit(key, c.name(), True))
        if not dialog.exec():
            self.w.appearance = old
        self.apply()
        dialog.deleteLater()

    def reset(self):
        self.w.appearance.pop(self.w.theme_mode, None)
        self.apply()

    def store(self):
        name, ok = QInputDialog.getText(self, "Combinazione", "Nome", text=self.saved.currentText())
        name = name.strip()
        if ok and name:
            presets = self.data.setdefault("presets", {})
            if name not in presets:
                self.saved.addItem(name)
            presets[name] = [self.w.theme_mode, self.options.copy()]
            self.set("presets", presets)
            self.saved.setCurrentText(name)

    def recall(self):
        key, options = self.data["presets"][self.saved.currentText()]
        self.w.appearance[key] = options.copy()
        self.set("appearance", self.w.appearance)
        self.change(key)

    def add_folder(self):
        folder = QFileDialog.getExistingDirectory(self)
        if folder and self.folders.findText(folder) < 0:
            self.folders.addItem(folder)
            self.folders.setCurrentText(folder)
            self.save_folders()

    def remove_folder(self):
        self.folders.removeItem(self.folders.currentIndex())
        self.save_folders()

    def save_folders(self):
        self.set("folders", [self.folders.itemText(i) for i in range(self.folders.count())])

    def load_folder(self):
        if self.folders.currentText():
            p = self.w.pl_panel
            p.import_files([self.folders.currentText()], ("playlist", p.lib.active), None)
            self.accept()
