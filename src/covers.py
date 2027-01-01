"""Artwork lookup. Only the GUI thread owns the cache and scheduling queues."""
from language import tr
import base64
import hashlib
import json
import logging
import re
import time
from collections import OrderedDict
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from tempfile import NamedTemporaryFile
from threading import Event, Lock
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from mutagen import File as MutagenFile
from mutagen.flac import Picture
from PIL import Image, ImageOps
from PyQt6.QtCore import QObject, QTimer, QThreadPool, pyqtSignal
from PyQt6.QtGui import QImage

CACHE = Path.home() / ".cache/drakowave/covers"
LIMIT = 8 * 1024 * 1024
UNKNOWN = "Artista sconosciuto"


_reported = set()
_report_lock = Lock()


def _diagnose(stage, error):
    # Exception messages and tracebacks may contain filenames or private tags.
    key = (stage, type(error).__name__)
    with _report_lock:
        if key in _reported:
            return
        _reported.add(key)
    logging.getLogger(__name__).warning(tr("Copertine: %s (%s)"), *key)


@dataclass
class Track:
    title: str
    artist: str = UNKNOWN
    album: str = ""
    seconds: float = 0
    image: QImage | None = None
    query: tuple = ()
    retry_at: float = 0


def decode(source):
    try:
        with Image.open(source) as im:
            if im.width * im.height > 24000000:
                return None
            im.thumbnail((768, 768))
            rgb = ImageOps.fit(im.convert("RGB"), (250, 250))
            return QImage(rgb.tobytes(), 250, 250, 750, QImage.Format.Format_RGB888).copy()
    except FileNotFoundError:
        return None
    except Exception as error:
        _diagnose(tr("decodifica"), error)
        return None


def embedded(audio, tags):
    # Vorbis comments iterate over pairs. Keep native pictures independent of ID3.
    try:
        for pic in sorted(getattr(audio, "pictures", ()), key=lambda p: p.type != 3):
            yield pic.data
    except Exception as error:
        _diagnose("FLAC", error)
    try:
        frames = (tags[k] for k in tags.keys() if k.startswith("APIC"))
        for pic in sorted(frames, key=lambda p: p.type != 3):
            yield pic.data
    except Exception as error:
        _diagnose("APIC", error)
    for data in tags.get("covr", []):
        yield bytes(data)
    for block in tags.get("metadata_block_picture", []):
        try:
            yield Picture(base64.b64decode(block)).data
        except Exception as error:
            _diagnose("Vorbis", error)


def local_cover(path, album, extensions):
    def named(stem):
        for suffix in (".jpg", ".jpeg", ".png", ".webp"):
            candidate = path.parent / (stem + suffix)
            if candidate.is_file():
                image = decode(candidate)
                if image is not None:
                    return image

    image = named(path.stem)
    if image is not None:
        return image
    # Generic names are unsafe in loose collections.
    for name in ("cover", "folder", "front", "artwork", "album"):
        image = named(name)
        if image is not None:
            if not album or album.casefold() != path.parent.name.casefold():
                if any(p != path and p.suffix.lower() in extensions for p in path.parent.iterdir()):
                    return None
            return image


def cache_file(query):
    key = hashlib.sha256(json.dumps(query).encode()).hexdigest()
    return CACHE / (key + ".img")


def read_track(filename, extensions, *, metadata_only=False):
    path = Path(filename)
    track = Track(path.stem)
    audio, tags = None, {}
    try:
        audio = MutagenFile(filename, easy=False)
        tags = getattr(audio, "tags", None) or {}

        def tag(*keys):
            for key in keys:
                try:
                    value = tags[key]
                except (KeyError, ValueError):
                    # Vorbis rejects non-ASCII MP4 keys such as ©nam.
                    continue
                return str(value[0] if isinstance(value, list) else value).strip()
            return ""

        track.title = tag("TIT2", "title", "©nam", "Title") or path.stem
        artist = tag("TPE1", "artist", "©ART", "Author")
        track.artist = artist or UNKNOWN
        track.album = tag("TALB", "album", "©alb", "WM/AlbumTitle")
        track.seconds = getattr(getattr(audio, "info", None), "length", 0)
        query = (tag("TPE2", "albumartist", "aART") or artist, track.album)
        if all(s and len(s) <= 160 and s.isprintable() and not re.search(r"[/\\:]", s) for s in query):
            track.query = tuple(s.casefold() for s in query)
    except Exception as error:
        _diagnose(tr("metadati"), error)
    if metadata_only:
        return track
    try:
        for data in embedded(audio, tags):
            track.image = decode(BytesIO(data))
            if track.image is not None:
                break
    except Exception as error:
        _diagnose(tr("immagini incorporate"), error)
    try:
        if track.image is None:
            track.image = local_cover(path, track.album, extensions)
        if track.image is None and track.query:
            track.image = decode(cache_file(track.query))
    except OSError as error:
        _diagnose(tr("lettura locale"), error)
    return track


def fetch(url):
    request = Request(url, headers={"User-Agent": "DrakoWave/0.2.3-rc2 (desktop media player)"})
    with urlopen(request, timeout=5) as response:
        data = response.read(LIMIT + 1)
        if len(data) > LIMIT:
            raise ValueError("Oversized artwork response")
        return data


