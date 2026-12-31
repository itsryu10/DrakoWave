"""Dedicated controls around the single persistent libmpv output."""
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QShortcut, QKeySequence, QColor
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel,
                             QComboBox, QSlider, QPushButton)
import mpv
from PyQt6.QtCore import QTimer, pyqtSignal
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

    def mouseMoveEvent(self, event):
        self.window().reveal()




class VideoWindow(QWidget):
    def __init__(self, win, fmt):
        super().__init__(win, Qt.WindowType.Window)
        self.win, self.fmt = win, fmt
        self.resize(960, 600)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        win.vw.setStyleSheet("background:black")
        layout.addWidget(win.vw, 1)
        self.seek = QSlider(Qt.Orientation.Horizontal)
        self.seek.setRange(0, 1000)
        self.seek.sliderReleased.connect(lambda: win._seek_to_val(self.seek.value()))
        self.controls = QWidget()
        layout.addWidget(self.controls)
        layout = QVBoxLayout(self.controls)
        self.idle = QTimer(self, singleShot=True, interval=2800)
        self.idle.timeout.connect(self.conceal)
        layout.addWidget(self.seek)
        row = QHBoxLayout()
        layout.addLayout(row)
        self.play = win._button("▶", "Play / Pausa", win.toggle)
        self.time = QLabel()
        self.audio, self.subs = QComboBox(), QComboBox()
        self.chapters = QComboBox()
        self.chapters.setMaximumWidth(145)
        self.chapters.setToolTip("Capitoli")
        self.chapters.activated.connect(lambda i: setattr(win.p, "chapter", i))
        for box, prop, name in ((self.audio, "aid", "Audio"), (self.subs, "sid", "Sottotitoli")):
            box.setAccessibleName(name)
            box.setToolTip(name)
            box.setMaximumWidth(195)
            box.activated.connect(lambda _, b=box, p=prop: self.select(b, p))
        volume = QSlider(Qt.Orientation.Horizontal)
        volume.setRange(0, 100)
        volume.setValue(80)
        volume.setMaximumWidth(140)
        volume.valueChanged.connect(win.vs.setValue)
        win.vs.valueChanged.connect(volume.setValue)
        for widget in (self.play, self.time, self.audio, self.subs, self.chapters, QLabel("Volume"), volume,
                       win._button("ⓘ", "Diagnostica", win.diagnostics.show),
                       win._button("⛶", "Schermo intero (F)", self.full)):
            row.addWidget(widget)
        for key, fn in (("F", self.full), ("Esc", self.showNormal), ("Space", win.toggle)):
            QShortcut(QKeySequence(key), self).activated.connect(fn)

    def select(self, box, prop):
        value = box.currentData()
        setattr(self.win.p, prop, value)
        if prop == "sid" and value != "no":
            self.win.p.sub_visibility = True


    def restyle(self):
        w = self.win
        self.setStyleSheet(f"QWidget{{background:{QColor(*w.th[2][:3]).name()};color:{w._rgba(255)}}}"
                           f"QPushButton{{background:{w.th[5]};color:{w.th[6]};padding:8px;border-radius:6px}}")
        self.seek.setStyleSheet(w.sl.styleSheet())

    def conceal(self):
        if self.win.vw.underMouse() and not any(b.view().isVisible() for b in (self.audio, self.subs, self.chapters)):
            self.controls.hide()

    def reveal(self):
        self.controls.show()
        self.idle.start()

    def full(self):
        self.showNormal() if self.isFullScreen() else self.showFullScreen()

    def loaded(self):
        tracks = self.win.p.track_list
        if not isinstance(tracks, list) or not any(
                t["type"] == "video" and not t.get("albumart") and not t.get("image")
                for t in tracks):
            self.hide()
            return
        for box, kind in ((self.audio, "audio"), (self.subs, "sub")):
            box.clear()
            box.addItem("Audio automatico" if kind == "audio" else "Senza sottotitoli",
                        "auto" if kind == "audio" else "no")
            for t in tracks:
                if t["type"] == kind:
                    box.addItem(f'{t["id"]} · {t.get("lang", "")} {t.get("title", kind)}', t["id"])
                    if t.get("selected"):
                        box.setCurrentIndex(box.count()-1)
        self.chapters.clear()
        for i, chapter in enumerate(self.win.p.chapter_list or []):
            self.chapters.addItem(chapter.get("title") or f"Capitolo {i+1}")
        self.chapters.setVisible(self.chapters.count() > 0)
        self.setWindowTitle("DrakoWave · " + self.win.lt.text())
        self.show()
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
