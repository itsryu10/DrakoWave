"""Folder-backed, read-only catalogs independent of playlist editing."""
from language import tr
from collections import OrderedDict
from io import BytesIO
import hashlib
import json
import os
from tempfile import NamedTemporaryFile
from pathlib import Path
import subprocess
from threading import Event
from uuid import uuid4

from PyQt6.QtCore import Qt, QSize, QThreadPool, pyqtSignal
from PyQt6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPixmap
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel,
                             QLineEdit, QListWidget, QListWidgetItem, QStyle,
                             QStyledItemDelegate, QStyleOptionViewItem)
from covers import decode, remember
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
    directory = Path.home() / ".cache/drakowave/catalog" / key[:2]
    cache = directory / key
    revision = [2, stat.st_mtime_ns, stat.st_size]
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
    if kind == "audio":
        track = dict(track, album=info.get("tags", {}).get("album"))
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


class MusicRows(QStyledItemDelegate):
    """Only paint requests artwork. Qt also asks for sizes of offscreen rows."""
    decoded = pyqtSignal(object, object)

    def __init__(self, win, view):
        super().__init__(view)
        self.win = win
        self.icons = OrderedDict()
        self.pending = set()
        self.decoded.connect(self.finish)

    def sizeHint(self, option, index):
        return QSize(0, max(64, option.fontMetrics.height() * 2 + 16))

    def render_icon(self, image, ratio):
        size = round(48 * ratio)
        pix = QPixmap(size, size)
        pix.fill(Qt.GlobalColor.transparent)
        pix.setDevicePixelRatio(ratio)
        painter = QPainter(pix)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        path = QPainterPath()
        path.addRoundedRect(0, 0, 48, 48, 7, 7)
        if image is None:
            painter.fillPath(path, QColor(self.win.th[5]))
            painter.setPen(QColor(self.win.th[6]))
            font = painter.font()
            font.setPixelSize(23)
            painter.setFont(font)
            painter.drawText(0, 0, 48, 48, Qt.AlignmentFlag.AlignCenter, "♪")
        else:
            painter.setClipPath(path)
            painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            painter.drawImage(path.boundingRect(), image)
        painter.end()
        return QIcon(pix)

    def finish(self, key, image):
        self.pending.discard(key)
        remember(self.icons, key, self.render_icon(image, key[-1]) if image is not None else None, 256)
        self.parent().viewport().update()

    def icon(self, path, ratio):
        covers = self.win.covers
        custom = covers.custom.get(("track", path))
        if custom:
            key = ("custom", custom, ratio)
            if key not in self.icons and key not in self.pending and len(self.pending) < 12:
                self.pending.add(key)

                def run():
                    image = decode(BytesIO(custom))
                    try:
                        self.decoded.emit(key, image)
                    except RuntimeError:
                        pass

                QThreadPool.globalInstance().start(run)
            if self.icons.get(key):
                self.icons.move_to_end(key)
                return self.icons[key]
        else:
            track = covers.get(path)
            if track and track.image is not None:
                key = ("image", track.image.cacheKey(), ratio)
                if key not in self.icons:
                    remember(self.icons, key, self.render_icon(track.image, ratio), 256)
                self.icons.move_to_end(key)
                return self.icons[key]
        key = ("missing", self.win.th[5:], ratio)
        if key not in self.icons:
            remember(self.icons, key, self.render_icon(None, ratio), 256)
        return self.icons[key]

    def paint(self, painter, option, index):
        opt = QStyleOptionViewItem(option)
        self.initStyleOption(opt, index)
        opt.icon = self.icon(index.data(Qt.ItemDataRole.UserRole), painter.device().devicePixelRatioF())
        opt.decorationSize = QSize(48, 48)
        opt.features |= QStyleOptionViewItem.ViewItemFeature.HasDecoration
        opt.widget.style().drawControl(QStyle.ControlElement.CE_ItemViewItem, opt, painter, opt.widget)


