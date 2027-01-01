"""Dedicated controls around the single persistent libmpv output."""
from language import tr
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QShortcut, QKeySequence, QColor
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel,
                             QComboBox, QSlider, QPushButton, QGraphicsOpacityEffect, QApplication, QSizePolicy)
import mpv
import settings
from pathlib import Path
from PyQt6.QtCore import QByteArray
from PyQt6.QtCore import QTimer, pyqtSignal, QEvent, QPropertyAnimation
from PyQt6.QtOpenGLWidgets import QOpenGLWidget


class VideoSurface(QOpenGLWidget):
    frame = pyqtSignal()
    renderer = None
    engine = None

    def __init__(self):
        super().__init__()
        self.setMouseTracking(True)
        self.frame.connect(self.update, Qt.ConnectionType.QueuedConnection)

    def initializeGL(self):
        if self.engine is None:
            return
        context = self.context()
        # Read GL_RENDERER while Qt has made the selected system context current.
        import ctypes
        address = context.getProcAddress(b"glGetString")
        self.gl_renderer = ""
        if address:
            get_string = ctypes.CFUNCTYPE(ctypes.c_char_p, ctypes.c_uint)(int(address))
            self.gl_renderer = (get_string(0x1F01) or b"").decode(errors="replace")
        self.proc = mpv.MpvGlGetProcAddressFn(
            lambda _, name: int(context.getProcAddress(name) or 0))
        self.renderer = mpv.MpvRenderContext(
            self.engine, "opengl", opengl_init_params={"get_proc_address": self.proc})
        self.renderer.update_cb = self.frame.emit
        context.aboutToBeDestroyed.connect(self.release)

    def paintGL(self):
        if self.renderer:
            ratio = self.devicePixelRatioF()
            self.renderer.render(flip_y=True, opengl_fbo=dict(
                fbo=self.defaultFramebufferObject(), w=round(self.width()*ratio),
                h=round(self.height()*ratio)))

    def release(self):
        if self.renderer:
            self.makeCurrent()
            self.renderer.update_cb = None
            self.renderer.free()
            self.renderer = None
            self.doneCurrent()

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.window().full()

    def mousePressEvent(self, event):
        window = self.window()
        if event.button() == Qt.MouseButton.LeftButton and not window.isFullScreen():
            edges = self.edges(event.position())
            if edges:
                window.windowHandle().startSystemResize(edges)
            else:
                self.origin = event.position()

    def edges(self, pos):
        edges = Qt.Edge(0)
        if pos.x() < 7:
            edges |= Qt.Edge.LeftEdge
        elif pos.x() > self.width() - 7:
            edges |= Qt.Edge.RightEdge
        if pos.y() < 7:
            edges |= Qt.Edge.TopEdge
        elif pos.y() > self.height() - 7:
            edges |= Qt.Edge.BottomEdge
        return edges

    def mouseMoveEvent(self, event):
        window = self.window()
        window.reveal()
        if window.isFullScreen():
            return
        edges = self.edges(event.position())
        shape = Qt.CursorShape
        edge = Qt.Edge
        if edges in (edge.TopEdge | edge.LeftEdge, edge.BottomEdge | edge.RightEdge):
            self.setCursor(shape.SizeFDiagCursor)
        elif edges in (edge.TopEdge | edge.RightEdge, edge.BottomEdge | edge.LeftEdge):
            self.setCursor(shape.SizeBDiagCursor)
        elif edges & (edge.TopEdge | edge.BottomEdge):
            self.setCursor(shape.SizeVerCursor)
        elif edges:
            self.setCursor(shape.SizeHorCursor)
        if event.buttons() & Qt.MouseButton.LeftButton and getattr(self, "origin", None) is not None:
            if (event.position() - self.origin).manhattanLength() >= QApplication.startDragDistance():
                self.origin = None
                window.windowHandle().startSystemMove()


