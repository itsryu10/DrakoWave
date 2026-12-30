import json
import math
import stat
import time
import sys, locale
from covers import Covers, UNKNOWN
from pathlib import Path
from PyQt6.QtCore import Qt, QTimer, pyqtSignal, pyqtSlot, pyqtProperty, pyqtClassInfo, QSize, QRect, QMetaType
from PyQt6.QtGui import QIcon, QPixmap, QPainter, QPainterPath, QColor, QLinearGradient, QCursor, QFont, QShortcut, QKeySequence
from PyQt6.QtWidgets import QSystemTrayIcon, QMenu, QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QSlider, QFileDialog, QStackedWidget, QComboBox, QListWidget, QListWidgetItem, QStyledItemDelegate, QStyle
from PyQt6.QtWidgets import QInputDialog, QMessageBox
from library_store import ResumePoint, SQLiteLibrary
import mpv
AUDIO_EXTS = {".mp3", ".flac", ".wav", ".ogg", ".m4a", ".opus", ".aac", ".wma"}
VIDEO_EXTS = {".mp4", ".mkv", ".avi", ".webm", ".mov", ".m4v", ".wmv"}
ALL_EXTS = AUDIO_EXTS | VIDEO_EXTS
def fmt(sec):
    if sec is None or sec < 0: return "0:00"
    t = int(sec); m, s = divmod(t, 60); h, m = divmod(m, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"

# nome, stile, sfondo (RGBA), testo (RGB), schermo, colore principale, testo sul colore principale
THEMES = {
    "vetro_chiaro": ("Vetro Chiaro", "vetro", (244, 245, 250, 222), (17, 17, 19), None, "#5856d6", "#ffffff"),
    "vetro_scuro": ("Vetro Scuro", "vetro", (22, 22, 26, 215), (255, 255, 255), None, "#0a5fc2", "#ffffff"),
    "vetro_tramonto": ("Vetro Tramonto", "vetro", (118, 30, 70, 215), (255, 255, 255), None, "#ffb340", "#2a1400"),
    "ghiera_ghiaccio": ("Ghiera Ghiaccio", "ghiera", (236, 239, 245, 240), (23, 24, 28), "#ffffff", "#4438ca", "#ffffff"),
    "ghiera_notte": ("Ghiera Notte", "ghiera", (24, 25, 30, 235), (255, 255, 255), "#0f1420", "#0a5fc2", "#ffffff"),
    "ghiera_drago": ("Ghiera Drago", "ghiera", (120, 16, 28, 235), (255, 255, 255), "#1a0c0e", "#d3202f", "#ffffff"),
    "barra_chiaro": ("Barra Chiaro", "barra", (242, 242, 240, 240), (20, 20, 22), None, "#5b2be0", "#ffffff"),
    "barra_scuro": ("Barra Scuro", "barra", (24, 24, 28, 232), (255, 255, 255), None, "#7a5cff", "#ffffff"),
    "barra_drago": ("Barra Drago", "barra", (120, 16, 28, 235), (255, 255, 255), None, "#d3202f", "#ffffff"),
}
SETTINGS_PATH = Path.home() / ".config/beatframe/settings.json"

def load_theme_mode():
    try:
        d = json.loads(SETTINGS_PATH.read_text())
        m = d.get("theme", "vetro_scuro")
        return m if m in THEMES else "vetro_scuro"
    except Exception:
        return "vetro_scuro"

def save_setting(key, value):
    try:
        SETTINGS_PATH.parent.mkdir(parents=True, exist_ok=True)
        d = {}
        if SETTINGS_PATH.exists():
            try: d = json.loads(SETTINGS_PATH.read_text())
            except Exception: d = {}
        d[key] = value
        SETTINGS_PATH.write_text(json.dumps(d, indent=2))
    except Exception:
        pass


def round_pix(pix, size, rad):
    sc = pix.scaled(size, size, Qt.AspectRatioMode.KeepAspectRatioByExpanding, Qt.TransformationMode.SmoothTransformation)
    cr = sc.copy((sc.width()-size)//2, (sc.height()-size)//2, size, size)
    out = QPixmap(size, size); out.fill(Qt.GlobalColor.transparent)
    p = QPainter(out); p.setRenderHint(QPainter.RenderHint.Antialiasing)
    path = QPainterPath(); path.addRoundedRect(0, 0, size, size, rad, rad); p.setClipPath(path); p.drawPixmap(0, 0, cr); p.end()
    return out
from PyQt6.QtDBus import QDBusConnection, QDBusAbstractAdaptor, QDBusMessage, QDBusObjectPath, QDBusArgument
@pyqtClassInfo("D-Bus Interface", "org.mpris.MediaPlayer2")
class MprisRootAdaptor(QDBusAbstractAdaptor):
    def __init__(self, p): super().__init__(p); self.p = p
    @pyqtSlot()
    def Raise(self): self.p.show(); self.p.raise_(); self.p.activateWindow()
    @pyqtSlot()
    def Quit(self): self.p.close()
    @pyqtProperty(str)
    def Identity(self): return "DracoWave"
    @pyqtProperty(str)
    def DesktopEntry(self): return "dracowave"
    @pyqtProperty(bool)
    def CanQuit(self): return True
    @pyqtProperty(bool)
    def CanRaise(self): return True
    @pyqtProperty(bool)
    def HasTrackList(self): return False
    @pyqtProperty("QStringList")
    def SupportedUriSchemes(self): return ["file"]
    @pyqtProperty("QStringList")
    def SupportedMimeTypes(self): return ["audio/mpeg", "audio/flac", "audio/ogg", "video/mp4"]

@pyqtClassInfo("D-Bus Interface", "org.mpris.MediaPlayer2.Player")
class MprisPlayerAdaptor(QDBusAbstractAdaptor):
    def __init__(self, p): super().__init__(p); self.p = p
    @pyqtSlot()
    def Next(self): self.p.next()
    @pyqtSlot()
    def Previous(self): self.p.prev()
    @pyqtSlot()
    def PlayPause(self): self.p.toggle()
    @pyqtSlot()
    def Pause(self):
        if self.p.play_requested: self.p.toggle()
    @pyqtSlot()
    def Play(self):
        if not self.p.play_requested and self.p.has_tracks: self.p.toggle()
    @pyqtSlot()
    def Stop(self): self.Pause()
    @pyqtProperty(str)
    def PlaybackStatus(self): return self.p.mpris_status()
    @pyqtProperty("QVariantMap")
    def Metadata(self): return self.p.mpris_metadata()
    @pyqtProperty(bool)
    def CanGoNext(self): return self.p.has_tracks
    @pyqtProperty(bool)
    def CanGoPrevious(self): return self.p.has_tracks
    @pyqtProperty(bool)
    def CanPlay(self): return self.p.has_tracks
    @pyqtProperty(bool)
    def CanPause(self): return True
    @pyqtProperty(bool)
    def CanSeek(self): return False
    @pyqtProperty(bool)
    def CanControl(self): return True

PL_WIDTH = 300
COVER = 190
CHECKPOINT_SECONDS = 10
class TrackDelegate(QStyledItemDelegate):
    def __init__(self, win, parent):
        super().__init__(parent); self.win = win
    def sizeHint(self, opt, index): return QSize(0, 56)
    def paint(self, p, opt, index):
        current = self.win.is_current_row(index.row())
        path = index.data(Qt.ItemDataRole.UserRole)
        track = self.win.covers.get(path)
        title, artist = (track.title, track.artist) if track else (Path(path).stem, UNKNOWN)
        if artist == UNKNOWN and Path(path).suffix.lower() in VIDEO_EXTS:
            artist = "Video"
        dur = fmt(track.seconds) if track and track.seconds else ""
        r = opt.rect.adjusted(0, 3, 0, -3)
        fg, accent, on = self.win.th[3], self.win.th[5], self.win.th[6]
        p.save(); p.setRenderHint(QPainter.RenderHint.Antialiasing); p.setPen(Qt.PenStyle.NoPen)
        alpha = 58 if current else 36 if opt.state & QStyle.StateFlag.State_MouseOver else 26 if opt.state & QStyle.StateFlag.State_Selected else 0
        if alpha:
            p.setBrush(QColor(*fg, alpha)); p.drawRoundedRect(r, 12, 12)
        badge = QRect(r.left() + 7, r.top() + 7, 36, 36)
        f = QFont(opt.font)
        if track and track.image is not None:
            p.drawPixmap(badge, round_pix(QPixmap.fromImage(track.image), 36, 7))
        else:
            p.setBrush(QColor(accent)); p.drawRoundedRect(badge, 7, 7)
            f.setPixelSize(18); p.setFont(f); p.setPen(QColor(on))
            p.drawText(badge, Qt.AlignmentFlag.AlignCenter, "♪")
        if current:
            mark = QRect(badge.right() - 12, badge.bottom() - 12, 17, 17)
            p.setPen(QColor(on)); p.setBrush(QColor(accent)); p.drawEllipse(mark)
            f.setPixelSize(10); p.setFont(f)
            p.drawText(mark, Qt.AlignmentFlag.AlignCenter, "▶")
        f.setPixelSize(11); p.setFont(f)
        right = r.right() - 12
        p.setPen(QColor(*fg, 160))
        p.drawText(QRect(right - 48, r.top(), 48, r.height()), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, dur)
        x = badge.right() + 13; w = right - 56 - x
        for text, size, bold, a, y in ((title, 14, True, 255, 7), (artist, 12, False, 180, 27)):
            f.setPixelSize(size); f.setBold(bold); p.setFont(f); p.setPen(QColor(*fg, a))
            p.drawText(QRect(x, r.top() + y, w, 18), Qt.AlignmentFlag.AlignVCenter, p.fontMetrics().elidedText(text, Qt.TextElideMode.ElideRight, w))
        p.restore()

class PlaylistPanel(QWidget):
    def __init__(self, win, parent):
        super().__init__(parent); self.win = win
        lay = QVBoxLayout(self); lay.setContentsMargins(24, 16, 24, 24); lay.setSpacing(12)
        head = QHBoxLayout(); names = QVBoxLayout(); names.setSpacing(2)
        t = QLabel("Playlist"); t.setStyleSheet("color:#fff;font-size:20px;font-weight:bold;")
        self.count = QLabel(); self.count.setStyleSheet("color:rgba(255,255,255,160);font-size:12px;")
        names.addWidget(t); names.addWidget(self.count); head.addLayout(names); head.addStretch()
        x = QPushButton("\u2715"); x.setFixedSize(26, 26); x.setToolTip("Chiudi la playlist (Esc)")
        x.setStyleSheet("QPushButton{background:rgba(255,255,255,28);color:rgba(255,255,255,210);border:none;border-radius:13px;}QPushButton:hover{background:rgba(255,255,255,55);}")
        x.clicked.connect(win.toggle_playlist); head.addWidget(x, alignment=Qt.AlignmentFlag.AlignTop); lay.addLayout(head)
        controls = QHBoxLayout()
        self.selector = QComboBox()
        self.selector.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.selector.activated.connect(self._select)
        controls.addWidget(self.selector, 1)
        self.manage = QPushButton("Gestisci")
        menu = QMenu(self.manage)
        menu.addAction("Aggiungi brani…", win.add_tracks)
        menu.addSeparator()
        menu.addAction("Nuova playlist…", lambda: self._name("Nuova playlist"))
        menu.addAction("Rinomina…", lambda: self._name("Rinomina"))
        menu.addAction("Duplica…", lambda: self._name("Duplica"))
        menu.addAction("Esporta JSON…", self._export)
        menu.addSeparator()
        menu.addAction("Elimina…", self._delete)
        self.manage.setMenu(menu)
        controls.addWidget(self.manage)
        lay.addLayout(controls)
        self.list = QListWidget(); self.list.setUniformItemSizes(True); self.list.setMouseTracking(True); self.list.setItemDelegate(TrackDelegate(win, self.list))
        self.list.verticalScrollBar().valueChanged.connect(win.covers.scrolled)
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.list.setVerticalScrollMode(QListWidget.ScrollMode.ScrollPerPixel)
        self.list.setStyleSheet("QListWidget{background:transparent;border:none;outline:none;}QScrollBar:vertical{background:transparent;width:6px;margin:0;}QScrollBar::handle:vertical{background:rgba(255,255,255,70);border-radius:3px;min-height:30px;}QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical{height:0;}QScrollBar::add-page:vertical,QScrollBar::sub-page:vertical{background:transparent;}")
        self.list.itemDoubleClicked.connect(lambda it: win.play_i(self.list.row(it)))
        lay.addWidget(self.list, stretch=1)
        self.empty = QLabel("La playlist \u00e8 vuota.\nTrascina qui audio o video."); self.empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty.setStyleSheet("color:rgba(255,255,255,170);font-size:13px;"); lay.addWidget(self.empty, stretch=1)
        self.save = QPushButton("Salva playlist"); self.save.setFixedHeight(38)
        self.save.setStyleSheet("QPushButton{background:rgba(255,255,255,32);color:#fff;border:none;border-radius:19px;font-size:13px;font-weight:bold;}QPushButton:hover{background:rgba(255,255,255,58);}")
        self.save.clicked.connect(self._save); self.remove = QPushButton("Rimuovi brano"); self.remove.setFixedHeight(38); self.remove.setStyleSheet(self.save.styleSheet())
        self.remove.setToolTip("Toglie il brano selezionato dalla playlist (Canc). Il file resta sul disco.")
        self.remove.clicked.connect(self._remove)
        foot = QHBoxLayout(); foot.setSpacing(10); foot.addWidget(self.remove); foot.addWidget(self.save); lay.addLayout(foot)
        QShortcut(QKeySequence(Qt.Key.Key_Delete), self.list, context=Qt.ShortcutContext.WidgetShortcut).activated.connect(self._remove)
        self.title, self.close_btn = t, x
        for key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            QShortcut(QKeySequence(key), self.list, context=Qt.ShortcutContext.WidgetShortcut).activated.connect(lambda: self.list.currentRow() >= 0 and win.play_i(self.list.currentRow()))
        QShortcut(QKeySequence(Qt.Key.Key_Escape), self, context=Qt.ShortcutContext.WidgetWithChildrenShortcut).activated.connect(win.toggle_playlist)
        self.hide()
    def restyle(self):
        rgb = self.win._rgba
        self.title.setStyleSheet(f"color:{rgb(255)};font-size:20px;font-weight:bold;")
        self.count.setStyleSheet(f"color:{rgb(170)};font-size:12px;"); self.empty.setStyleSheet(f"color:{rgb(180)};font-size:13px;")
        for b, r in ((self.close_btn, 13), (self.save, 19), (self.remove, 19)):
            b.setStyleSheet(f"QPushButton{{background:{rgb(30)};color:{rgb(255)};border:none;border-radius:{r}px;font-size:13px;font-weight:bold;}}QPushButton:hover{{background:{rgb(58)};}}")
        self.list.viewport().update()
    def _select(self, row):
        key = self.selector.itemData(row)
        library = self.win.library
        if key in library.entries and key != library.active:
            library.active = key
            self.win.playlist_changed()

    def _name(self, action):
        library = self.win.library
        name = library.current["name"]
        if action == "Duplica":
            name = library.suggest(name + " - copia")
        elif action != "Rinomina":
            name = library.suggest()
        while True:
            name, ok = QInputDialog.getText(self, action, "Nome della playlist", text=name)
            if not ok:
                return
            try:
                if action == "Rinomina":
                    library.rename(name)
                else:
                    library.create(name, duplicate=action == "Duplica")
            except ValueError as exc:
                QMessageBox.warning(self, action, str(exc))
                continue
            self.win.playlist_changed()
            return

    def _delete(self):
        library = self.win.library
        buttons = QMessageBox.StandardButton
        answer = QMessageBox.question(self, "Elimina playlist",
            f'Eliminare «{library.current["name"]}»? I file resteranno sul disco.',
            buttons.Yes | buttons.No, buttons.No)
        if answer == buttons.Yes:
            library.delete()
            self.win.playlist_changed()

    def _export(self):
        path, _ = QFileDialog.getSaveFileName(self, "Esporta playlist", "DracoWave.json", "JSON (*.json)")
        if path:
            try:
                self.win.library.export(Path(path))
            except (OSError, ValueError) as exc:
                QMessageBox.warning(self, "Esportazione non riuscita", str(exc))

    def refresh_selector(self):
        library = self.win.library
        self.selector.clear()
        for key, entry in library.entries.items():
            self.selector.addItem(entry["name"], key)
        self.selector.setCurrentIndex(self.selector.findData(library.active))
        self.selector.setToolTip(library.current["name"])

    def _remove(self):
        row = self.list.currentRow()
        if row < 0: return
        self.win.remove_i(row)
        if self.list.count(): self.list.setCurrentRow(min(row, self.list.count() - 1))
    def _save(self):
        if not self.win.save_playlist(): return
        self.save.setText("Salvata \u2713")
        QTimer.singleShot(1500, lambda: self.save.setText("Salva playlist"))
    def refresh(self):
        items = self.win.playlist
        if [self.list.item(i).data(Qt.ItemDataRole.UserRole) for i in range(self.list.count())] != items:
            self.list.clear()
            for path in items:
                it = QListWidgetItem(); it.setData(Qt.ItemDataRole.UserRole, path); self.list.addItem(it)
        n = len(items); self.count.setText("1 brano" if n == 1 else f"{n} brani")
        self.list.setVisible(bool(n)); self.empty.setVisible(not n); self.remove.setEnabled(bool(n))
        if 0 <= self.win.idx < n:
            self.list.setCurrentRow(self.win.idx); self.list.scrollToItem(self.list.item(self.win.idx))
        self.list.viewport().update()
    def paintEvent(self, e):
        p = QPainter(self); p.fillRect(self.width() - 1, 16, 1, self.height() - 32, QColor(*self.win.th[3], 40)); p.end()

class Dial(QWidget):
    def __init__(self, win):
        super().__init__(); self.win = win; self.wheel = False; self.fill = QColor(0, 0, 0, 0)
    def place(self):
        w, h = self.win, self.width(); c = h // 2
        if self.wheel:
            x = c - 110
            for b, gx, gy, bw, bh in ((w.bmenu, 70, 8, 80, 36), (w.bp, 10, 86, 48, 48), (w.bplay, 68, 68, 84, 84), (w.bn, 162, 86, 48, 48), (w.btheme2, 70, 176, 80, 36)):
                b.setGeometry(x + gx, gy, bw, bh)
        else:
            w.bp.setGeometry(c - 98, 14, 48, 48); w.bplay.setGeometry(c - 34, 4, 68, 68); w.bn.setGeometry(c + 50, 14, 48, 48)
    def resizeEvent(self, e): self.place()
    def paintEvent(self, e):
        if not self.wheel: return
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing); p.setBrush(self.fill); p.setPen(QColor(127, 127, 127, 90))
        p.drawEllipse(self.width() // 2 - 110, 0, 220, 220); p.end()
    def wheelEvent(self, e):
        if self.wheel: self.win.vs.setValue(self.win.vs.value() + (5 if e.angleDelta().y() > 0 else -5))

def _set_text(widget, text):
    if widget.text() != text:
        widget.setText(text)


class BarView(QWidget):
    def __init__(self, win):
        super().__init__(); self.win = win
        self._cover_key = None
        self._label_keys = {}
        h = QHBoxLayout(self); h.setContentsMargins(16, 14, 18, 14); h.setSpacing(18)
        self.cov = QLabel(); self.cov.setFixedSize(150, 150); self.cov.setAlignment(Qt.AlignmentFlag.AlignCenter); h.addWidget(self.cov, alignment=Qt.AlignmentFlag.AlignTop)
        mid = QVBoxLayout(); mid.setSpacing(4); self.lt = QLabel(); self.la = QLabel()
        for l in (self.lt, self.la): l.setMinimumWidth(1); mid.addWidget(l)
        self.sl = QSlider(Qt.Orientation.Horizontal); self.sl.setRange(0, 1000); self.sl.setCursor(Qt.CursorShape.PointingHandCursor); mid.addStretch(); mid.addWidget(self.sl)
        self.times = QLabel(); mid.addWidget(self.times); mid.addStretch(); h.addLayout(mid, stretch=1)
        right = QVBoxLayout(); right.setSpacing(8)
        def row(specs, size):
            r = QHBoxLayout(); r.setSpacing(6); r.addStretch(); out = []
            for text, tip, fn in specs:
                b = win._button(text, tip, fn); b.setFixedSize(size, size); r.addWidget(b); out.append(b)
            right.addLayout(r); return out
        self.dots = row((("", "Minimizza", win.showMinimized), ("", "Chiudi", win.close)), 13)
        for b, c in zip(self.dots, ("#febc2e", "#ff5f57")): b.setStyleSheet(f"QPushButton{{background:{c};border:none;border-radius:6px;}}")
        self.bp, self.bplay, self.bn = row((("\u23ee", "Precedente", win.prev), ("\u25b6", "Play / Pausa", win.toggle), ("\u23ed", "Successivo", win.next)), 46)
        self.bo, self.bs, self.br, self.bpl, self.btheme = row((("\U0001f4c2", "Apri file o cartella", win.open_files), ("\U0001f500", "Casuale", win.toggle_shuf), ("\U0001f501", "Ripeti brano", win.toggle_rep), ("\u2630", "Playlist", win.toggle_playlist), ("\U0001f3a8", "Cambia tema", win._theme_menu)), 32)
        self.vs = QSlider(Qt.Orientation.Horizontal); self.vs.setRange(0, 100); self.vs.setFixedWidth(184); right.addWidget(self.vs, alignment=Qt.AlignmentFlag.AlignRight); h.addLayout(right)
        self.sl.sliderPressed.connect(lambda: setattr(win, "_seek", True)); self.sl.sliderMoved.connect(self._move); self.sl.sliderReleased.connect(win._seek_rel)
        self.vs.valueChanged.connect(win.vs.setValue)
    def _move(self, v): self.win.sl.setValue(v); self.win._seek_to_val(v)
    def restyle(self):
        w = self.win; rgb = w._rgba; accent, on = w.th[5], w.th[6]
        self.lt.setStyleSheet(f"color:{rgb(255)};font-size:20px;font-weight:bold;"); self.la.setStyleSheet(f"color:{rgb(190)};font-size:13px;")
        self.times.setStyleSheet(f"color:{rgb(170)};font-size:12px;")
        self.sl.setStyleSheet(w.sl.styleSheet()); self.vs.setStyleSheet(w.vs.styleSheet())
        btn = "QPushButton{background:%s;color:%s;border:none;border-radius:%dpx;font-size:%dpx;}QPushButton:hover{background:%s;}"
        for b in (self.bo, self.bpl, self.btheme):
            b.setStyleSheet(btn % (rgb(28), rgb(255), 16, 13, rgb(60)))
        for b in (self.bp, self.bn): b.setStyleSheet(btn % (rgb(28), rgb(255), 23, 15, rgb(60)))
        self.bplay.setStyleSheet(btn % (accent, on, 23, 17, accent))
        self.sync()
    def sync(self):
        w = self.win
        if self.isHidden(): return
        for mine, src in ((self.lt, w.lt), (self.la, w.la)):
            text = src.text()
            width = max(120, mine.width())
            key = (text, width, mine.font(), mine.logicalDpiX())
            if self._label_keys.get(mine) != key:
                _set_text(mine, mine.fontMetrics().elidedText(text, Qt.TextElideMode.ElideRight, width))
                if mine.toolTip() != text:
                    mine.setToolTip(text)
                self._label_keys[mine] = key
        _set_text(self.times, f"{w.le.text()} / {w.lr.text()}")
        _set_text(self.bplay, w.bplay.text())
        if not w._seek and self.sl.value() != w.sl.value():
            self.sl.setValue(w.sl.value())
        self._sync_cover()

    def _sync_cover(self):
        pix = self.win.cov.pixmap()
        # The placeholder uses theme colors. Artwork depends only on the source pixmap.
        key = self.win.th[5:7] if pix.isNull() else pix.cacheKey()
        if key == self._cover_key:
            return
        if pix.isNull():
            accent, on = key
            self.cov.setText("♪")
            self.cov.setStyleSheet(f"background:{accent};color:{on};border-radius:16px;font-size:52px;")
        else:
            if self.cov.styleSheet() != "background:transparent;":
                self.cov.setStyleSheet("background:transparent;")
            self.cov.setPixmap(round_pix(pix, 150, 16))
        self._cover_key = key


class MediaPlayer(QMainWindow):
    _playback_event = pyqtSignal(object)
    _saved = pyqtSignal(object)

    def __init__(self):
        self._closing = False
        self._generation = 0
        self._failed_indices = set()
        self._automatic = False
        self._resume_target = None
        self._resume_play = False
        self._restored_idle = False
        self._file_stamp = None
        self._seek_target = None
        self._checkpoint_due = 0
        self._active_entry_id = None
        self._loading = False
        super().__init__()
        self.setWindowTitle("DracoWave"); self.setWindowIcon(QIcon(str(Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent)) / "icon.png"))); self.resize(460, 620); self.setMinimumSize(400, 560)
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Window)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground); self.setAcceptDrops(True)
        self._drag = None; self._seek = False; self.library = SQLiteLibrary(Path.home() / ".config/beatframe"); self.shuf = False; self.rep = False
        self.bg1, self.bg2 = QColor(72, 58, 76), QColor(28, 32, 48); self.theme_mode = load_theme_mode()
        self._loaded = False
        try:
            online = json.loads(SETTINGS_PATH.read_text()).get("online_covers") is True
        except Exception:
            online = False
        self.covers = Covers(self, ALL_EXTS, online)
        self.covers.changed.connect(self._cover_changed)
        self._last_save = None
        self._save_error = None
        self._saved.connect(self._save_finished, Qt.ConnectionType.QueuedConnection)
        self._ui(); self._mpv(); self.load_playlist()
        self.tmr = QTimer(self); self.tmr.setInterval(250); self.tmr.timeout.connect(self._prog); self.tmr.timeout.connect(self.bar.sync); self.tmr.start()
        self._init_tray()
        self._mpris_bus=QDBusConnection.sessionBus(); self._mpris_ok=bool(self._mpris_bus.isConnected() and self._mpris_bus.registerService("org.mpris.MediaPlayer2.DracoWave")); (MprisRootAdaptor(self),MprisPlayerAdaptor(self),self._mpris_bus.registerObject("/org/mpris/MediaPlayer2",self)) if self._mpris_ok else None; self._last_mpris_state=None
        if self.library.resume:
            self._play_current(restore=True, paused=True)

    def _button(self, text, tip, fn, parent=None):
        b = QPushButton(text, parent) if parent else QPushButton(text); b.setToolTip(tip); b.clicked.connect(fn); return b
    def _ui(self):
        root = QWidget(self); self.setCentralWidget(root)
        lay = QVBoxLayout(root); lay.setContentsMargins(34, 18, 34, 22); lay.setSpacing(8)
        top = QHBoxLayout(); top.setSpacing(8)
        for color, tip, fn in (("#ff5f57", "Chiudi", self.close), ("#febc2e", "Minimizza", self.showMinimized), ("#28c840", "Massimizza", self._max)):
            b = self._button("", tip, fn); b.setFixedSize(13, 13); b.setStyleSheet(f"QPushButton{{background:{color};border:none;border-radius:6px;}}"); top.addWidget(b)
        top.addStretch(); self.brand = QLabel("DracoWave"); top.addWidget(self.brand); top.addStretch(); top.addSpacing(55); lay.addLayout(top); lay.addSpacing(10)
        self.stage = QStackedWidget(); self.stage.setMinimumHeight(196)
        cw = QWidget(); cl = QHBoxLayout(cw); cl.setContentsMargins(0, 0, 0, 0); self.cov = QLabel("Trascina qui\naudio o video"); self.cov.setFixedSize(COVER, COVER)
        self.cov.setAlignment(Qt.AlignmentFlag.AlignCenter); cl.addWidget(self.cov); self.stage.addWidget(cw)
        self.vw = QWidget(); self.vw.setAttribute(Qt.WidgetAttribute.WA_DontCreateNativeAncestors); self.vw.setAttribute(Qt.WidgetAttribute.WA_NativeWindow)
        self.vw.setStyleSheet("background:black;border-radius:14px;"); self.stage.addWidget(self.vw); lay.addWidget(self.stage, stretch=1)
        self.lt = QLabel("Nessun file"); self.la = QLabel("Apri o trascina un file"); self.lb = QLabel("")
        for l in (self.lt, self.la, self.lb): l.setAlignment(Qt.AlignmentFlag.AlignCenter); lay.addWidget(l)
        self.lt.setWordWrap(True)
        self.sl = QSlider(Qt.Orientation.Horizontal); self.sl.setRange(0, 1000); self.sl.setCursor(Qt.CursorShape.PointingHandCursor); self.sl.installEventFilter(self); self.sl.setToolTip("Avanzamento")
        self.sl.sliderPressed.connect(lambda: setattr(self, "_seek", True)); self.sl.sliderMoved.connect(self._seek_to_val); self.sl.sliderReleased.connect(self._seek_rel); lay.addWidget(self.sl)
        times = QHBoxLayout(); self.le = QLabel("0:00"); self.lr = QLabel("-0:00"); times.addWidget(self.le); times.addStretch(); times.addWidget(self.lr); lay.addLayout(times)
        self.dial = Dial(self); lay.addSpacing(8); lay.addWidget(self.dial)
        self.bp = self._button("\u23ee", "Precedente", self.prev, self.dial); self.bplay = self._button("\u25b6", "Play / Pausa", self.toggle, self.dial)
        self.bn = self._button("\u23ed", "Successivo", self.next, self.dial)
        self.bmenu = self._button("LISTA", "Playlist", self.toggle_playlist, self.dial); self.btheme2 = self._button("TEMA", "Cambia tema", self._theme_menu, self.dial)
        vr = QHBoxLayout(); vr.setContentsMargins(24, 2, 24, 2)
        self.vs = QSlider(Qt.Orientation.Horizontal); self.vs.setRange(0, 100); self.vs.setValue(80); self.vs.setToolTip("Volume: 80%"); self.vs.valueChanged.connect(self._set_vol)
        self.vol_icons = [QLabel("\U0001f508"), QLabel("\U0001f50a")]
        vr.addWidget(self.vol_icons[0]); vr.addWidget(self.vs, stretch=1); vr.addWidget(self.vol_icons[1]); lay.addLayout(vr)
        br = QHBoxLayout()
        self.bo = self._button("\U0001f4c2", "Apri file o cartella", self.open_files); self.bs = self._button("\U0001f500", "Casuale", self.toggle_shuf)
        self.br = self._button("\U0001f501", "Ripeti brano", self.toggle_rep); self.btheme = self._button("Tema", "Cambia tema", self._theme_menu)
        self.bpl = self._button("\u2630", "Playlist", self.toggle_playlist)
        for b in (self.bo, self.bs, self.br, self.bpl): b.setFixedSize(38, 38)
        self.btheme.setFixedHeight(34)
        br.addWidget(self.bo); br.addWidget(self.bs); br.addStretch(); br.addWidget(self.btheme); br.addStretch(); br.addWidget(self.br); br.addWidget(self.bpl); lay.addLayout(br)
        self.takeCentralWidget(); box = QWidget(self); h = QHBoxLayout(box); h.setContentsMargins(0, 0, 0, 0); h.setSpacing(0)
        self.pl_panel = PlaylistPanel(self, box); self.pl_panel.setFixedWidth(PL_WIDTH); h.addWidget(self.pl_panel); h.addWidget(root, stretch=1)
        self.root_view = root; self.bar = BarView(self); self.bar.hide(); h.addWidget(self.bar, stretch=1, alignment=Qt.AlignmentFlag.AlignTop)
        self.bar.vs.setValue(self.vs.value()); self.bar.sl.installEventFilter(self); self.vs.valueChanged.connect(self.bar.vs.setValue)
        self.setCentralWidget(box); self._apply_theme()
    def _rgba(self, alpha):
        r, g, b = self.th[3]; return f"rgba({r},{g},{b},{alpha})"
    def _theme_menu(self):
        m = QMenu(self)
        for key, t in THEMES.items():
            a = m.addAction(t[0]); a.setCheckable(True); a.setChecked(key == self.theme_mode); a.triggered.connect(lambda _=False, k=key: self._on_theme_changed(k))
        m.addSeparator()
        action = m.addAction("Copertine online (MusicBrainz e Cover Art Archive)")
        action.setCheckable(True); action.setChecked(self.covers.online)
        action.toggled.connect(self._online_covers)
        m.exec(QCursor.pos())

    def _online_covers(self, enabled):
        save_setting("online_covers", enabled)
        self.covers.enable(enabled)
        self.pl_panel.list.viewport().update()

    def _cover_changed(self, path):
        if self._closing:
            return
        self.pl_panel.list.viewport().update()
        if path != self.covers.current:
            return
        track = self.covers.get(path)
        self.lt.setText(track.title if track else Path(path).stem)
        self.la.setText(track.artist if track else UNKNOWN)
        self.lb.setText(track.album if track else "")
        if track and track.image is not None:
            self.cov.setPixmap(round_pix(QPixmap.fromImage(track.image), COVER, 18))
        else:
            self.cov.setText("♪")
        self._style_cover()
        self.bar.sync()
        self._sync_mpris()

    def _style_cover(self):
        if not self.cov.pixmap().isNull(): self.cov.setStyleSheet("background:transparent;"); return
        self.cov.setStyleSheet(f"background:{self.th[5]};color:{self.th[6]};border-radius:18px;font-size:{'56px' if self.cov.text() == chr(9834) else '15px'};")
    def eventFilter(self, obj, e):
        if not hasattr(self, "bar"): return super().eventFilter(obj, e)
        if obj in (self.sl, self.bar.sl) and e.type() == e.Type.MouseButtonPress and e.button() == Qt.MouseButton.LeftButton:
            self._seek = True
            w = max(1, obj.width())
            ratio = min(1.0, max(0.0, e.position().x() / w))
            val = int(ratio * 1000)
            obj.setValue(val); self.sl.setValue(val)
            self._seek_to_val(val)
            return True
        if obj in (self.sl, self.bar.sl) and e.type() == e.Type.MouseButtonRelease and e.button() == Qt.MouseButton.LeftButton:
            self._seek = False
            return True
        return super().eventFilter(obj, e)

    def _mpv(self):
        locale.setlocale(locale.LC_NUMERIC, "C")
        self.p = mpv.MPV(wid=str(int(self.vw.winId())), vo="gpu", hwdec="auto-safe", keep_open="no", input_default_bindings=False, input_vo_keyboard=False)
        self.p.volume = 80
        self._playback_event.connect(self._handle_playback, Qt.ConnectionType.QueuedConnection)

        # Only the MPV event thread touches this ID. FILE_LOADED has no payload.
        started_id = None

        @self.p.event_callback("start-file", "file-loaded", "end-file")
        def _on_playback(ev):
            nonlocal started_id
            kind = ev.event_id.value
            if kind == mpv.MpvEventID.START_FILE:
                started_id = ev.data.playlist_entry_id
            elif kind == mpv.MpvEventID.FILE_LOADED:
                self._playback_event.emit((started_id, None, None, None))
            else:
                data = ev.data
                if data.playlist_entry_id == started_id:
                    started_id = None
                # Copy native values before MPV reuses the event buffer.
                self._playback_event.emit((data.playlist_entry_id, data.reason,
                                           data.error, data.playlist_insert_id))

    @staticmethod
    def _stamp(path):
        try:
            info = Path(path).stat()
            if stat.S_ISREG(info.st_mode):
                return info.st_size, info.st_mtime_ns
        except (OSError, ValueError):
            return None

    def _checkpoint(self, final=False):
        # Do not let a paused decoder's frame rounding move the bookmark on each launch.
        if self._restored_idle or not self._loaded or not self._file_stamp or not self.queue.current:
            return
        now = time.monotonic()
        if not final and now < self._checkpoint_due:
            return
        self._checkpoint_due = now + CHECKPOINT_SECONDS
        try:
            if self.p.seeking:
                if not final or self._seek_target is None:
                    self._checkpoint_due = now + 1
                    return
                pos = self._seek_target
            elif self.p.eof_reached:
                pos = 0
            else:
                pos = self.p.time_pos
                self._seek_target = None
            duration = self.p.duration
        except Exception:
            return
        if not all(isinstance(v, (int, float)) and math.isfinite(v) for v in (pos, duration)):
            return
        if duration <= 0 or pos < 0:
            return
        point = None
        if 0 < pos < duration:
            point = ResumePoint(self.queue.current.id, pos, *self._file_stamp)
        if point != self.library.resume or self._save_error:
            self.library.resume = point
            self._autosave()

    def _restore_loaded(self):
        target = self._resume_target
        self._resume_target = None
        try:
            duration = self.p.duration
            if (self.p.seekable and duration and math.isfinite(duration)
                    and 0 < target < duration):
                self.p.command("seek", str(target), "absolute+exact")
            else:
                self.library.resume = None
                self._autosave()
        except Exception as exc:
            print(f"MPV: ripristino posizione non riuscito: {exc}", file=sys.stderr)
        self._restored_idle = not self._resume_play
        self.p.pause = not self._resume_play
        self.bplay.setText("⏸" if self._resume_play else "▶")

    def _invalidate_playback(self):
        self._resume_target = None
        self._restored_idle = False
        self._seek_target = None
        self._generation += 1
        self._active_entry_id = None
        self._loading = self._loaded = False

    def _playback_failed(self, error):
        self._invalidate_playback()
        print(f"MPV: {error}", file=sys.stderr)
        if self._automatic:
            self._failed_indices.add(self.queue.index)
            if len(self._failed_indices) < len(self.queue.items):
                generation = self._generation
                def skip_failed():
                    if not self._closing and generation == self._generation:
                        self._advance(1, automatic=True)
                QTimer.singleShot(0, skip_failed)
                return
        self.bplay.setText("▶")
        self.pl_panel.list.viewport().update()
        self.sl.setValue(0)
        self.le.setText("0:00")
        self.lr.setText("-0:00")
        self._sync_mpris()

    @pyqtSlot(object)
    def _handle_playback(self, event):
        entry_id, reason, error, inserted_id = event
        if self._closing or entry_id is None or entry_id != self._active_entry_id:
            return
        if reason is None:  # FILE_LOADED
            self._loading = False
            self._loaded = True
            if self._resume_target is not None:
                self._restore_loaded()
            self._checkpoint_due = time.monotonic() + CHECKPOINT_SECONDS
            self._sync_mpris()
            return

        # No automatic advance while preparing a paused startup frame, even on EOF.
        idle = self._restored_idle
        # Consume the ID before any action that can start a new load.
        self._invalidate_playback()
        end = mpv.MpvEventEndFile
        if reason == end.ERROR:
            self._playback_failed(error)
        elif reason == end.REDIRECT and inserted_id:
            self._active_entry_id = inserted_id
            self._loading = True
        elif reason == end.EOF and idle:
            self.library.resume = None
            self._autosave()
            self._sync_mpris()
        elif reason == end.EOF and self.queue.current:
            self._failed_indices.clear()
            if self.rep:
                # loop-file normally loops internally. Repeat may have been
                # enabled after the final EOF was already queued.
                self._play_current(automatic=True)
            else:
                self._advance(1, automatic=True)
        else:
            self.bplay.setText("▶")
            self._sync_mpris()

    def _style_toggle(self, button, bar_button, active):
        rgb = self._rgba
        colors = (rgb(110 if active else 28), rgb(255))
        style = "QPushButton{background:%s;color:%s;border:none;border-radius:%dpx;font-size:%dpx;%s}QPushButton:hover{background:%s;}"
        button.setStyleSheet(style % (*colors, 19, 14, "font-weight:bold;", rgb(60)))
        bar_button.setStyleSheet(style % (*colors, 16, 13, "", rgb(60)))

    def _apply_theme(self):
        self.th = THEMES[self.theme_mode]; name, skin, bg, fg, screen, accent, on = self.th
        wheel = skin == "ghiera"; rgb = self._rgba
        self.brand.setStyleSheet(f"color:{rgb(170)};font-size:13px;font-weight:bold;")
        self.lt.setStyleSheet(f"color:{rgb(255)};font-size:19px;font-weight:bold;")
        self.la.setStyleSheet(f"color:{rgb(200)};font-size:13px;")
        for l in (self.lb, self.le, self.lr): l.setStyleSheet(f"color:{rgb(170)};font-size:12px;")
        for l in self.vol_icons: l.setStyleSheet(f"color:{rgb(200)};")
        groove = "QSlider::groove:horizontal{height:6px;background:%s;border-radius:3px;}QSlider::sub-page:horizontal{background:%s;border-radius:3px;}" % (rgb(50), accent if wheel else rgb(235))
        self.sl.setStyleSheet(groove + "QSlider::handle:horizontal{width:12px;height:12px;margin:-3px 0;border-radius:6px;background:%s;}" % rgb(255))
        self.vs.setStyleSheet(groove + "QSlider::handle:horizontal{width:0px;}")
        btn = "QPushButton{background:%s;color:%s;border:none;border-radius:%dpx;font-size:%dpx;font-weight:bold;}QPushButton:hover{background:%s;}"
        self._style_toggle(self.bs, self.bar.bs, self.shuf)
        self._style_toggle(self.br, self.bar.br, self.rep)
        for b in (self.bo, self.bpl):
            b.setStyleSheet(btn % (rgb(28), rgb(255), 19, 14, rgb(60)))
        self.btheme.setStyleSheet(btn % (rgb(28), rgb(255), 17, 12, rgb(60)) + "QPushButton{padding:0 16px;}")
        flat = btn % ("transparent", rgb(255), 18, 16, rgb(35))
        for b in (self.bp, self.bn): b.setStyleSheet(flat)
        for b in (self.bmenu, self.btheme2): b.setStyleSheet(btn % ("transparent", rgb(255), 18, 12, rgb(35)))
        if wheel: self.bplay.setStyleSheet(btn % (accent, on, 42, 26, accent))
        else: self.bplay.setStyleSheet(btn % (rgb(255), "#111111" if fg == (255, 255, 255) else "#ffffff", 34, 22, rgb(220)))
        self.dial.wheel = wheel; self.dial.fill = QColor(0, 0, 0, 80) if fg == (255, 255, 255) else QColor(255, 255, 255, 235)
        self.dial.setFixedHeight(222 if wheel else 76); self.dial.place(); self.dial.update()
        for w in (self.bmenu, self.btheme2): w.setVisible(wheel)
        for w in (self.bpl, self.btheme): w.setVisible(not wheel)
        self.btheme.setText("Tema: " + name.replace("Vetro ", ""))
        self.lb.setVisible(not wheel)
        self._style_cover(); self.pl_panel.restyle()
        self.root_view.setVisible(skin != "barra"); self.bar.setVisible(skin == "barra"); self.bar.restyle()
        self._fit(); self.update()
    def _fit(self):
        skin, opened = self.th[1], not self.pl_panel.isHidden(); extra = PL_WIDTH if opened else 0
        if skin == "barra": minw, width, height = 780, 820, (500 if opened else 180)
        else: minw, width, height = 400, 460, (752 if skin == "ghiera" else 640)
        self.setMinimumSize(minw + extra, height)
        if not self.isMaximized(): self.resize(width + extra, height)

    def _on_theme_changed(self, mode):
        self.theme_mode = mode; save_setting("theme", mode); self._apply_theme()

    def paintEvent(self, e):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing); p.setPen(Qt.PenStyle.NoPen)
        wheel = self.th[1] == "ghiera"; rad = 0 if self.isMaximized() else (40 if wheel else 26)
        p.setBrush(QColor(*self.th[2])); p.drawRoundedRect(0, 0, self.width(), self.height(), rad, rad)
        if wheel:
            top = self.stage.mapTo(self, self.stage.rect().topLeft()).y() - 8
            bottom = self.le.mapTo(self, self.le.rect().bottomLeft()).y() + 10
            left = self.stage.mapTo(self, self.stage.rect().topLeft()).x() - 14
            p.setBrush(QColor(self.th[4])); p.drawRoundedRect(left, top, self.stage.width() + 28, bottom - top, 18, 18)
        p.end()
    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton and not self.isMaximized(): self.windowHandle().startSystemMove()
    def _max(self): self.showNormal() if self.isMaximized() else self.showMaximized()
    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls(): e.acceptProposedAction()
    def dropEvent(self, e):
        files = [str(Path(u.toLocalFile())) for u in e.mimeData().urls() if Path(u.toLocalFile()).suffix.lower() in ALL_EXTS]
        self._append_tracks(files)

    def add_tracks(self):
        patterns = " ".join("*" + ext for ext in sorted(ALL_EXTS))
        files, _ = QFileDialog.getOpenFileNames(self, "Aggiungi brani", str(Path.home()),
                                                f"Audio e video ({patterns})")
        if files:
            self.library.append(files)
            self.playlist_changed()

    def _append_tracks(self, files):
        if files:
            first = len(self.playlist)
            self.library.append(files)
            self.play_i(first)

    def open_files(self):
        start=str(Path.home()/"Musica") if (Path.home()/"Musica").exists() else str(Path.home())
        d=QFileDialog(self,"DracoWave",start); d.setOption(QFileDialog.Option.DontUseNativeDialog,True); d.setFileMode(QFileDialog.FileMode.Directory); d.setOption(QFileDialog.Option.ShowDirsOnly,False)
        if not d.exec(): return
        exts=ALL_EXTS
        files,seen=[],set()
        for r in d.selectedFiles():
            q=Path(r); items=list(q.rglob("*")) if q.is_dir() else [q]
            for f in sorted(items,key=lambda x:str(x).lower()):
                if f.is_file() and f.suffix.lower() in exts:
                    k=str(f.resolve())
                    if k not in seen: seen.add(k); files.append(k)
        self._append_tracks(files)

    def play_i(self, i):
        if self._closing or not 0 <= i < len(self.playlist):
            return
        self.library.start_queue(i)
        self._play_current()

    def _play_current(self, automatic=False, *, restore=False, paused=False):
        if self._closing or not self.queue.current:
            return
        self._invalidate_playback()
        self._automatic = automatic
        if not automatic:
            self._failed_indices.clear()
        path = self.queue.current.path
        self._file_stamp = self._stamp(path)
        point = self.library.resume if restore else None
        if paused:
            if not self._file_stamp:
                # Removable drive or unavailable file. Keep the point for a later retry.
                self.lt.setText(Path(path).name)
                self.la.setText("File non disponibile")
                self.bar.sync()
                return
            self._restored_idle = True
        if (point and point.item_id == self.queue.current.id
                and self._file_stamp == (point.size, point.mtime_ns)):
            self._resume_target = point.seconds
            self._resume_play = not paused
        elif not restore or self._file_stamp is not None:
            self.library.resume = None
            if paused:
                self._autosave()
                self._restored_idle = False
                return
        source = self.library.update_source_cursor()
        vid = Path(path).suffix.lower() in VIDEO_EXTS
        self.covers.current = path
        self._cover_changed(path)
        self.stage.setCurrentIndex(1 if vid else 0)
        try:
            if paused or self._resume_target is not None:
                self.p.pause = True
            # MPV.play() discards the loadfile result, including the entry ID.
            result = self.p.command("loadfile", path.encode(mpv.fs_enc), "replace")
            entry_id = result.get("playlist_entry_id") if isinstance(result, dict) else None
            if type(entry_id) is not int or entry_id <= 0:
                raise ValueError("playlist_entry_id mancante o non valido")
            self._active_entry_id = entry_id
            self._loading = True
            if not paused and self._resume_target is None:
                self.p.pause = False
        except Exception as exc:
            # A load can already be running even if its ID was unavailable.
            self._invalidate_playback()
            try:
                self.p.command("stop")
            except Exception as stop_error:
                print(f"MPV stop: {stop_error}", file=sys.stderr)
            self._playback_failed(exc)
        else:
            self.bplay.setText("▶" if paused else "⏸")
        if source == self.library.active:
            self._refresh_playlist()
        else:
            self.pl_panel.list.viewport().update()
        if not restore or self.library.resume != point:
            self._autosave()

    def remove_i(self, i):
        if not 0 <= i < len(self.playlist):
            return
        self.library.remove(i)
        self.playlist_changed()

    @property
    def queue(self):
        return self.library.queue

    @property
    def has_tracks(self):
        return bool(self.queue.current or self.playlist)

    @property
    def has_session(self):
        return self._loaded or self._loading

    def toggle(self):
        if self._resume_target is not None:
            self._resume_play = not self._resume_play
            self.bplay.setText("⏸" if self._resume_play else "▶")
        elif self.has_session:
            self._restored_idle = False
            self.p.pause = not self.p.pause
            if self.p.pause:
                self._checkpoint_due = time.monotonic() + 1
            self.bplay.setText("▶" if self.p.pause else "⏸")
        elif self.queue.current:
            self._play_current(restore=True)
        elif self.playlist:
            self.play_i(self.idx)
        else:
            self.open_files()

    def _advance(self, direction, automatic=False):
        if not self.queue.current and self.playlist:
            self.library.start_queue(self.idx)
        if not automatic:
            self._failed_indices.clear()
        if self.queue.step(direction, self.shuf, self._failed_indices):
            self._play_current(automatic)

    def prev(self):
        self._advance(-1)

    def next(self):
        self._advance(1)

    def _set_vol(self, v):
        self.p.volume = v
        self.vs.setToolTip(f"Volume — {v}%")
    def toggle_shuf(self):
        self.shuf = not self.shuf
        self.queue.reset_shuffle()
        self.bs.setToolTip("Casuale (attivo)" if self.shuf else "Casuale (off)")
        self._style_toggle(self.bs, self.bar.bs, self.shuf)
    def toggle_playlist(self):
        pl = self.pl_panel; opening = pl.isHidden()
        pl.setVisible(opening); self._fit()
        if not opening: self.covers.scrolled()
        if not self.isMaximized(): self.move(self.x() + (-PL_WIDTH if opening else PL_WIDTH), self.y())
        if opening: pl.refresh(); pl.list.setFocus()
    def _refresh_playlist(self):
        if not self.pl_panel.isHidden(): self.pl_panel.refresh()
    @property
    def playlist(self):
        return self.library.current["items"]

    @property
    def idx(self):
        return self.library.current["idx"]

    def is_current_row(self, row):
        item = self.queue.current
        return bool(item and self.has_session and 0 <= row < len(self.playlist)
                    and self.library.current["ids"][row] == item.source)

    def playlist_changed(self):
        # Navigation and edits never take ownership of the current mpv load.
        self.pl_panel.refresh_selector()
        self._refresh_playlist()
        self._sync_mpris()
        self._autosave()

    def _autosave(self):
        try:
            self._last_save = self.library.save_async()
            self._last_save.add_done_callback(self._saved.emit)
        except (OSError, ValueError) as exc:
            self._last_save = None
            self._report_save_error(exc)

    def _report_save_error(self, error):
        if self._save_error != str(error):
            self._save_error = str(error)
            QMessageBox.warning(self, "Playlist non salvate", str(error))

    @pyqtSlot(object)
    def _save_finished(self, future):
        if self._closing or future is not self._last_save:
            return
        if future.exception():
            self._report_save_error(future.exception())
        else:
            self._save_error = None

    def save_playlist(self):
        try:
            self._last_save = None
            self.library.save()
            self._save_error = None
        except (OSError, ValueError) as exc:
            self._save_error = str(exc)
            QMessageBox.warning(self, "Playlist non salvate", str(exc))
            return False
        return True

    def load_playlist(self):
        try:
            self.library.load()
            if self.library.source_changed:
                QMessageBox.warning(self, "Archivio JSON cambiato",
                    "I JSON originali sono cambiati dopo la migrazione. Uso SQLite senza sovrascriverli.")
        except (OSError, ValueError) as exc:
            QMessageBox.warning(self, "Errore archivio playlist",
                                f"Modifiche non salvate. Puoi esportare la playlist in JSON.\n{exc}")
        self.pl_panel.refresh_selector()

    def toggle_rep(self):
        self.rep = not self.rep
        self.p.loop_file = "inf" if self.rep else "no"
        self.br.setToolTip("Ripeti brano (attivo)" if self.rep else "Ripeti brano (off)")
        self._style_toggle(self.br, self.bar.br, self.rep)
    def _seek_to_val(self, val):
        dur = self.p.duration
        if dur:
            target = (val / 1000.0) * dur
            try:
                self.p.seek(target, reference="absolute")
            except Exception:
                self.p.time_pos = target
            self._restored_idle = False
            self._seek_target = target
            self._checkpoint_due = time.monotonic() + 1
            self.le.setText(fmt(target))
            self.lr.setText("-" + fmt(max(0, dur - target)))

    def _seek_rel(self):
        self._seek = False
        self._seek_to_val(self.sl.value())
    @property
    def play_requested(self):
        return (self._loading or self._loaded) and not self.p.pause
    @property
    def playing(self): return self._loaded and not self.p.pause
    def mpris_status(self):
        return "Playing" if self.playing else "Paused" if self._loaded else "Stopped"
    def mpris_metadata(self):
        if not self._loaded or not self.queue.current: return {}
        return {"mpris:trackid": QDBusObjectPath(f"/org/beatframe/track/{self.queue.current.id}"), "xesam:title": self.lt.text(), "xesam:artist": QDBusArgument([self.la.text()], QMetaType.Type.QStringList.value)}
    def _sync_mpris(self):
        if not getattr(self, "_mpris_ok", False): return
        state = (self.mpris_status(), self.lt.text(), self.la.text(), self.queue.current, self.has_tracks)
        if state == self._last_mpris_state: return
        self._last_mpris_state = state
        m = QDBusMessage.createSignal("/org/mpris/MediaPlayer2", "org.freedesktop.DBus.Properties", "PropertiesChanged")
        m.setArguments(["org.mpris.MediaPlayer2.Player", {"PlaybackStatus": state[0], "Metadata": self.mpris_metadata(),
                        "CanPlay": self.has_tracks, "CanGoNext": self.has_tracks,
                        "CanGoPrevious": self.has_tracks}, QDBusArgument([], QMetaType.Type.QStringList.value)])
        self._mpris_bus.send(m)

    def _prog(self):
        if self._closing or self._seek: return
        self._checkpoint()
        try: pos, dur = (self.p.time_pos, self.p.duration) if self._loaded else (None, None)
        except Exception: pos, dur = None, None
        if pos is not None and dur:
            progress = int((pos / dur) * 1000)
            if self.sl.value() != progress:
                self.sl.setValue(progress)
            _set_text(self.le, fmt(pos))
            _set_text(self.lr, "-" + fmt(dur - pos))
        if getattr(self, "tray", None):
            title = self.lt.text().strip()
            tip = f"DracoWave — {title}" if title else "DracoWave"
            if self.tray.toolTip() != tip:
                self.tray.setToolTip(tip)

        self._sync_mpris()

    def _init_tray(self):
        if not QSystemTrayIcon.isSystemTrayAvailable(): self.tray=None; return
        ic=QIcon(str(Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent)) / "icon.png"))
        self.tray = QSystemTrayIcon(ic, self); self.tray.setToolTip("DracoWave")
        m = QMenu(self); m.addAction("Play / Pausa", self.toggle); m.addAction("Precedente", self.prev); m.addAction("Successivo", self.next)
        m.addSeparator(); m.addAction("Mostra / Nascondi", self._show_hide); m.addSeparator(); m.addAction("Esci", self._quit)
        self.tray.setContextMenu(m)
        self.tray.activated.connect(lambda r: self._show_hide() if r == QSystemTrayIcon.ActivationReason.Trigger else None)
        self.tray.show()
    def _show_hide(self):
        if self.isVisible() and not self.isMinimized(): self.hide()
        else: self.showNormal(); self.raise_(); self.activateWindow()
    def _quit(self):
        if self.close():
            QApplication.quit()
    def closeEvent(self, e):
        self._checkpoint(final=True)
        try:
            self.library.flush()
            if self._last_save is None and self._save_error:
                raise ValueError(self._save_error)
        except (OSError, ValueError) as exc:
            buttons = QMessageBox.StandardButton
            answer = QMessageBox.warning(self, "Playlist non salvate",
                f"{exc}\nChiudere perdendo le modifiche non salvate?",
                buttons.Discard | buttons.Cancel, buttons.Cancel)
            if answer != buttons.Discard:
                e.ignore()
                return
        self._closing = True
        self.library.close()
        self.covers.enable(False)
        self.tmr.stop()
        self._invalidate_playback()
        if getattr(self, "tray", None): self.tray.hide()
        self.p.terminate(); super().closeEvent(e)
if __name__ == "__main__":
    # Keep the video widget native without creating opaque Wayland surfaces for its siblings.
    QApplication.setAttribute(Qt.ApplicationAttribute.AA_DontCreateNativeWidgetSiblings)
    app = QApplication(sys.argv); app.setDesktopFileName("dracowave"); app.setWindowIcon(QIcon(str(Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent)) / "icon.png"))); w = MediaPlayer(); w.show(); sys.exit(app.exec())
