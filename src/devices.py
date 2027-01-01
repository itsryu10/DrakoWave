"""Read-only browsing of media on Linux phone mounts."""
from language import tr
from collections import Counter
import os
import subprocess
from pathlib import Path
from threading import Event
from uuid import uuid4

from PyQt6.QtCore import Qt, QTimer, QSize, QThreadPool, pyqtSignal
from PyQt6.QtGui import QIcon, QPixmap, QColor, QPainter, QPen
from PyQt6.QtWidgets import (QWidget, QHBoxLayout, QProgressBar, QVBoxLayout, QLabel, QPushButton, QLineEdit,
                             QListWidget, QListWidgetItem, QComboBox)
from covers import read_track
from media_kind import AUDIO_EXTS, VIDEO_EXTS, inspect_file
from media_library import preview
from playback_queue import PlaybackQueue
from phones import Phones


def symbol(name, color):
    # Recolor the alpha mask only. Built-in line drawings work without a theme.
    icon = QIcon.fromTheme(name + "-symbolic")
    pix = QPixmap(48, 48)
    pix.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pix)
    if not icon.isNull():
        icon.paint(painter, pix.rect())
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceIn)
        painter.fillRect(pix.rect(), color)
    else:
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QPen(color, 3))
        if name == "phone":
            painter.drawRoundedRect(12, 4, 24, 40, 5, 5)
            painter.drawLine(21, 38, 27, 38)
        elif name == "audio-x-generic":
            painter.drawLine(19, 34, 19, 12)
            painter.drawLine(19, 12, 36, 8)
            painter.drawLine(36, 8, 36, 30)
            painter.drawEllipse(9, 30, 10, 8)
            painter.drawEllipse(26, 26, 10, 8)
        elif name == "video-x-generic":
            painter.drawRoundedRect(4, 9, 40, 30, 5, 5)
            painter.drawLine(20, 17, 20, 31)
            painter.drawLine(20, 17, 31, 24)
            painter.drawLine(20, 31, 31, 24)
        else:
            painter.drawArc(8, 8, 32, 32, 90*16, 300*16)
            painter.drawLine(38, 6, 38, 17)
            painter.drawLine(38, 17, 27, 17)
    painter.end()
    return QIcon(pix)


def protected(path):
    # Inspect ISO BMFF sample descriptions, never media payload or keys.
    def boxes(file, start, end, parents):
        for _ in range(4096):
            if start + 8 > end:
                break
            file.seek(start)
            header = file.read(8)
            size = int.from_bytes(header[:4], "big")
            content = start + 8
            if size == 1:
                size = int.from_bytes(file.read(8), "big")
                content += 8
            limit = start + size if size else end
            if limit > end or limit < content:
                break
            tag = header[4:]
            if not parents and tag in (b"drms", b"drmi", b"enca", b"encv"):
                return True
            if parents and tag == parents[0]:
                if boxes(file, content + (8 if tag == b"stsd" else 0), limit, parents[1:]):
                    return True
            start = limit
        return False

    with path.open("rb") as file:
        return boxes(file, 0, os.fstat(file.fileno()).st_size,
                     (b"moov", b"trak", b"mdia", b"minf", b"stbl", b"stsd"))


def media(roots, cancelled, counts=None):
    counts = Counter() if counts is None else counts
    extensions = AUDIO_EXTS | VIDEO_EXTS | {".m4p"}
    def denied(error):
        counts["access"] += 1
    for root in roots:
        for folder, dirs, names in os.walk(root, followlinks=False, onerror=denied):
            if cancelled.is_set():
                return
            dirs[:] = sorted(d for d in dirs if not d.startswith("."))
            for name in sorted(names):
                if cancelled.is_set():
                    return
                path = Path(folder) / name
                suffix = path.suffix.lower()
                if suffix not in extensions or path.is_symlink() or not path.is_file():
                    continue
                try:
                    if not os.access(path, os.R_OK):
                        counts["access"] += 1
                        continue
                    if suffix in (".m4p", ".m4a", ".m4v", ".mp4", ".mov") and protected(path):
                        counts["protected"] += 1
                        continue
                    info = inspect_file(str(path))
                    if cancelled.is_set():
                        return
                    if "video" in info:
                        yield root, str(path), True, path.stem, preview(str(path), info["video"]["index"])
                    elif "audio" in info:
                        track = read_track(str(path), extensions)
                        yield root, str(path), False, f"{track.title} · {track.artist} · {track.album}", track.image
                    else:
                        counts["unsupported"] += 1
                except OSError as error:
                    denied(error)


