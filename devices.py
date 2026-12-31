"""Read-only browsing of media already exposed by a Linux phone mount."""
import os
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


def discover():
    runtime = Path(os.environ.get("XDG_RUNTIME_DIR", f"/run/user/{os.getuid()}"))
    roots = set()
    names = set()
    for path in Path("/sys/bus/usb/devices").glob("*/product"):
        try:
            name = path.read_text().strip()
            interfaces = path.parent.parent.glob(path.parent.name + ":*/interface")
            if "iphone" in name.lower() or any("mtp" in p.read_text().lower() for p in interfaces):
                names.add(name)
        except OSError:
            continue
    for pattern in ("gvfs/mtp:*", "gvfs/afc:*", "kio-fuse-*/mtp/*", "kio-fuse-*/afc/*"):
        for root in runtime.glob(pattern):
            if root.is_dir() and not root.is_symlink():
                roots.add(root)
    try:
        for line in Path("/proc/self/mountinfo").read_text().splitlines():
            if line.split(" - ")[1].split()[0] in ("fuse.ifuse", "fuse.jmtpfs", "fuse.simple-mtpfs"):
                root = Path(line.split()[4].replace(r"\040", " "))
                if root.is_dir() and os.access(root, os.R_OK):
                    roots.add(root)
    except OSError:
        pass
    return tuple(sorted(roots)), tuple(sorted(names))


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
        self.timer.start(2500)
        self.hide()

    def scan(self, force=False):
        if force:
            self.snapshot = None
        if self.busy or self.win._closing or (self.isHidden() and not self.win.library.external_root):
            return
        self.busy = True

        def check():
            try:
                result = discover()
            except OSError:
                result = (), ()
            try:
                self.detected.emit(result)
            except RuntimeError:
                pass

        QThreadPool.globalInstance().start(check)

    def receive(self, result):
        self.busy = False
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
                                " · Sblocca e autorizza MTP o AFC, poi apri il dispositivo nel gestore file.")
            return
        self.status.setText((label or "Dispositivi collegati") + " · Sola lettura · Scansione…")

        def run():
            try:
                for row in media(roots, token):
                    if token.is_set():
                        return
                    self.found.emit(token, row)
                self.found.emit(token, None)
            except RuntimeError:
                pass

        QThreadPool.globalInstance().start(run)

    def add(self, token, row):
        if token.is_set() or self.win._closing:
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
