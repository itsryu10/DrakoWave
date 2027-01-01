import language
from language import tr
from branding import application_icon
from draco import Navigation, surface
from engine import PlaybackMixin, load_options
from mpris import MprisMixin, MprisPlayerAdaptor, MprisRootAdaptor, QDBusConnection
import settings
from themes import THEMES, LEGACY, palette, colors, ink
from video import VideoWindow, VideoSurface
from tray import TrayMixin
import math
import time
import sys
from playlist_panel import PlaylistPanel
from playlist_models import IDENTITY
from collections import OrderedDict
from covers import Covers, UNKNOWN, remember
from pathlib import Path
from PyQt6.QtCore import Qt, QTimer, pyqtSignal, pyqtSlot, pyqtProperty, pyqtClassInfo, QSize, QRect, QMetaType
from PyQt6.QtGui import QIcon, QPixmap, QPainter, QPainterPath, QColor, QLinearGradient, QCursor, QFont, QShortcut, QKeySequence
from PyQt6.QtWidgets import QSystemTrayIcon, QMenu, QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QSlider, QFileDialog, QStackedWidget, QComboBox, QListWidget, QListWidgetItem, QStyledItemDelegate, QStyle
from PyQt6.QtWidgets import QInputDialog, QMessageBox
from library_store import SQLiteLibrary
import mpv
from media_kind import AUDIO_EXTS, VIDEO_EXTS
ALL_EXTS = AUDIO_EXTS | VIDEO_EXTS
def fmt(sec):
    if sec is None or sec < 0: return "0:00"
    t = int(sec); m, s = divmod(t, 60); h, m = divmod(m, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"

# nome, stile, sfondo (RGBA), testo (RGB), schermo, colore principale, testo sul colore principale
SETTINGS_PATH = Path.home() / ".config/beatframe/settings.json"


def save_setting(key, value):
    settings.save(SETTINGS_PATH, key, value)


def round_pix(pix, size, rad):
    sc = pix.scaled(size, size, Qt.AspectRatioMode.KeepAspectRatioByExpanding, Qt.TransformationMode.SmoothTransformation)
    cr = sc.copy((sc.width()-size)//2, (sc.height()-size)//2, size, size)
    out = QPixmap(size, size); out.fill(Qt.GlobalColor.transparent)
    p = QPainter(out); p.setRenderHint(QPainter.RenderHint.Antialiasing)
    path = QPainterPath(); path.addRoundedRect(0, 0, size, size, rad, rad); p.setClipPath(path); p.drawPixmap(0, 0, cr); p.end()
    return out
PL_WIDTH = 300
COVER = 190
def artwork(covers, path, track):
    custom = getattr(covers, "custom", {}).get(("track", path))
    if custom:
        pix = QPixmap()
        if pix.loadFromData(custom):
            return pix
    if track and track.image is not None:
        return QPixmap.fromImage(track.image)
    return None


class TrackDelegate(QStyledItemDelegate):
    def __init__(self, win, parent):
        super().__init__(parent); self.win = win
        self.thumbnails = OrderedDict()
    def sizeHint(self, opt, index): return QSize(0, 56)
    def paint(self, p, opt, index):
        panel = getattr(self.parent(), "panel", None)
        current = panel.current(index) if panel else self.win.is_current_row(index.row())
        path = index.data(Qt.ItemDataRole.UserRole)
        track = self.win.covers.get(path)
        title, artist = (track.title, track.artist) if track else (Path(path).stem, UNKNOWN)
        if artist is UNKNOWN and panel and panel.tracks.video.get(path):
            artist = "Video"
        elif artist is UNKNOWN:
            artist = tr(UNKNOWN)
        if panel:
            if panel.view == "history":
                artist = panel.timestamps.get(index.data(IDENTITY), "") + " · " + artist
        dur = fmt(track.seconds) if track and track.seconds else ""
        r = opt.rect.adjusted(0, 3, 0, -3)
        fg, accent, on = self.win.th[3], self.win.th[5], self.win.th[6]
        p.save(); p.setRenderHint(QPainter.RenderHint.Antialiasing); p.setPen(Qt.PenStyle.NoPen)
        selected = opt.state & QStyle.StateFlag.State_Selected
        alpha = 85 if selected else 58 if current else 36 if opt.state & QStyle.StateFlag.State_MouseOver else 0
        extended = panel and getattr(self.win, "expanded", False) and r.width() >= 350
        if alpha:
            highlight = QColor(accent) if extended else QColor(*fg)
            highlight.setAlpha(alpha + (15 if extended else 0))
            p.setBrush(highlight); p.drawRoundedRect(r, 12, 12)
        badge = QRect(r.left() + (32 if extended else 7), r.top() + 7, 36, 36)
        f = QFont(opt.font)
        custom = getattr(self.win.covers, "custom", {}).get(("track", path))
        if custom or (track and track.image is not None):
            key = (path, custom or track.image.cacheKey(), opt.widget.devicePixelRatioF() if opt.widget else 1)
            if key not in self.thumbnails:
                pix = artwork(self.win.covers, path, track)
                if pix:
                    remember(self.thumbnails, key, round_pix(pix, 36, 7), 256)
            if key in self.thumbnails:
                p.drawPixmap(badge, self.thumbnails[key])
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
        if extended:
            center = Qt.AlignmentFlag.AlignCenter
            p.drawText(QRect(r.left(), r.top(), 30, r.height()), center, str(index.row()+1))
            p.fillRect(r.left(), r.bottom(), r.width(), 1, QColor(*fg, 22))
            split = int(w * .54)
            for value, start, width, bold in ((title, x, split-6, True), (artist, x+split, w-split, False)):
                f.setPixelSize(13)
                f.setBold(bold)
                p.setFont(f)
                p.setPen(QColor(*fg, 255 if bold else 204))
                p.drawText(QRect(start, r.top(), width, r.height()), Qt.AlignmentFlag.AlignVCenter,
                           p.fontMetrics().elidedText(value, Qt.TextElideMode.ElideRight, width))
            p.restore()
            return
        for text, size, bold, a, y in ((title, 14, True, 255, 7), (artist, 12, False, 180, 27)):
            f.setPixelSize(size); f.setBold(bold); p.setFont(f); p.setPen(QColor(*fg, a))
            p.drawText(QRect(x, r.top() + y, w, 18), Qt.AlignmentFlag.AlignVCenter, p.fontMetrics().elidedText(text, Qt.TextElideMode.ElideRight, w))
        p.restore()

class TrackLabel(QLabel):
    """Keep full metadata for MPRIS and the tray while displaying one line."""
    def __init__(self, value, scroll=False):
        super().__init__()
        self.setTextFormat(Qt.TextFormat.PlainText)
        self.setMinimumWidth(1)
        self.scroll = scroll
        self.motion = QTimer(self, interval=33)
        self.motion.timeout.connect(self._advance)
        self.setText(value)

    def _advance(self):
        self.update()

    def setText(self, value):
        self._full = value
        self.setToolTip(value)
        self.refresh()

    def text(self):
        return self._full

    def clear(self):
        self.setText("")

    def refresh(self):
        self.line = line = " ".join(self._full.splitlines())
        self.distance = self.fontMetrics().horizontalAdvance(line) - self.contentsRect().width()
        self.start = time.monotonic()
        if self.scroll and self.distance > 0 and self.isVisible():
            self.motion.start()
        else:
            self.motion.stop()
        self.update()
        super().setText(self.fontMetrics().elidedText(
            line, Qt.TextElideMode.ElideRight, self.contentsRect().width()))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.refresh()

    def showEvent(self, event):
        super().showEvent(event)
        self.refresh()

    def hideEvent(self, event):
        self.motion.stop()
        super().hideEvent(event)

    def paintEvent(self, event):
        if not self.motion.isActive():
            return super().paintEvent(event)
        elapsed = (time.monotonic() - self.start) % (2.4 + self.distance / 36)
        offset = min(self.distance, max(0, (elapsed - 1.2) * 36))
        painter = QPainter(self)
        rect = self.contentsRect()
        painter.setClipRect(rect)
        painter.setPen(self.palette().windowText().color())
        painter.translate(-offset, 0)
        painter.drawText(rect.adjusted(0, 0, self.distance, 0),
                         Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, self.line)
        painter.end()


class BarTitle(TrackLabel):
    def text(self):
        return QLabel.text(self)


class Dial(QWidget):
    def __init__(self, win):
        super().__init__(); self.win = win; self.wheel = False; self.fill = QColor(0, 0, 0, 0)
    def place(self):
        w, h = self.win, self.width(); c = h // 2
        if self.wheel:
            scale = (self.height()-2) / 220
            x = c - (self.height()-2)//2
            for b, gx, gy, bw, bh in ((w.bmenu, 70, 8, 80, 36), (w.bp, 10, 86, 48, 48), (w.bplay, 68, 68, 84, 84), (w.bn, 162, 86, 48, 48), (w.btheme2, 70, 176, 80, 36)):
                b.setGeometry(x + round(gx*scale), round(gy*scale), round(bw*scale), round(bh*scale))
        else:
            w.bp.setGeometry(c - 98, 14, 48, 48); w.bplay.setGeometry(c - 34, 4, 68, 68); w.bn.setGeometry(c + 50, 14, 48, 48)
    def resizeEvent(self, e): self.place()
    def paintEvent(self, e):
        if not self.wheel: return
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing); p.setBrush(self.fill); p.setPen(QColor(127, 127, 127, 90))
        d = self.height()-2
        p.drawEllipse((self.width()-d)//2, 0, d, d); p.end()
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
        mid = QVBoxLayout(); mid.setSpacing(4); self.lt = BarTitle("", win.lt.scroll); self.la = QLabel()
        for l in (self.lt, self.la): l.setTextFormat(Qt.TextFormat.PlainText); l.setMinimumWidth(1); mid.addWidget(l)
        self.sl = QSlider(Qt.Orientation.Horizontal); self.sl.setRange(0, 1000); self.sl.setCursor(Qt.CursorShape.PointingHandCursor); mid.addStretch(); mid.addWidget(self.sl)
        self.times = QLabel(); mid.addWidget(self.times); mid.addStretch(); h.addLayout(mid, stretch=1)
        right = QVBoxLayout(); right.setSpacing(8)
        def row(specs, size):
            r = QHBoxLayout(); r.setSpacing(6); r.addStretch(); out = []
            for text, tip, fn in specs:
                b = win._button(text, tip, fn); b.setFixedSize(size, size); r.addWidget(b); out.append(b)
            right.addLayout(r); return out
        self.dots = row((("", tr("Minimizza"), win.showMinimized), ("", tr("Chiudi"), win.close)), 13)
        for b, c in zip(self.dots, ("#febc2e", "#ff5f57")): b.setStyleSheet(f"QPushButton{{background:{c};border:none;border-radius:6px;}}")
        self.bp, self.bplay, self.bn = row((("\u23ee", tr("Precedente"), win.prev), ("\u25b6", tr("Play / Pausa"), win.toggle), ("\u23ed", tr("Successivo"), win.next)), 46)
        self.bo, self.bs, self.br, self.bpl, self.btheme = row((("\U0001f4c2", tr("Apri file o cartella"), win.open_files), ("\U0001f500", tr("Casuale"), win.toggle_shuf), ("\U0001f501", tr("Ripeti brano"), win.toggle_rep), ("\u2630", "Playlist", win.toggle_playlist), ("\U0001f3a8", tr("Impostazioni"), win._theme_menu)), 32)
        self.vs = QSlider(Qt.Orientation.Horizontal); self.vs.setRange(0, 100); self.vs.setFixedWidth(184); right.addWidget(self.vs, alignment=Qt.AlignmentFlag.AlignRight); h.addLayout(right)
        self.sl.sliderPressed.connect(lambda: setattr(win, "_seek", True)); self.sl.sliderMoved.connect(self._move); self.sl.sliderReleased.connect(win._seek_rel)
        self.vs.valueChanged.connect(win.vs.setValue)
    def _move(self, v): self.win.sl.setValue(v); self.win._seek_to_val(v)
    def restyle(self):
        w = self.win; rgb = w._rgba; accent, on = w.th[5], w.th[6]
        c = w.colors
        self._label_keys.clear()
        self.lt.setStyleSheet(f"color:{c['title']};font-size:20px;font-weight:bold;"); self.la.setStyleSheet(f"color:{c['secondary']};font-size:13px;")
        self.times.setStyleSheet(f"color:{rgb(170)};font-size:12px;")
        self.sl.setStyleSheet(w.sl.styleSheet()); self.vs.setStyleSheet(w.vs.styleSheet())
        btn = "QPushButton{background:%s;color:%s;border:none;border-radius:%dpx;font-size:%dpx;}QPushButton:hover{background:%s;}"
        for b in (self.bo, self.bpl, self.btheme):
            b.setStyleSheet(btn % (rgb(28), c["icons"], 16, 13, rgb(60)))
        for b in (self.bp, self.bn): b.setStyleSheet(btn % (rgb(28), c["icons"], 23, 15, rgb(60)))
        self.bplay.setStyleSheet(btn % (c["play"], ink(QColor(c["play"])), 23, 17, accent))
        self.sync()
    def sync(self):
        w = self.win
        if self.isHidden(): return
        for mine, src in ((self.lt, w.lt), (self.la, w.la)):
            text = src.text()
            width = mine.contentsRect().width()
            key = (text, width, mine.logicalDpiX())
            if self._label_keys.get(mine) != key:
                if mine is self.lt:
                    mine.setText(text)
                else:
                    _set_text(mine, mine.fontMetrics().elidedText(" ".join(text.splitlines()), Qt.TextElideMode.ElideRight, width))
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


class MediaPlayer(PlaybackMixin, MprisMixin, TrayMixin, QMainWindow):
    _audio_outputs = pyqtSignal(object)
    _video_ready = pyqtSignal(object)
    _playback_event = pyqtSignal(object)
    _saved = pyqtSignal(object)

    def __init__(self):
        self._closing = False
        self._generation = 0
        self._failed_indices = set()
        self._automatic = False
        self.reset_listen()
        self._resume_target = None
        self._resume_play = False
        self._restored_idle = False
        self._file_stamp = None
        self._seek_target = None
        self._checkpoint_due = 0
        self._active_entry_id = None
        self._loading = False
        super().__init__()
        self.setWindowTitle("DrakoWave"); self.setWindowIcon(application_icon()); self.resize(460, 620); self.setMinimumSize(400, 560)
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Window)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground); self.setAcceptDrops(True)
        preferences = settings.read(SETTINGS_PATH)
        preferences["language"] = language.select(preferences.get("language"))
        self._drag = None; self._seek = False; self.library = SQLiteLibrary(Path.home() / ".config/beatframe"); self.shuf = False; self.rep = False
        self.bg1, self.bg2 = QColor(72, 58, 76), QColor(28, 32, 48); self.theme_mode = settings.theme(preferences)
        self.prefs = preferences
        self.appearance = preferences.setdefault("appearance", {})
        previous = preferences.get("theme")
        default_extended = previous in (None, "ipod_classic", "ipod_nano", "draco_default", "dark_neon", "retro_wave")
        self.expanded = preferences.get("expanded", default_extended)
        if isinstance(previous, str) and previous in LEGACY:
            settings.update(SETTINGS_PATH, dict(appearance=self.appearance, theme=self.theme_mode,
                                                expanded=self.expanded, legacy_theme=previous))
        self.extent = preferences.get("extent")
        if not (isinstance(self.extent, list) and len(self.extent) == 2
                and all(type(v) is int and 0 < v < 32768 for v in self.extent)):
            self.extent = [1190, 700]
        self._loaded = False
        online = preferences.get("online_covers") is True
        self.covers = Covers(self, ALL_EXTS, online)
        self.covers.changed.connect(self._cover_changed)
        self._last_save = None
        self._save_error = None
        self._saved.connect(self._save_finished, Qt.ConnectionType.QueuedConnection)
        self._ui()
        if QApplication.platformName() == "xcb":
            point = preferences.get("position")
            if isinstance(point, list) and len(point) == 2 and all(type(v) is int for v in point):
                from PyQt6.QtCore import QPoint
                if QApplication.screenAt(QPoint(*point)):
                    self.move(*point)
        self._video_ready.connect(self._load_prepared, Qt.ConnectionType.QueuedConnection)
        self._mpv()
        self.load_playlist()
        self.tmr = QTimer(self); self.tmr.setInterval(250); self.tmr.timeout.connect(self._prog); self.tmr.timeout.connect(self.bar.sync); self.tmr.start()
        self._init_tray()
        if getattr(self, "tray", None):
            self.tray.setVisible(preferences.get("tray", True))
        QShortcut(QKeySequence("Ctrl+L"), self).activated.connect(self.toggle_playlist)
        QShortcut(QKeySequence("Ctrl+,"), self).activated.connect(self._theme_menu)
        self.updater = None
        if preferences.get("startup_check") is True:
            QTimer.singleShot(0, lambda: self.check_updates(True))
        self._mpris_bus=QDBusConnection.sessionBus(); self._mpris_ok=bool(self._mpris_bus.isConnected() and self._mpris_bus.registerService("org.mpris.MediaPlayer2.DrakoWave")); (MprisRootAdaptor(self),MprisPlayerAdaptor(self),self._mpris_bus.registerObject("/org/mpris/MediaPlayer2",self)) if self._mpris_ok else None; self._last_mpris_state=None
        self.covers.custom = self.library.collections.artwork
        if self.library.resume and preferences.get("resume", True):
            self._play_current(restore=True, paused=not preferences.get("autoplay", False))

    def _button(self, text, tip, fn, parent=None):
        b = QPushButton(text, parent) if parent else QPushButton(text); b.setToolTip(tip); b.clicked.connect(fn); return b
    def _ui(self):
        root = QWidget(self); self.setCentralWidget(root)
        lay = QVBoxLayout(root); lay.setContentsMargins(34, 18, 34, 22); lay.setSpacing(8)
        top = QHBoxLayout(); top.setSpacing(8)
        for color, tip, fn in (("#ff5f57", tr("Chiudi"), self.close), ("#febc2e", tr("Minimizza"), self.showMinimized), ("#28c840", tr("Massimizza"), self._max)):
            b = self._button("", tip, fn); b.setFixedSize(13, 13); b.setStyleSheet(f"QPushButton{{background:{color};border:none;border-radius:6px;}}"); top.addWidget(b)
        top.addStretch(); self.brand = QLabel("DrakoWave"); top.addWidget(self.brand); top.addStretch(); top.addSpacing(55); self.titlebar = QWidget(); self.titlebar.setLayout(top); top.setContentsMargins(0,0,0,0); lay.addWidget(self.titlebar); lay.addSpacing(10)
        self.stage = QStackedWidget(); self.stage.setMinimumHeight(196)
        cw = QWidget(); cl = QHBoxLayout(cw); cl.setContentsMargins(0, 0, 0, 0); self.cov = QLabel(tr("Trascina qui\naudio o video")); self.cov.setFixedSize(COVER, COVER)
        self.cov.setAlignment(Qt.AlignmentFlag.AlignCenter); cl.addWidget(self.cov); self.stage.addWidget(cw)
        self.vw = VideoSurface()
        lay.addWidget(self.stage, stretch=1)
        self.lt = TrackLabel(tr("Nessun file"), self.prefs.get("scroll_titles", True)); self.la = TrackLabel(tr("Apri o trascina un file")); self.lb = TrackLabel("")
        for l in (self.lt, self.la, self.lb): l.setAlignment(Qt.AlignmentFlag.AlignCenter); lay.addWidget(l)
        self.sl = QSlider(Qt.Orientation.Horizontal); self.sl.setRange(0, 1000); self.sl.setCursor(Qt.CursorShape.PointingHandCursor); self.sl.installEventFilter(self); self.sl.setToolTip(tr("Avanzamento"))
        self.sl.sliderPressed.connect(lambda: setattr(self, "_seek", True)); self.sl.sliderMoved.connect(self._seek_to_val); self.sl.sliderReleased.connect(self._seek_rel); lay.addWidget(self.sl)
        times = QHBoxLayout(); self.le = QLabel("0:00"); self.lr = QLabel("-0:00"); times.addWidget(self.le); times.addStretch(); times.addWidget(self.lr); lay.addLayout(times)
        self.dial = Dial(self); lay.addSpacing(8); lay.addWidget(self.dial)
        self.bp = self._button("\u23ee", tr("Precedente"), self.prev, self.dial); self.bplay = self._button("\u25b6", tr("Play / Pausa"), self.toggle, self.dial)
        self.bn = self._button("\u23ed", tr("Successivo"), self.next, self.dial)
        self.bmenu = self._button(tr("LISTA"), "Playlist", self.toggle_playlist, self.dial); self.btheme2 = self._button("⚙", tr("Impostazioni"), self._theme_menu, self.dial)
        vr = QHBoxLayout(); vr.setContentsMargins(24, 2, 24, 2)
        self.vs = QSlider(Qt.Orientation.Horizontal); self.vs.setRange(0, 100); self.vs.setValue(80); self.vs.setToolTip("Volume: 80%"); self.vs.valueChanged.connect(self._set_vol)
        self.vol_icons = [QLabel("\U0001f508"), QLabel("\U0001f50a")]
        vr.addWidget(self.vol_icons[0]); vr.addWidget(self.vs, stretch=1); vr.addWidget(self.vol_icons[1]); lay.addLayout(vr)
        br = QHBoxLayout()
        self.bo = self._button("\U0001f4c2", tr("Apri file o cartella"), self.open_files); self.bs = self._button("\U0001f500", tr("Casuale"), self.toggle_shuf)
        self.br = self._button("\U0001f501", tr("Ripeti brano"), self.toggle_rep); self.btheme = self._button(tr("Tema"), tr("Impostazioni"), self._theme_menu)
        self.bpl = self._button("\u2630", "Playlist", self.toggle_playlist)
        for b in (self.bo, self.bs, self.br, self.bpl): b.setFixedSize(38, 38)
        self.btheme.setFixedHeight(34)
        br.addWidget(self.bo); br.addWidget(self.bs); br.addStretch(); br.addWidget(self.btheme); br.addStretch(); br.addWidget(self.br); br.addWidget(self.bpl); lay.addLayout(br)
        self.takeCentralWidget(); box = QWidget(self); h = QHBoxLayout(box); h.setContentsMargins(0, 0, 0, 0); h.setSpacing(0)
        self.pl_panel = PlaylistPanel(self, box, TrackDelegate, ALL_EXTS); self.pl_panel.setFixedWidth(PL_WIDTH); h.addWidget(self.pl_panel); h.addWidget(root, stretch=1)
        self.root_view = root; self.bar = BarView(self); self.bar.hide(); self.box = box
        self.bar.vs.setValue(self.vs.value()); self.bar.sl.installEventFilter(self); self.vs.valueChanged.connect(self.bar.vs.setValue)
        frame = QWidget()
        outer = QVBoxLayout(frame)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        outer.addWidget(box, 1)
        outer.addWidget(self.bar)
        self.bpl.setText(tr("LISTA"))
        self.bar.bpl.setText(tr("LISTA"))
        self.bpl.setFixedWidth(58)
        self.bar.bpl.setFixedWidth(54)
        self.bar.btheme.setText("⚙")
        self.setCentralWidget(frame)
        from diagnostics import Diagnostics
        self.diagnostics = Diagnostics(self)
        QShortcut(QKeySequence("Ctrl+I"), self).activated.connect(self.diagnostics.show)
        self.video = VideoWindow(self, fmt)
        self.bar.sl.setToolTip(self.sl.toolTip())
        self.bar.vs.setToolTip(self.vs.toolTip())
        self.video.seek.setToolTip(self.sl.toolTip())
        self.video.volume.setToolTip(self.vs.toolTip())
        self.navigation = Navigation(self, h)
        self._apply_theme()
    def _rgba(self, alpha):
        r, g, b = self.th[3]; return f"rgba({r},{g},{b},{alpha})"
    def _theme_menu(self, *, section=None):
        from preferences import Preferences
        dialog = Preferences(self, SETTINGS_PATH)
        if section:
            for i in range(dialog.sections.count()):
                if dialog.sections.item(i).data(Qt.ItemDataRole.UserRole) == section:
                    dialog.sections.setCurrentRow(i)
        dialog.exec()
        dialog.deleteLater()

    def check_updates(self, silent):
        from updates import UpdateDialog
        if self.updater is None:
            self.updater = UpdateDialog(self)
        self.updater.check(settings.read(SETTINGS_PATH).get("beta_channel") is True, silent)

    def _online_covers(self, enabled):
        save_setting("online_covers", enabled)
        self.covers.enable(enabled)
        self.navigation.catalogs["Musica"].list.viewport().update()
        self.pl_panel.list.viewport().update()

    def _cover_changed(self, path):
        if self._closing:
            return
        if hasattr(self.pl_panel, "tracks"):
            self.pl_panel.tracks.update_track(path, self.covers.tracks.get(path))
        if path != self.covers.current:
            return
        track = self.covers.get(path)
        self.lt.setText(track.title if track else Path(path).stem)
        self._missing_artist = not track or track.artist is UNKNOWN
        self.la.setText(tr(UNKNOWN) if self._missing_artist else track.artist)
        self.lb.setText(track.album if track else "")
        pix = artwork(self.covers, path, track)
        self.publish_art(pix)
        if pix:
            self.cov.setPixmap(round_pix(pix, COVER, 18))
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

    def _style_toggle(self, button, bar_button, active):
        rgb = self._rgba
        bar_button.setToolTip(button.toolTip())
        colors = self.th[5:] if active else (rgb(28), self.colors["icons"])
        style = "QPushButton{background:%s;color:%s;border:none;border-radius:%dpx;font-size:%dpx;%s}QPushButton:hover{background:%s;}"
        button.setStyleSheet(style % (*colors, 19, 14, "font-weight:bold;", rgb(60)))
        bar_button.setStyleSheet(style % (*colors, 16, 13, "", rgb(60)))

    def _apply_theme(self):
        self.th = palette(self.theme_mode, self.appearance.get(self.theme_mode)); name, skin, bg, fg, screen, accent, on = self.th
        wheel = skin == "ghiera"; rgb = self._rgba
        self.colors = colors(self.th, self.appearance.get(self.theme_mode))
        c = self.colors
        shell = QColor(*bg[:3]).name()
        self.setStyleSheet(f"""
            QMenu, QComboBox QAbstractItemView {{
                background:{shell};color:{rgb(255)};border:1px solid {rgb(72)};
                selection-background-color:{accent};selection-color:{on}
            }}
            QMenu::item {{padding:6px 20px}}
            QMenu::item:selected {{background:{accent};color:{on}}}
            QMenu::item:disabled {{color:{rgb(135)}}}
        """)
        self.brand.setStyleSheet(f"color:{rgb(170)};font-size:13px;font-weight:bold;")
        self.lt.setStyleSheet(f"color:{c['title']};font-size:19px;font-weight:bold;")
        self.la.setStyleSheet(f"color:{c['secondary']};font-size:13px;")
        for l in (self.lb, self.le, self.lr): l.setStyleSheet(f"color:{rgb(170)};font-size:12px;")
        for l in self.vol_icons: l.setStyleSheet(f"color:{rgb(200)};")
        groove = "QSlider::groove:horizontal{height:6px;background:%s;border-radius:3px;}QSlider::sub-page:horizontal{background:%s;border-radius:3px;}" % (rgb(50), accent)
        self.sl.setStyleSheet(groove.replace(accent, c["progress"]) + "QSlider::handle:horizontal{width:12px;height:12px;margin:-3px 0;border-radius:6px;background:%s;}" % rgb(255))
        self.vs.setStyleSheet(groove.replace(accent, c["volume"]) + "QSlider::handle:horizontal{width:0px;}")
        btn = "QPushButton{background:%s;color:%s;border:none;border-radius:%dpx;font-size:%dpx;font-weight:bold;}QPushButton:hover{background:%s;}"
        self._style_toggle(self.bs, self.bar.bs, self.shuf)
        self._style_toggle(self.br, self.bar.br, self.rep)
        for b in (self.bo, self.bpl):
            b.setStyleSheet(btn % (rgb(28), c["icons"], 19, 14, rgb(60)))
        self.btheme.setStyleSheet(btn % (rgb(28), c["icons"], 17, 12, rgb(60)) + "QPushButton{padding:0 16px;}")
        flat = btn % ("transparent", c["icons"], 18, 16, rgb(35))
        for b in (self.bp, self.bn): b.setStyleSheet(flat)
        for b in (self.bmenu, self.btheme2): b.setStyleSheet(btn % ("transparent", c["icons"], 18, 12, rgb(35)))
        nano = self.theme_mode == "ipod_nano"
        self.bplay.setStyleSheet(btn % (c["play"], ink(QColor(c["play"])), 34 if nano else 42 if wheel else 34, 22, accent))
        self.dial.wheel = wheel
        self.dial.fill = QColor(c["wheel"])
        self.dial.setFixedHeight(182 if nano else 222 if wheel else 76)
        self.dial.place()
        self.dial.update()
        for w in (self.bmenu, self.btheme2): w.setVisible(wheel)
        for w in (self.bpl, self.btheme): w.setVisible(not wheel)
        self.btheme.setText("⚙" if self.expanded else tr("Impostazioni"))
        self.lb.setVisible(not wheel)
        self._style_cover(); self.pl_panel.restyle()
        self.root_view.setVisible(skin != "barra"); self.bar.setVisible(skin == "barra"); self.bar.restyle()
        self.box.setVisible(self.expanded or skin != "barra")
        self.navigation.apply()
        self.video.restyle()
        layout_key = self.theme_mode, self.expanded
        if layout_key != getattr(self, "_layout_key", None):
            self._layout_key = layout_key
            self._fit()
        self.update()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "navigation"):
            self.navigation.resize()

    def _fit(self):
        for label in (self.lt, self.la, self.lb):
            label.refresh()
        # Include the extended navigation and the actual styled row heights.
        self.ensurePolished()
        minimum = self.root_view.minimumSizeHint().height()
        if self.theme_mode == "barra":
            minimum = self.bar.minimumSizeHint().height()
        if self.expanded:
            margins = self.centralWidget().layout().contentsMargins()
            minimum += margins.top() + margins.bottom()
            minimum += self.titlebar.sizeHint().height() + self.navigation.rail.sizeHint().height()
        if self.expanded:
            self.setMinimumSize(742, max(minimum, 740 if self.dial.wheel else 630))
            if not self.isMaximized():
                self.resize(*self.extent)
            self.navigation.resize()
        else:
            if self.isMaximized():
                self.showNormal()
            size = {"barra": (820, 180), "ipod_classic": (340, 752),
                    "ipod_nano": (252, 688), "vetro": (420, 620)}[self.theme_mode]
            self.setMinimumSize(size[0], max(minimum, size[1]))
            self.resize(*size)

    def _on_theme_changed(self, mode):
        self.theme_mode = mode; save_setting("theme", mode); self._apply_theme()

    def paintEvent(self, e):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing); p.setPen(Qt.PenStyle.NoPen)
        wheel = self.th[1] == "ghiera"; rad = 0 if self.isMaximized() else 20 if self.navigation.enabled else (40 if wheel else 26)
        # Replace dirty backing pixels, including the area outside the shell.
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Source)
        p.fillRect(e.rect(), Qt.GlobalColor.transparent)
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
        p.setBrush(surface(self)); p.drawRoundedRect(0, 0, self.width(), self.height(), rad, rad)
        custom = self.appearance.get(self.theme_mode)
        panel = isinstance(custom, dict) and "panel" in custom
        if panel and self.bar.isVisible():
            rect = self.bar.rect()
            rect.moveTopLeft(self.bar.mapTo(self, rect.topLeft()))
            p.setBrush(QColor(self.colors["panel"]))
            p.drawRoundedRect(rect.adjusted(10, 10, -10, -10), 18, 18)
        if (wheel or panel) and not self.root_view.isHidden():
            top = self.stage.mapTo(self, self.stage.rect().topLeft()).y() - 8
            bottom = self.le.mapTo(self, self.le.rect().bottomLeft()).y() + 10
            left = self.stage.mapTo(self, self.stage.rect().topLeft()).x() - 14
            p.setBrush(QColor(self.colors["panel"])); p.drawRoundedRect(left, top, self.stage.width() + 28, bottom - top, 18, 18)
        if self.expanded:
            if panel:
                p.setBrush(QColor(self.colors["panel"]))
                for pane in (self.navigation.shelf, self.pl_panel):
                    if pane.isVisible():
                        rect = pane.rect()
                        rect.moveTopLeft(pane.mapTo(self, rect.topLeft()))
                        p.drawRoundedRect(rect.adjusted(4, 4, -4, -4), 12, 12)
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QColor(self.th[5]))
            p.drawRoundedRect(self.rect().adjusted(1, 1, -2, -2), rad, rad)
            for widget in (self.navigation.shelf, self.pl_panel):
                if not widget.isHidden():
                    p.fillRect(widget.mapTo(self, widget.rect().topRight()).x(), 42, 1, self.height()-58, QColor(*self.th[3], 40))
        p.end()
    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton and not self.isMaximized(): self.windowHandle().startSystemMove()
    def _max(self): self.showNormal() if self.isMaximized() else self.showMaximized()
    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls() and e.possibleActions() & Qt.DropAction.CopyAction:
            e.setDropAction(Qt.DropAction.CopyAction)
            e.accept()
    def dropEvent(self, e):
        files = [str(Path(u.toLocalFile())) for u in e.mimeData().urls() if Path(u.toLocalFile()).suffix.lower() in ALL_EXTS]
        if files and e.possibleActions() & Qt.DropAction.CopyAction:
            e.setDropAction(Qt.DropAction.CopyAction)
            e.accept()
            self._append_tracks(files)

    def add_tracks(self):
        patterns = " ".join("*" + ext for ext in sorted(ALL_EXTS))
        files, _ = QFileDialog.getOpenFileNames(self, tr("Aggiungi brani"), str(Path.home()),
                                                f"{tr('Audio e video (')}{patterns})")
        if files:
            self.library.append(files)
            self.playlist_changed()

    def confirm_replace(self, pairs):
        if not self.queue.modified or not self.queue.visible:
            return True
        dialog = QMessageBox(self)
        dialog.setWindowTitle(tr("Riproduzione modificata"))
        dialog.setText(f"{tr('Sostituire i ')}{len(self.queue.visible)}{tr(' brani in riproduzione?')}")
        replace = dialog.addButton(tr("Sostituisci"), QMessageBox.ButtonRole.AcceptRole)
        append = dialog.addButton(tr("Aggiungi in fondo"), QMessageBox.ButtonRole.ActionRole)
        dialog.addButton(QMessageBox.StandardButton.Cancel)
        dialog.exec()
        if dialog.clickedButton() is append:
            self.pl_panel.enqueue(pairs)
        return dialog.clickedButton() is replace

    def _append_tracks(self, files):
        if files and self.confirm_replace([("", path) for path in files]):
            first = len(self.playlist)
            self.library.append(files)
            self.play_i(first)

    def open_files(self):
        start=str(Path.home()/"Musica") if (Path.home()/"Musica").exists() else str(Path.home())
        d=QFileDialog(self,"DrakoWave",start); d.setOption(QFileDialog.Option.DontUseNativeDialog,True); d.setFileMode(QFileDialog.FileMode.Directory); d.setOption(QFileDialog.Option.ShowDirsOnly,False)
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
        if not (automatic and self.rep):
            self.reset_listen()
            self._counted = restore and self.library.collections.last_item == self.queue.current.id
        self._file_stamp = self._stamp(path)
        point = self.library.resume if restore else None
        if paused:
            if not self._file_stamp:
                # Removable drive or unavailable file. Keep the point for a later retry.
                self.lt.setText(Path(path).name)
                self.la.setText(tr("File non disponibile"))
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
        self.covers.current = path
        self._cover_changed(path)
        args = (self._generation, path, paused, source, restore, point)
        if self._file_stamp and Path(path).suffix.lower() in VIDEO_EXTS:
            from PyQt6.QtCore import QThreadPool
            from media_kind import inspect_file
            from output_policy import video_options
            self._loading = True
            self.p.command("stop")

            def prepare():
                options = video_options(inspect_file(path))
                try:
                    self._video_ready.emit((*args, options))
                except RuntimeError:
                    pass

            QThreadPool.globalInstance().start(prepare)
        else:
            self._load_prepared((*args, ""))

    def _load_prepared(self, prepared):
        generation, path, paused, source, restore, point, options = prepared
        if self._closing or generation != self._generation:
            return
        try:
            if self.library.external_root:
                options = ",".join(filter(None, (options, "access-references=no,autoload-files=no")))
            self._start_after_show = bool(options and not paused and self._resume_target is None)
            if paused or self._resume_target is not None or self._start_after_show:
                self.p.pause = True
            # MPV.play() discards the loadfile result, including the entry ID.
            result = self.p.command("loadfile", path.encode(mpv.fs_enc), "replace", *load_options(self._commands, options))
            entry_id = result.get("playlist_entry_id") if isinstance(result, dict) else None
            if type(entry_id) is not int or entry_id <= 0:
                raise ValueError(tr("playlist_entry_id mancante o non valido"))
            self._active_entry_id = entry_id
            self._loading = True
            if not paused and self._resume_target is None and not self._start_after_show:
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
        if source == self.library.active or self.pl_panel.view == "queue":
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
            self._play_current(restore=self.prefs.get("resume", True))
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
        elif not self.queue.current:
            self.stop_playback()

    def stop_playback(self):
        if self.queue.detached:
            self.queue.step(1)
        self.library.resume = None
        self.library.end_preview()
        self._invalidate_playback()
        self.p.command("stop")
        self.covers.current = None
        self.lt.setText("DrakoWave")
        self.la.clear()
        self.lb.clear()
        self.cov.setText("♪")
        self._style_cover()
        self.sl.setValue(0)
        self.le.setText("0:00")
        self.lr.setText("-0:00")
        self.bplay.setText("▶")
        self.bar.sync()
        self._refresh_playlist()
        self._sync_mpris()
        self._autosave()

    def prev(self):
        self._advance(-1)

    def next(self):
        self._advance(1)

    def _set_vol(self, v):
        self.p.volume = v
        self.vs.setToolTip(f"Volume — {v}%")
        self.bar.vs.setToolTip(self.vs.toolTip())
        self.video.volume.setToolTip(self.vs.toolTip())
    def toggle_shuf(self):
        self.shuf = not self.shuf
        self.queue.reset_shuffle()
        self.bs.setToolTip(tr("Casuale (attivo)") if self.shuf else tr("Casuale (off)"))
        self._style_toggle(self.bs, self.bar.bs, self.shuf)

    def remember_extent(self):
        if self.expanded and not self.isMaximized() and not self.isMinimized():
            self.extent = [self.width(), self.height()]
            save_setting("extent", self.extent)

    def toggle_playlist(self):
        self.remember_extent()
        self.expanded = not self.expanded
        save_setting("expanded", self.expanded)
        self._apply_theme()
        if self.expanded:
            self.navigation.catalogs.get(self.navigation.active, self.pl_panel).list.setFocus()
        else:
            self.covers.scrolled()

    def _refresh_playlist(self):
        if not self.pl_panel.isHidden():
            self.pl_panel.refresh()
        elif self.navigation.active == "Home":
            self.navigation.sync()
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
        self.covers.custom = self.library.collections.artwork
        # Navigation and edits never take ownership of the current mpv load.
        self.pl_panel.refresh_selector()
        self._refresh_playlist()
        self._sync_mpris()
        self._autosave()

    def _autosave(self):
        try:
            self.pl_panel.save.setText(tr("Salvataggio…"))
            self._last_save = self.library.save_async()
            self._last_save.add_done_callback(self._saved.emit)
        except (OSError, ValueError) as exc:
            self._last_save = None
            self._report_save_error(exc)

    def _report_save_error(self, error):
        self.pl_panel.save.setText(tr("Riprova"))
        if self._save_error != str(error):
            self._save_error = str(error)
            QMessageBox.warning(self, tr("Playlist non salvate"), str(error))

    @pyqtSlot(object)
    def _save_finished(self, future):
        if self._closing or future is not self._last_save:
            return
        if future.exception():
            self._report_save_error(future.exception())
        else:
            self._save_error = None
            self.pl_panel.save.setText(tr("Salvata ✓"))

    def save_playlist(self):
        try:
            self._last_save = None
            self.library.save()
            self._save_error = None
        except (OSError, ValueError) as exc:
            self._save_error = str(exc)
            QMessageBox.warning(self, tr("Playlist non salvate"), str(exc))
            return False
        return True

    def load_playlist(self):
        try:
            self.library.load()
            if self.library.source_changed:
                QMessageBox.warning(self, tr("Archivio JSON cambiato"),
                    tr("I JSON originali sono cambiati dopo la migrazione. Uso SQLite senza sovrascriverli."))
        except (OSError, ValueError) as exc:
            QMessageBox.warning(self, tr("Errore archivio playlist"),
                                tr("Modifiche non salvate. Puoi esportare la playlist in JSON.\n") + str(exc))
        self.pl_panel.refresh_selector()
        self._refresh_playlist()

    def toggle_rep(self):
        self.rep = not self.rep
        self.p.loop_file = "inf" if self.rep and not self._playing_video else "no"
        self.br.setToolTip(tr("Ripeti brano (attivo)") if self.rep else tr("Ripeti brano (off)"))
        self._style_toggle(self.br, self.bar.br, self.rep)
    def _seek_to_val(self, val):
        self._last_sample = None
        dur = self.p.duration
        if dur:
            target = (val / 1000.0) * dur
            try:
                self.p.seek(target, reference="absolute", precision="exact")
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
    def reset_listen(self):
        self._listened = 0
        self._last_sample = None
        self._counted = False
        self._short_track = False

    def record_listen(self, pos=None, eof=False):
        if self.library.saved_session or not self.library.collections.enabled or self._counted or not self.queue.current:
            return
        if not eof:
            if pos is None or self._seek or not self.playing or self.p.seeking or self.p.paused_for_cache:
                self._last_sample = None
                return
            now = time.monotonic()
            if self._last_sample:
                wall, previous = self._last_sample
                delta = pos - previous
                if 0 < delta <= now - wall + 0.2:
                    self._listened += min(delta, now - wall)
            self._last_sample = now, pos
        if self._listened < 5 and not (eof and self._short_track):
            return
        self._counted = True
        self.library.collections = self.library.collections.listen(self.queue.current)
        self._autosave()
        if self.pl_panel.view == "history":
            self._refresh_playlist()

    def _prog(self):
        if self._closing or self._seek: return
        if not self._loaded and not self.video.isVisible():
            self._sync_mpris()
            if not getattr(self, "tray", None):
                return
        self._checkpoint()
        try: pos, dur = (self.p.time_pos, self.p.duration) if self._loaded else (None, None)
        except Exception: pos, dur = None, None
        self.video.sync(pos, dur)
        self.record_listen(pos)
        if pos is not None and dur:
            progress = int((pos / dur) * 1000)
            if self.sl.value() != progress:
                self.sl.setValue(progress)
            _set_text(self.le, fmt(pos))
            _set_text(self.lr, "-" + fmt(dur - pos))
        if getattr(self, "tray", None):
            title = self.lt.text().strip()
            tip = f"DrakoWave — {title}" if title else "DrakoWave"
            if self.tray.toolTip() != tip:
                self.tray.setToolTip(tip)

        self._sync_mpris()

    def closeEvent(self, e):
        self._checkpoint(final=True)
        try:
            self.library.flush()
            if self._last_save is None and self._save_error:
                raise ValueError(self._save_error)
        except (OSError, ValueError) as exc:
            buttons = QMessageBox.StandardButton
            answer = QMessageBox.warning(self, tr("Playlist non salvate"),
                str(exc) + tr("\nChiudere perdendo le modifiche non salvate?"),
                buttons.Discard | buttons.Cancel, buttons.Cancel)
            if answer != buttons.Discard:
                e.ignore()
                return
        self.remember_extent()
        self.video.hide()
        if QApplication.platformName() == "xcb" and not self.isMaximized():
            save_setting("position", [self.x(), self.y()])
        for catalog in self.navigation.catalogs.values():
            catalog.token.set()
        self._closing = True
        self.diagnostics.hide()
        self.pl_panel.tracks.cancel.set()
        if self.pl_panel.scan:
            self.pl_panel.scan.set()
        self.library.close()
        self.covers.enable(False)
        for timer in self.findChildren(QTimer):
            timer.stop()
        self._invalidate_playback()
        if getattr(self, "tray", None): self.tray.hide()
        self.vw.release()
        if hasattr(self, "_art_dir"):
            self._art_dir.cleanup()
        self.p.terminate()
        self.navigation.catalogs["Dispositivi"].phones.close()
        super().closeEvent(e)


def configure_graphics():
    # video.winId() must not promote the shell's central widget to an
    # opaque native sibling. Both attributes precede QApplication.
    QApplication.setAttribute(Qt.ApplicationAttribute.AA_DontCreateNativeWidgetSiblings)
    QApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)


if __name__ == "__main__":
    configure_graphics()
    app = QApplication(sys.argv); app.setDesktopFileName("drakowave"); app.setWindowIcon(application_icon()); w = MediaPlayer(); w.show(); sys.exit(app.exec())
