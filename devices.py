"""Read-only browsing of media on Linux phone mounts."""
import os
import subprocess
from pathlib import Path
from threading import Event
from uuid import uuid4

from PyQt6.QtCore import Qt, QTimer, QSize, QThreadPool, pyqtSignal
from PyQt6.QtGui import QIcon, QPixmap
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QLabel, QPushButton, QLineEdit,
                             QListWidget, QListWidgetItem, QComboBox)
from covers import read_track
from media_kind import AUDIO_EXTS, VIDEO_EXTS, inspect_file
from media_library import preview
from playback_queue import PlaybackQueue
from phones import Phones


def media(roots, cancelled):
    extensions = AUDIO_EXTS | VIDEO_EXTS
    for root in roots:
        for folder, dirs, names in os.walk(root, followlinks=False):
            if cancelled.is_set():
                return
            dirs[:] = sorted(d for d in dirs if not d.startswith("."))
            for name in sorted(names):
                if cancelled.is_set():
                    return
                path = Path(folder) / name
                if path.suffix.lower() not in extensions or path.is_symlink() or not path.is_file():
                    continue
                info = inspect_file(str(path))
                if "video" in info:
                    yield root, str(path), True, path.stem, preview(str(path), info["video"]["index"])
                elif "audio" in info:
                    track = read_track(str(path), extensions)
                    yield root, str(path), False, f"{track.title} · {track.artist} · {track.album}", track.image


class Devices(QWidget):
    detected = pyqtSignal(object)
    found = pyqtSignal(object, object)

    def __init__(self, win):
        super().__init__()
        self.win = win
        self.token = Event()
        self.snapshot = None
        self.busy = False
        self.phones = Phones()
        self.status = QLabel()
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setWordWrap(True)
        self.kind = QComboBox()
        self.kind.addItems(["Musica", "Video"])
        self.search = QLineEdit()
        self.search.setPlaceholderText("Cerca sul dispositivo…")
        self.list = QListWidget()
        self.list.setIconSize(QSize(90, 60))
        refresh = QPushButton("Aggiorna")
        layout = QVBoxLayout(self)
        for widget in (self.status, refresh, self.kind, self.search, self.list):
            layout.addWidget(widget)
        refresh.clicked.connect(lambda: self.scan(True))
        self.search.textChanged.connect(self.filter)
        self.kind.currentIndexChanged.connect(self.filter)
        self.list.itemActivated.connect(self.play)
        self.detected.connect(self.receive)
        self.found.connect(self.add)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.scan)
        self.retry = False
        self.timer.start(1500)
        self.hide()

    def scan(self, force=False):
        self.retry |= force
        if self.busy or self.win._closing:
            return
        force, self.retry = self.retry, False
        if force:
            self.snapshot = None
        self.busy = True

        def check():
            try:
                result = self.phones.poll(force)
            except (OSError, subprocess.SubprocessError):
                result = (), ("Verifica USB e permessi, poi riprova.",)
            try:
                self.detected.emit(result)
            except RuntimeError:
                pass

        QThreadPool.globalInstance().start(check)

    def receive(self, result):
        self.busy = False
        if self.retry:
            self.scan()
        if self.win._closing:
            return
        roots, names = result
        active = self.win.library.external_root
        if active and active not in roots:
            self.win.stop_playback()
        if result == self.snapshot:
            return
        self.snapshot = result
        self.token.set()
        self.token = token = Event()
        self.list.clear()
        label = " · ".join(names)
        if not roots:
            self.status.setText((label or "Nessun dispositivo accessibile") +
                                " · Android: seleziona Trasferimento file. iOS: tocca Autorizza. Premi Aggiorna.")
            return
        self.status.setText((label or "Dispositivi collegati") + " · Sola lettura · Scansione…")

        def run():
            try:
                for row in media(roots, token):
                    if token.is_set():
                        return
                    self.found.emit(token, row)
                self.found.emit(token, None)
            except OSError:
                self.found.emit(token, False)
            except RuntimeError:
                pass

        QThreadPool.globalInstance().start(run)

    def add(self, token, row):
        if token.is_set() or self.win._closing:
            return
        if row is False:
            self.status.setText("Lettura interrotta. Premi Aggiorna per riprovare.")
            return
        if row is None:
            self.status.setText(self.status.text().replace("Scansione…", f"{self.list.count()} file accessibili"))
            return
        root, path, video, title, image = row
        item = QListWidgetItem(title)
        item.setData(Qt.ItemDataRole.UserRole, (root, path, video))
        if image:
            pix = QPixmap()
            if video:
                pix.loadFromData(image)
            else:
                pix = QPixmap.fromImage(image)
            item.setIcon(QIcon(pix))
        self.list.addItem(item)
        self.match(item)

    def match(self, item):
        _, path, video = item.data(Qt.ItemDataRole.UserRole)
        item.setHidden(video != self.kind.currentIndex() or
                       self.search.text().casefold() not in (item.text() + Path(path).name).casefold())

    def filter(self):
        for i in range(self.list.count()):
            self.match(self.list.item(i))

    def play(self, item):
        root, path, _ = item.data(Qt.ItemDataRole.UserRole)
        queue = PlaybackQueue.from_playlist({"ids": [uuid4().hex], "items": [path]}, 0)
        self.win._checkpoint(final=True)
        self.win.library.preview(queue, root)
        self.win._play_current()