class Archive:
    def __init__(self):
        self.after = 0

    def lookup(self, query, cancelled):
        try:
            artist, album = query
            escape = lambda s: s.replace('"', r'\"')
            params = urlencode(dict(query=f'artist:"{escape(artist)}" AND release:"{escape(album)}"', fmt="json", limit=10))
            if cancelled.wait(max(0, self.after - time.monotonic())):
                return None
            self.after = time.monotonic() + 1.1
            result = json.loads(fetch("https://musicbrainz.org/ws/2/release/?" + params))
            groups = {}
            for release in result["releases"]:
                credit = "".join(c["name"] + c.get("joinphrase", "") for c in release["artist-credit"])
                if credit.casefold() == artist and release["title"].casefold() == album:
                    groups.setdefault(release["release-group"]["id"], release["id"])
            if len(groups) != 1 or cancelled.is_set():
                return None
            ident = next(iter(groups.values()))
            if not re.fullmatch(r"[a-fA-F0-9-]{36}", ident):
                return None
            data = fetch(f"https://coverartarchive.org/release/{ident}/front-250")
            image = decode(BytesIO(data))
            if image is not None and not cancelled.is_set():
                try:
                    CACHE.mkdir(parents=True, exist_ok=True)
                    with NamedTemporaryFile(dir=CACHE, delete=False) as tmp:
                        tmp.write(data)
                    Path(tmp.name).replace(cache_file(query))
                except OSError:
                    pass
                return image
        except HTTPError as exc:
            if exc.code != 404:
                self.after = time.monotonic() + 60
        except Exception:
            self.after = time.monotonic() + 30
        return None


def remember(mapping, key, value, limit):
    mapping[key] = value
    mapping.move_to_end(key)
    if len(mapping) > limit:
        mapping.popitem(last=False)


class Covers(QObject):
    changed = pyqtSignal(str)
    finished = pyqtSignal(bool, object, object, object)

    def __init__(self, parent, extensions, online=False):
        super().__init__(parent)
        self.extensions = extensions
        self.online = online
        self.cancelled = Event()
        self.archive = Archive()
        self.custom = {}
        self.tracks = OrderedDict()
        self.results = OrderedDict()
        self.pending = [OrderedDict(), OrderedDict()]
        self.active = [None, None]
        self.current = None
        self.finished.connect(self.complete)
        self.scroll_timer = QTimer(self)
        self.scroll_timer.setSingleShot(True)
        self.scroll_timer.timeout.connect(lambda: self.start(True))

    def scrolled(self):
        # Drop offscreen work. The next paint requests the visible rows again.
        self.pending[0].clear()
        self.pending[1].clear()
        self.scroll_timer.start(250)
        if self.current:
            self.get(self.current)

    def enable(self, enabled):
        self.online = enabled
        self.cancelled.set()
        self.cancelled = Event()
        self.pending[1].clear()
        if enabled and self.current:
            self.get(self.current)

    def get(self, path):
        track = self.tracks.get(path)
        if track and track.image is None and track.retry_at and time.monotonic() >= track.retry_at:
            del self.tracks[path]
            track = None
        if track is None:
            self.enqueue(False, path)
        else:
            self.tracks.move_to_end(path)
            if self.online and track.image is None and track.query and ("track", path) not in self.custom:
                result = self.results.get(track.query)
                if result and (result[0] is not None or result[1] > time.monotonic()):
                    track.image = result[0]
                else:
                    self.enqueue(True, track.query)
        return track

    def enqueue(self, remote, key):
        if self.active[remote] != key:
            remember(self.pending[remote], key, None, 64)
            self.start(remote)

    def start(self, remote):
        queue = self.pending[remote]
        if self.active[remote] is not None or not queue:
            return
        current = self.tracks.get(self.current)
        priority = (current.query if current else ()) if remote else self.current
        if remote and self.scroll_timer.isActive() and priority not in queue:
            return
        key = priority if priority in queue else next(reversed(queue))
        del queue[key]
        self.active[remote] = key
        token = self.cancelled

        def run():
            try:
                value = self.archive.lookup(key, token) if remote else read_track(key, self.extensions)
            except Exception as error:
                _diagnose("worker", error)
                value = None if remote else Track(Path(key).stem)
            try:
                self.finished.emit(remote, key, value, token)
            except RuntimeError:
                pass  # Window already destroyed.

        QThreadPool.globalInstance().start(run)

    def complete(self, remote, key, value, token):
        self.active[remote] = None
        if remote:
            if not token.is_set():
                remember(self.results, key, (value, time.monotonic() + 600), 64)
                if value is not None:
                    for path, track in list(self.tracks.items()):
                        if track.query == key and track.image is None:
                            track.image = value
                            self.changed.emit(path)
            elif self.online:
                self.changed.emit(self.current or "")
        else:
            if self.current in self.tracks:
                self.tracks.move_to_end(self.current)
            if value.image is None:
                value.retry_at = time.monotonic() + 600
            remember(self.tracks, key, value, 128)
            self.changed.emit(key)
        self.start(remote)
