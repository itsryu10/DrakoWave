"""Folder-backed, read-only catalogs independent of playlist editing."""
import hashlib
import json
import os
from tempfile import NamedTemporaryFile
from pathlib import Path
import subprocess
from threading import Event
from uuid import uuid4

from PyQt6.QtCore import Qt, QSize, QThreadPool, pyqtSignal
from PyQt6.QtGui import QIcon, QPixmap
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel,
                             QLineEdit, QListWidget, QListWidgetItem)
from media_kind import AUDIO_EXTS, VIDEO_EXTS, inspect_file
from playback_queue import PlaybackQueue


def preview(path, stream):
    try:
        return subprocess.run(
            ["ffmpeg", "-v", "error", "-nostdin", "-protocol_whitelist", "file",
             "-threads", "2", "-i", path, "-map", f"0:{stream}", "-frames:v", "1",
             "-vf", "scale=144:82:force_original_aspect_ratio=decrease",
             "-f", "image2pipe", "-vcodec", "mjpeg", "-"],
            capture_output=True, check=True, timeout=8).stdout
    except (OSError, subprocess.SubprocessError):
        return b""


def cached_track(path, kind):
    """Reuse probes and small video previews across launches, outside the user's database."""
    try:
        stat = os.stat(path)
    except OSError:
        return None
    key = hashlib.sha256(os.fsencode(path)).hexdigest()
    directory = Path.home() / ".cache/dracowave/catalog" / key[:2]
    cache = directory / key
    revision = [stat.st_mtime_ns, stat.st_size]
    try:
        with cache.open("rb") as source:
            data = json.loads(source.readline())
            if data["revision"] == revision and data["kind"] == kind:
                return data["track"], data.get("duration"), source.read() or None
    except (OSError, KeyError, ValueError, TypeError):
        pass
    info = inspect_file(path)
    if kind not in info or (kind == "audio" and "video" in info):
        return None
    track = info[kind]
    image = preview(path, track["index"]) if kind == "video" else None
    duration = info.get("duration")
    if image or kind == "audio":
        data = dict(revision=revision, kind=kind, track=track, duration=duration)
        try:
            directory.mkdir(mode=0o700, parents=True, exist_ok=True)
            with NamedTemporaryFile(dir=directory, delete=False) as out:
                out.write(json.dumps(data).encode() + b"\n")
                if image:
                    out.write(image)
            Path(out.name).replace(cache)
        except OSError:
            pass
    return track, duration, image


class Catalog(QWidget):
    batch = pyqtSignal(object, object, bool)

    def __init__(self, win, video):
        super().__init__()
        self.win, self.video = win, video
        self.key = "video_folders" if video else "folders"
        self.kind = "video" if video else "audio"
        self.token = Event()
        self.snapshot = None
        layout = QVBoxLayout(self)
        header = QHBoxLayout()
        self.status = QLabel()
        header.addWidget(self.status, 1)
        if video:
            header.addWidget(win._button("LISTA", "Torna al player compatto", win.toggle_playlist))
        header.addWidget(win._button("Aggiorna", "Ripeti scansione", lambda: self.scan(True)))
        header.addWidget(win._button("Cartelle", "Gestisci cartelle", lambda: win._theme_menu(section="Libreria video" if video else "Libreria e copertine")))
        layout.addLayout(header)
        self.search = QLineEdit()
        self.search.setPlaceholderText("Cerca video…" if video else "Cerca musica…")
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self.filter)
        layout.addWidget(self.search)
        self.list = QListWidget()
        self.list.setUniformItemSizes(True)
        self.list.setIconSize(QSize(144, 82) if video else QSize(48, 48))
        self.list.itemActivated.connect(self.play)
        layout.addWidget(self.list)
        self.batch.connect(self.receive)
        self.hide()

    def scan(self, force=False):
        folders = tuple(self.win.prefs.get(self.key, []))
        if not force and self.snapshot == folders:
            return
        self.snapshot = folders
        self.token.set()
        self.token = token = Event()
        self.list.clear()
        self.status.setText("Scansione…")
        kind = self.kind

        def run():
            extensions = AUDIO_EXTS | VIDEO_EXTS
            seen = set()
            pending = []
            for folder in folders:
                for root, dirs, names in os.walk(folder):
                    if token.is_set():
                        return
                    dirs.sort(key=str.casefold)
                    for name in sorted(names, key=str.casefold):
                        if token.is_set():
                            return
                        if Path(name).suffix.lower() not in extensions:
                            continue
                        path = os.path.realpath(os.path.join(root, name))
                        if path in seen or not os.path.isfile(path):
                            continue
                        seen.add(path)
                        result = cached_track(path, kind)
                        if result is None:
                            continue
                        track, duration, image = result
                        pending.append((path, track, duration, image))
                        if len(pending) >= (3 if image is not None else 24) or len(seen) == 1:
                            if token.is_set():
                                return
                            self.batch.emit(token, pending, False)
                            pending = []
            if not token.is_set():
                self.batch.emit(token, pending, True)

        QThreadPool.globalInstance().start(run)

    def receive(self, token, rows, done):
        if token is not self.token or token.is_set():
            return
        for path, track, duration, image in rows:
            codec = track.get("codec_name", "").upper()
            detail = (f'{track.get("width")} × {track.get("height")}' if self.video
                      else f'{track.get("sample_rate", "—")} Hz')
            try:
                seconds = max(0, int(float(duration)))
            except (TypeError, ValueError, OverflowError):
                seconds = 0
            text = f"{Path(path).stem}\n{codec}   ·   {detail}   ·   {seconds//60}:{seconds%60:02}"
            item = QListWidgetItem(text)
            item.setData(Qt.ItemDataRole.UserRole, path)
            item.setToolTip(path)
            pix = QPixmap()
            if image and pix.loadFromData(image):
                item.setIcon(QIcon(pix))
            self.list.addItem(item)
            item.setHidden(self.search.text().casefold() not in text.casefold())
        count = self.list.count()
        title = "Video" if self.video else "Musica"
        self.status.setText(f"{title} · {count}" + ("" if done else " · scansione…"))
        if done and not count:
            self.status.setText("Nessun risultato · verifica le cartelle")

    def filter(self, text):
        for i in range(self.list.count()):
            item = self.list.item(i)
            item.setHidden(text.casefold() not in item.text().casefold())

    def play(self, selected):
        visible = [self.list.item(i) for i in range(self.list.count()) if not self.list.item(i).isHidden()]
        pairs = [(uuid4().hex, item.data(Qt.ItemDataRole.UserRole)) for item in visible]
        if selected not in visible or not self.win.confirm_replace(pairs):
            return
        entry = {"ids": [uid for uid, _ in pairs], "items": [path for _, path in pairs]}
        self.win.library.queue = PlaybackQueue.from_playlist(entry, visible.index(selected))
        self.win._play_current()