class VideoWindow(QWidget):
    def __init__(self, win, fmt):
        super().__init__(win, Qt.WindowType.Window | Qt.WindowType.FramelessWindowHint)
        self.win, self.fmt = win, fmt
        self.setMinimumSize(480, 270)
        self.resize(960, 540)
        self.settings_path = Path.home() / ".config/beatframe/settings.json"
        saved = win.prefs.get("video_geometry")
        if isinstance(saved, str) and len(saved) < 1024:
            self.restoreGeometry(QByteArray.fromBase64(saved.encode()))
        # Keep the GL surface independent of the overlay's visibility and size.
        win.vw.setParent(self)
        self.controls = QWidget(self, objectName="transport")
        self.controls.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        layout = QVBoxLayout(self.controls)
        layout.setContentsMargins(16, 10, 16, 12)
        layout.setSpacing(6)
        self.seek = QSlider(Qt.Orientation.Horizontal)
        self.seek.setRange(0, 1000)
        self.seek.setAccessibleName(tr("Posizione"))
        self.seek.sliderReleased.connect(lambda: win._seek_to_val(self.seek.value()))
        layout.addWidget(self.seek)
        self.transport = QHBoxLayout()
        self.tracks = QHBoxLayout()
        layout.addLayout(self.transport)
        layout.addLayout(self.tracks)
        self.play = win._button("▶", tr("Play / Pausa"), win.toggle)
        self.play.setObjectName("play")
        self.time = QLabel()
        self.audio, self.subs, self.chapters = QComboBox(), QComboBox(), QComboBox()
        self.boxes = (self.audio, self.subs, self.chapters)
        self.chapters.setToolTip(tr("Capitoli"))
        self.chapters.activated.connect(lambda i: setattr(win.p, "chapter", i))
        for box, prop, name in ((self.audio, "aid", "Audio"), (self.subs, "sid", tr("Sottotitoli"))):
            box.setAccessibleName(name)
            box.setToolTip(name)
            box.activated.connect(lambda _, b=box, p=prop: self.select(b, p))
        for box in self.boxes:
            box.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
            box.setMinimumWidth(75)
            self.tracks.addWidget(box, 1)
        self.volume = QSlider(Qt.Orientation.Horizontal)
        self.volume.setAccessibleName("Volume")
        self.volume.setRange(0, 100)
        self.volume.setValue(win.vs.value())
        self.volume.setMaximumWidth(110)
        self.volume.valueChanged.connect(win.vs.setValue)
        win.vs.valueChanged.connect(self.volume.setValue)
        self.buttons = (self.play, win._button("ⓘ", tr("Diagnostica"), win.diagnostics.show),
                        win._button("⛶", tr("Schermo intero (F)"), self.full),
                        win._button("×", tr("Chiudi video"), self.close))
        for button in self.buttons:
            button.setFixedSize(34, 34)
        for widget in (self.play, self.time, QLabel("Vol"), self.volume, *self.buttons[1:]):
            self.transport.addWidget(widget)
        self.transport.insertStretch(2, 1)
        self.wide = False
        self.idle = QTimer(self, singleShot=True, interval=3000)
        self.idle.setTimerType(Qt.TimerType.PreciseTimer)
        self.idle.timeout.connect(self.conceal)
        self.effect = QGraphicsOpacityEffect(self.controls)
        self.controls.setGraphicsEffect(self.effect)
        self.effect.setOpacity(1.)
        self.fade = QPropertyAnimation(self.effect, b"opacity", self)
        self.fade.setDuration(150)
        self.fade.finished.connect(self.finish_fade)
        for widget in (self.controls, *self.controls.findChildren(QWidget)):
            widget.setMouseTracking(True)
            widget.installEventFilter(self)
        for key, fn in (("F", self.full), ("Esc", self.exit_full), ("Space", win.toggle)):
            QShortcut(QKeySequence(key), self).activated.connect(fn)

    def resizeEvent(self, event):
        self.win.vw.setGeometry(self.rect())
        self.place_controls()
        super().resizeEvent(event)

    def place_controls(self):
        width = min(1120, self.width() - 32)
        wide = width >= 820
        if wide != self.wide:
            self.wide = wide
            for box in self.boxes:
                if wide:
                    self.transport.insertWidget(self.transport.indexOf(self.volume) - 1, box, 2)
                else:
                    self.tracks.addWidget(box, 1)
        height = self.controls.sizeHint().height()
        self.controls.setGeometry((self.width()-width)//2, self.height()-height-18, width, height)
        if self.isVisible() and self.controls.isVisible():
            self.position_subtitles()

    def position_subtitles(self):
        # Reserve space for ordinary text subtitles without resizing the video.
        position = max(40, round(100 * self.controls.y() / self.height()))
        if self.subs.count() > 1 and self.win.p.sub_pos != position:
            self.win.p.sub_pos = position

    def remember(self):
        if not self.isFullScreen() and not self.isMinimized():
            settings.save(self.settings_path, "video_geometry", bytes(self.saveGeometry().toBase64()).decode())

    def hideEvent(self, event):
        self.remember()
        self.idle.stop()
        self.fade.stop()
        if not self.win._closing and hasattr(self.win, "p"):
            self.win.p.sub_pos = 100
            if self.isFullScreen():
                self.win.p.video_aspect_override = self.win.prefs.get("video_aspect_override", "-1")
        super().hideEvent(event)

    def eventFilter(self, obj, event):
        if event.type() in (QEvent.Type.MouseMove, QEvent.Type.MouseButtonPress,
                            QEvent.Type.MouseButtonRelease, QEvent.Type.Wheel, QEvent.Type.KeyPress):
            self.reveal()
        return super().eventFilter(obj, event)

    def select(self, box, prop):
        value = box.currentData()
        setattr(self.win.p, prop, value)
        if prop == "sid" and value != "no":
            self.win.p.sub_visibility = True
        self.reveal()

    def restyle(self):
        w = self.win
        r, g, b, alpha = w.th[2]
        accent, on = w.th[5:]
        radius = {"vetro": 20, "ipod_classic": 26, "ipod_nano": 18, "barra": 12}[w.theme_mode]
        self.controls.setStyleSheet(f"""
            #transport {{background:rgba({r},{g},{b},{alpha});border:1px solid {w._rgba(45)};border-radius:{radius}px}}
            QLabel, QPushButton, QComboBox {{color:{w._rgba(255)};font-size:13px}}
            QPushButton, QComboBox {{background:{w._rgba(26)};border:none;border-radius:10px;padding:7px}}
            QPushButton {{font-size:18px}}
            QPushButton#play, QPushButton:hover, QComboBox:hover {{background:{accent};color:{on}}}
            QPushButton#play {{border-radius:17px;font-size:15px}}
            QComboBox QAbstractItemView {{background:{QColor(r,g,b).name()};color:{w._rgba(255)};
                selection-background-color:{accent};selection-color:{on};border:1px solid {accent}}}
        """)
        for slider in (self.seek, self.volume):
            slider.setStyleSheet((w.sl if slider is self.seek else w.vs).styleSheet())
        self.place_controls()

    def interacting(self):
        return (self.seek.isSliderDown() or self.volume.isSliderDown()
                or any(button.isDown() for button in self.buttons)
                or any(box.view().isVisible() for box in self.boxes)
                or self.controls.underMouse() and bool(QApplication.mouseButtons()))

    def animate(self, target):
        self.fade.stop()
        self.fade.setStartValue(self.effect.opacity())
        self.fade.setEndValue(target)
        self.fade.start()

    def conceal(self):
        if self.interacting():
            self.idle.start()
        else:
            self.animate(0.)

    def finish_fade(self):
        if self.effect.opacity() == 0:
            if self.interacting():
                self.reveal()
                return
            self.controls.hide()
            self.win.p.sub_pos = 100
            self.win.vw.setCursor(Qt.CursorShape.BlankCursor)

    def reveal(self):
        self.win.vw.unsetCursor()
        if self.controls.isHidden():
            self.controls.show()
            self.place_controls()
        fading_out = self.fade.endValue() == 0
        stopped = self.fade.state() == self.fade.State.Stopped
        if fading_out or (stopped and self.effect.opacity() < 1):
            self.animate(1.)
        self.idle.start()

    def full(self):
        if self.isFullScreen():
            self.exit_full()
            return
        self.remember()
        self.previous_state = self.windowState()
        self.win.p.video_aspect_override = "-1"
        self.showFullScreen()
        self.reveal()

    def exit_full(self):
        if self.isFullScreen():
            self.setWindowState(self.previous_state)
            self.win.p.video_aspect_override = self.win.prefs.get("video_aspect_override", "-1")
            self.reveal()

    def loaded(self):
        tracks = self.win.p.track_list
        if not isinstance(tracks, list) or not any(
                t["type"] == "video" and not t.get("albumart") and not t.get("image")
                for t in tracks):
            self.hide()
            self.win.p.loop_file = "inf" if self.win.rep else "no"
            return
        self.win._playing_video = True
        self.win.p.loop_file = "no"
        for box, kind in ((self.audio, "audio"), (self.subs, "sub")):
            box.clear()
            box.addItem(tr("Audio automatico") if kind == "audio" else tr("Senza sottotitoli"),
                        "auto" if kind == "audio" else "no")
            for t in tracks:
                if t["type"] == kind:
                    box.addItem(f'{t["id"]} · {t.get("lang", "")} {t.get("title", kind)}', t["id"])
                    if t.get("selected"):
                        box.setCurrentIndex(box.count()-1)
        self.chapters.clear()
        for i, chapter in enumerate(self.win.p.chapter_list or []):
            self.chapters.addItem(chapter.get("title") or tr("Capitolo ") + str(i+1), not chapter.get("title"))
        self.chapters.setVisible(self.chapters.count() > 0)
        self.setWindowTitle("DrakoWave · " + self.win.lt.text())
        if self.isFullScreen():
            self.win.p.video_aspect_override = "-1"
        self.show()
        self.place_controls()
        self.reveal()

    def sync(self, pos, duration):
        if self.isVisible():
            if self.chapters.count() and not self.chapters.view().isVisible():
                self.chapters.setCurrentIndex(int(self.win.p.chapter or 0))
            self.play.setText(self.win.bplay.text())
            self.time.setText(f"{self.fmt(pos)} / {self.fmt(duration)}")
            if not self.seek.isSliderDown():
                self.seek.setValue(self.win.sl.value())

    def closeEvent(self, event):
        if not self.win._closing:
            self.win.stop_playback()
        super().closeEvent(event)
