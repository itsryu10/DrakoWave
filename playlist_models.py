"""Stable source identities, local metadata indexing and view-only drag operations."""
from os.path import basename
from pathlib import Path
from threading import Event
import unicodedata
from uuid import uuid4

from PyQt6.QtCore import (QAbstractListModel, QModelIndex, QMimeData, QSortFilterProxyModel,
                          Qt, QThreadPool, pyqtSignal)
from PyQt6.QtGui import QDrag
from PyQt6.QtWidgets import QListView

from covers import read_track
from media_kind import video_stream

PATH = Qt.ItemDataRole.UserRole
IDENTITY = PATH.value + 1
SEARCH = IDENTITY + 1
MIME = "application/x-dracowave-rows"
# These audio formats do not carry a playable video stream.
AUDIO_ONLY = frozenset({".mp3", ".aac", ".flac", ".wav", ".opus"})


def normalize(value):
    return unicodedata.normalize("NFKC", value).casefold()


def moved(rows, ids, before):
    """Move noncontiguous occurrences as a single block in source order."""
    selected = set(ids)
    rest = [r for r in rows if r[0] not in selected]
    block = [r for r in rows if r[0] in selected]
    pos = sum(r[0] not in selected for r in rows[:before])
    return rest[:pos] + block + rest[pos:]


class Tracks(QAbstractListModel):
    classified = pyqtSignal(object, object)
    indexed = pyqtSignal(object, object)

    def __init__(self, parent):
        super().__init__(parent)
        self.rows = []
        self.keys = {}
        self.locations = {}
        self.indexing = False
        self.cancel = Event()
        self.video = {}
        self.probing = False
        self.classified.connect(self.receive_types)
        self.indexed.connect(self._receive)

    def flags(self, index):
        return super().flags(index) | Qt.ItemFlag.ItemIsDragEnabled

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.rows)

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid() or not 0 <= index.row() < len(self.rows):
            return None
        uid, path = self.rows[index.row()]
        if role == IDENTITY:
            return uid
        if role in (PATH, Qt.ItemDataRole.ToolTipRole):
            return path
        if role == Qt.ItemDataRole.DisplayRole:
            return Path(path).stem
        if role == SEARCH:
            return self.keys[path]
        return None

    def replace(self, rows):
        if self.rows == rows:
            return False
        self.cancel.set()
        self.indexing = False
        self.cancel = Event()
        self.probing = False
        self.video = {}
        old = self.keys
        self.beginResetModel()
        self.rows = rows
        self.locations = {}
        for pos, (_, path) in enumerate(rows):
            self.locations.setdefault(path, []).append(pos)
        self.keys = {path: old.get(path) or normalize(basename(path)) for path in self.locations}
        self.endResetModel()
        return True

    def update_track(self, path, track):
        if path not in self.locations:
            return
        if track:
            self.keys[path] = normalize(" ".join((basename(path), track.title, track.artist, track.album)))
        for pos in self.locations[path]:
            idx = self.index(pos)
            self.dataChanged.emit(idx, idx, [SEARCH, PATH.value])

    def classify(self):
        if self.probing or not self.locations:
            return
        self.probing = True
        token = self.cancel
        paths = [path for path in self.locations if Path(path).suffix.lower() not in AUDIO_ONLY]
        if not paths:
            return

        def run():
            batch = {}
            for path in paths:
                if token.is_set():
                    return
                batch[path] = video_stream(path)
                if len(batch) == 12 or path == paths[-1]:
                    try:
                        self.classified.emit(token, batch)
                    except RuntimeError:
                        return
                    batch = {}

        QThreadPool.globalInstance().start(run)

    def receive_types(self, token, batch):
        if token is self.cancel and not token.is_set():
            self.video.update(batch)
            for path in batch:
                for pos in self.locations[path]:
                    idx = self.index(pos)
                    self.dataChanged.emit(idx, idx, [SEARCH])

    def index_local(self, known):
        self.indexing = True
        pending = []
        for path in self.locations:
            if path in known:
                self.update_track(path, known[path])
            elif self.keys[path] == normalize(basename(path)):
                pending.append(path)
        if not pending:
            return
        token = self.cancel

        def run():
            batch = {}
            for path in pending:
                if token.is_set():
                    return
                track = read_track(path, (), metadata_only=True)
                batch[path] = normalize(" ".join((basename(path), track.title, track.artist, track.album)))
                if len(batch) == 64 or path == pending[-1]:
                    try:
                        self.indexed.emit(token, batch)
                    except RuntimeError:
                        return
                    batch = {}

        QThreadPool.globalInstance().start(run)

    def _receive(self, token, batch):
        if token is self.cancel and not token.is_set():
            changed = sorted(pos for path, key in batch.items() if self.keys[path] != key
                             for pos in self.locations[path])
            self.keys.update(batch)
            if changed:
                start = end = changed[0]
                for pos in changed[1:]:
                    if pos != end + 1:
                        self.dataChanged.emit(self.index(start), self.index(end), [SEARCH])
                        start = pos
                    end = pos
                self.dataChanged.emit(self.index(start), self.index(end), [SEARCH])