class Catalog(QWidget):
    batch = pyqtSignal(object, object, bool)

    def __init__(self, win, video):
        super().__init__()
        self.win, self.video = win, video
        self.key = "video_folders" if video else "folders"
        self.kind = "video" if video else "audio"
        self.token = Event()
        self.snapshot = None
        self.albums = {}
        layout = QVBoxLayout(self)
        header = QHBoxLayout()
        self.status = QLabel()
        header.addWidget(self.status, 1)
        if video:
            header.addWidget(win._button(tr("LISTA"), tr("Torna al player compatto"), win.toggle_playlist))
        header.addWidget(win._button(tr("Aggiorna"), tr("Ripeti scansione"), lambda: self.scan(True)))
        header.addWidget(win._button(tr("Cartelle"), tr("Gestisci cartelle"), lambda: win._theme_menu(section="Libreria video" if video else "Libreria e copertine")))
        layout.addLayout(header)
        self.search = QLineEdit()
        self.search.setPlaceholderText(tr("Cerca video…") if video else tr("Cerca musica…"))
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self.filter)
        layout.addWidget(self.search)
        self.list = QListWidget()
        self.list.setUniformItemSizes(True)
        self.list.setIconSize(QSize(144, 82) if video else QSize(48, 48))
        if not video:
            self.list.setItemDelegate(MusicRows(win, self.list))
            self.list.verticalScrollBar().valueChanged.connect(win.covers.scrolled)
            win.covers.changed.connect(self.art_changed)
            self.by_path = {}
        self.list.itemActivated.connect(self.play)
        layout.addWidget(self.list)
        self.batch.connect(self.receive)
        self.hide()

    def art_changed(self, path):
        if self.isVisible() and path in self.by_path:
            self.list.update(self.list.indexFromItem(self.by_path[path]))

    def scan(self, force=False):
        folders = tuple(self.win.prefs.get(self.key, []))
        if not force and self.snapshot == folders:
            return
        self.snapshot = folders
        self.scan_done = False
        self.token.set()
        self.token = token = Event()
        if not self.video:
            self.by_path.clear()
        self.list.clear()
        self.albums.clear()
        self.win.navigation.home.schedule()
        self.status.setText(tr("Scansione…"))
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
            if self.video:
                pix = QPixmap()
                if image and pix.loadFromData(image):
                    item.setIcon(QIcon(pix))
            else:
                self.by_path[path] = item
                album = track.get("album")
                if album:
                    self.albums[album] = True
                    text += "   ·   " + album
                    item.setText(text)
            self.list.addItem(item)
            item.setHidden(self.search.text().casefold() not in text.casefold())
        self.scan_done = done
        self.win.navigation.home.schedule()
        self.refresh_status()

    def refresh_status(self):
        if self.snapshot is None:
            return
        done = getattr(self, "scan_done", False)
        count = self.list.count()
        title = "Video" if self.video else tr("Musica")
        self.status.setText(f"{title} · {count}" + ("" if done else tr(" · scansione…")))
        if done and not count:
            self.status.setText(tr("Nessun risultato · verifica le cartelle"))

    def filter(self, text):
        for i in range(self.list.count()):
            item = self.list.item(i)
            item.setHidden(text.casefold() not in item.text().casefold())

    def play(self, selected):
        visible = [self.list.item(i) for i in range(self.list.count()) if not self.list.item(i).isHidden()]
        pairs = [(uuid4().hex, item.data(Qt.ItemDataRole.UserRole)) for item in visible]
        if selected not in visible:
            return
        if self.video:
            self.win._checkpoint(final=True)
            path = selected.data(Qt.ItemDataRole.UserRole)
            self.win.library.preview(PlaybackQueue.from_playlist({"ids": [uuid4().hex], "items": [path]}, 0))
            self.win._play_current()
            return
        if not self.win.confirm_replace(pairs):
            return
        entry = {"ids": [uid for uid, _ in pairs], "items": [path for _, path in pairs]}
        self.win.library.queue = PlaybackQueue.from_playlist(entry, visible.index(selected))
        self.win._play_current()