class DeviceCombo(QComboBox):
    def paintEvent(self, event):
        super().paintEvent(event)
        if self.isEnabled():
            painter = QPainter(self)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setPen(QPen(self.palette().windowText().color(), 1.5))
            x, y = self.width() - 13, self.height() // 2
            painter.drawLine(x - 4, y - 2, x, y + 2)
            painter.drawLine(x, y + 2, x + 4, y - 2)
            painter.end()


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
        self.kind = DeviceCombo()
        self.kind.addItems([tr("Musica"), "Video"])
        self.search = QLineEdit()
        self.search.setPlaceholderText(tr("Cerca sul dispositivo…"))
        self.list = QListWidget()
        self.list.setIconSize(QSize(90, 60))
        self.refresh = QPushButton(tr("Aggiorna"))
        self.selector = DeviceCombo()
        self.selector.setAccessibleName(tr("Dispositivo USB"))
        self.selector.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.selector.addItem(tr("Nessun dispositivo"))
        self.selector.setEnabled(False)
        self.phone = QLabel()
        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.setFixedHeight(4)
        self.progress.hide()
        self.summary = QLabel()
        self.summary.setWordWrap(True)
        self.stats = Counter()
        self.totals = Counter()
        self.scanning = False
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 14, 18, 14)
        layout.setSpacing(10)
        head = QHBoxLayout()
        head.addWidget(self.phone)
        head.addWidget(self.selector, 1)
        head.addWidget(self.refresh)
        layout.addLayout(head)
        layout.addWidget(self.status)
        tools = QHBoxLayout()
        tools.addWidget(self.kind)
        tools.addWidget(self.search, 1)
        layout.addLayout(tools)
        layout.addWidget(self.progress)
        layout.addWidget(self.summary)
        layout.addWidget(self.list, 1)
        self.selector.currentIndexChanged.connect(self.start_volume)
        self.refresh.clicked.connect(lambda: self.scan(True))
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

    def restyle(self):
        color = QColor(*self.win.th[3])
        shell = QColor(*self.win.th[2][:3]).name()
        for box in (self.selector, self.kind):
            box.setStyleSheet(f"""
                QComboBox, QComboBox:disabled {{
                    color:{color.name()}; background:{shell}; padding:7px 10px;
                    border:1px solid {self.win._rgba(75)}; border-radius:8px;
                }}
                QComboBox::drop-down {{border:none;width:22px}}
                QComboBox::down-arrow {{image:none}}
                QComboBox:hover {{border-color:{self.win.th[5]}}}
                QComboBox QAbstractItemView {{
                    color:{color.name()};background:{shell};
                    selection-background-color:{self.win.th[5]};selection-color:{self.win.th[6]}
                }}
            """)
        self.phone.setPixmap(symbol("phone", color).pixmap(32, 32))
        self.refresh.setIcon(symbol("view-refresh", color))
        for index, name in enumerate(("audio-x-generic", "video-x-generic")):
            self.kind.setItemIcon(index, symbol(name, color))
        self.progress.setStyleSheet("QProgressBar{border:none;background:transparent}"
                                    "QProgressBar::chunk{background:" + self.win.th[5] + "}")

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
                result = (), (tr("Verifica USB e permessi, poi riprova."),)
            try:
                self.detected.emit(result)
            except RuntimeError:
                pass

        QThreadPool.globalInstance().start(check)

    def receive(self, result):
        self.busy = False
        if self.retry:
            self.scan()
            return
        if self.win._closing:
            return
        roots, names = result
        active = self.win.library.external_root
        if active and active not in roots:
            self.win.stop_playback()
        if result == self.snapshot:
            return
        self.snapshot = result
        previous = self.selector.currentData()
        self.selector.blockSignals(True)
        self.selector.clear()
        for index, root in enumerate(roots, 1):
            title = self.phones.volumes.get(root, tr("Dispositivo USB"))
            self.selector.addItem(f"{index} · {title}" if len(roots) > 1 else title, root)
        if not roots:
            self.selector.addItem("USB · " + (names[-1] if names and not names[-1].endswith(".") else tr("Nessun dispositivo accessibile")))
        self.selector.setEnabled(bool(roots))
        self.selector.setCurrentIndex(roots.index(previous) if previous in roots else 0)
        self.selector.blockSignals(False)
        self.start_volume()

    def translate_status(self, convert=lambda text: text):
        names = self.snapshot[1] if self.snapshot else ()
        hints = " · ".join(convert(n) for n in names if n.endswith("."))
        if self.selector.currentData() is None:
            label = names[-1] if names and not names[-1].endswith(".") else tr("Nessun dispositivo accessibile")
            self.selector.setItemText(0, "USB · " + label if names else tr("Nessun dispositivo"))
            hint = hints or tr("Collega uno smartphone via USB.")
            self.status.setText(hint + tr(" Android: seleziona Trasferimento file. iOS: tocca Autorizza."))
            return
        self.status.setText(tr("USB collegato  ·  Accesso autorizzato  ·  Sola lettura") +
                            ("\n" + hints if hints else ""))
        if self.scanning:
            n = self.list.count()
            self.summary.setText(tr("Scansione in corso…") + (f" {n} file" if n else ""))
        else:
            self.describe()

    def start_volume(self):
        self.token.set()
        self.token = token = Event()
        self.list.clear()
        self.totals.clear()
        self.stats.clear()
        self.summary.clear()
        root = self.selector.currentData()
        self.scanning = root is not None
        self.progress.setVisible(self.scanning)
        self.translate_status()
        if root is None:
            return

        def run():
            try:
                counts = Counter()
                for row in media((root,), token, counts):
                    if token.is_set():
                        return
                    self.found.emit(token, row)
                self.found.emit(token, counts)
            except OSError:
                self.found.emit(token, False)
            except RuntimeError:
                pass

        QThreadPool.globalInstance().start(run)

    def add(self, token, row):
        if token.is_set() or self.win._closing:
            return
        if row is False or isinstance(row, Counter):
            self.scanning = False
            self.progress.hide()
            self.stats = row if row is not False else Counter(access=1)
            self.describe()
            return
        root, path, video, title, image = row
        self.totals[video] += 1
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
        if self.scanning and self.list.count() % 20 == 0:
            self.summary.setText(f"{tr('Scansione in corso… ')}{self.list.count()} file")
        self.match(item)

    def match(self, item):
        _, path, video = item.data(Qt.ItemDataRole.UserRole)
        item.setHidden(video != self.kind.currentIndex() or
                       self.search.text().casefold() not in (item.text() + Path(path).name).casefold())

    def describe(self):
        if not self.selector.currentData() or self.scanning:
            return
        video = self.kind.currentIndex()
        n = self.totals[video]
        text = f"{n}{tr(' file riproducibili')}" if n else (
            tr("Nessun video riproducibile trovato.") if video else
            tr("Nessun brano riproducibile trovato. I contenuti protetti da DRM non sono supportati."))
        for key, label in (("protected", tr("protetti")), ("unsupported", tr("non riconosciuti")),
                           ("access", tr("non accessibili"))):
            if self.stats[key]:
                text += f"  ·  {self.stats[key]} {label}"
        self.summary.setText(text)

    def filter(self):
        self.describe()
        for i in range(self.list.count()):
            self.match(self.list.item(i))

    def play(self, item):
        root, path, _ = item.data(Qt.ItemDataRole.UserRole)
        queue = PlaybackQueue.from_playlist({"ids": [uuid4().hex], "items": [path]}, 0)
        self.win._checkpoint(final=True)
        self.win.library.preview(queue, root)
        self.win._play_current()