class Filter(QSortFilterProxyModel):
    def __init__(self, source):
        super().__init__(source)
        self.words = ()
        self.extensions = None
        self.setSourceModel(source)
        self.setFilterRole(SEARCH)

    def search(self, text):
        self.words = tuple(normalize(text).split())
        self.invalidateFilter()

    def filterAcceptsRow(self, row, parent):
        if self.extensions:
            model = self.sourceModel()
            model.classify()
            path = model.rows[row][1]
            suffix = Path(path).suffix.lower()
            if suffix not in AUDIO_ONLY and path not in model.video:
                return False
            kind = model.video.get(path)
            if kind is None:
                if suffix not in self.extensions:
                    return False
            elif kind != (".mp4" in self.extensions):
                return False
        if not self.words:
            return True
        source = self.sourceModel()
        key = source.keys[source.rows[row][1]]
        return all(word in key for word in self.words)


class TrackView(QListView):
    def __init__(self, panel):
        super().__init__(panel)
        self.panel = panel
        self.setSelectionMode(self.SelectionMode.ExtendedSelection)
        self.setDragDropMode(self.DragDropMode.DragDrop)
        self.setDefaultDropAction(Qt.DropAction.CopyAction)
        self.setDragEnabled(True)
        self.setAcceptDrops(True)
        self.setDropIndicatorShown(True)
        self.setUniformItemSizes(True)
        self.setMouseTracking(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollMode(self.ScrollMode.ScrollPerPixel)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(panel.context_menu)

    def startDrag(self, actions):
        pairs = self.panel.selected()
        if not pairs:
            return
        drag = QDrag(self)
        mime = QMimeData()
        token = uuid4().hex.encode()
        mime.setData(MIME, token)
        self.panel.drag = (token, self.panel.destination(), self.panel.tracks.rows, pairs)
        drag.setMimeData(mime)
        try:
            drag.exec(Qt.DropAction.CopyAction)
        finally:
            self.panel.drag = None

    def dragEnterEvent(self, event):
        self.panel.accept_drag(event)

    def dragMoveEvent(self, event):
        self.panel.accept_drag(event)
        point = event.position().toPoint()
        bar = self.verticalScrollBar()
        if point.y() < 18:
            bar.setValue(bar.value() - 10)
        elif point.y() > self.height()-18:
            bar.setValue(bar.value() + 10)

    def dropEvent(self, event):
        point = event.position().toPoint()
        idx = self.indexAt(point)
        before = len(self.panel.tracks.rows)
        if idx.isValid():
            before = self.panel.proxy.mapToSource(idx).row()
            before += int(point.y() > self.visualRect(idx).center().y())
        self.panel.drop(event, self.panel.destination(), before)
