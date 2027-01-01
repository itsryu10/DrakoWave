"""DrakoWave playlist storage. Only paths are shared between playlists."""
from language import tr
import json
from pathlib import Path
from tempfile import NamedTemporaryFile
from uuid import uuid4


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile("w", dir=path.parent, encoding="utf-8", delete=False) as out:
        temp = Path(out.name)
        try:
            json.dump(data, out, ensure_ascii=False, indent=2)
            out.close()
            temp.replace(path)
        finally:
            temp.unlink(missing_ok=True)


def validate_tracks(entry):
    if not isinstance(entry, dict) or not isinstance(entry.get("items"), list):
        raise ValueError(tr("Elenco dei brani non valido"))
    items = entry["items"]
    if not all(isinstance(item, str) for item in items):
        raise ValueError(tr("Percorso non valido"))
    index = entry.get("idx", 0)
    if type(index) is not int:
        raise ValueError(tr("Indice non valido"))
    entry["idx"] = min(max(index, 0), len(items) - 1)


class Library:
    def __init__(self, directory):
        self.path = directory / "playlists.json"
        self.legacy = directory / "playlist.json"
        self.entries = {}
        self.create("Playlist 1")
        self.writable = False

    @property
    def current(self):
        return self.entries[self.active]

    def load(self):
        self.writable = False
        try:
            self.read_archive(self.path.read_bytes())
        except FileNotFoundError:
            try:
                legacy = self.legacy.read_bytes()
            except FileNotFoundError:
                legacy = b'{"items":[]}'
            self.read_archive(legacy, legacy=True)
            self.writable = True
            self.save()
            return
        self.writable = True

    def read_archive(self, raw, legacy=False):
        """Decode a snapshot without creating or replacing any files."""
        def unique(pairs):
            obj = dict(pairs)
            if len(obj) != len(pairs):
                raise ValueError(tr("Chiave JSON duplicata"))
            return obj

        data = json.loads(raw.decode("utf-8"), object_pairs_hook=unique)
        if legacy:
            validate_tracks(data)
            self.current.update(items=data["items"], idx=data["idx"])
            return
        if not isinstance(data, dict) or type(data.get("version")) is not int or data["version"] != 1:
            raise ValueError(tr("Formato archivio non supportato"))
        entries, active = data.get("playlists"), data.get("active")
        if not isinstance(entries, dict) or not isinstance(active, str) or active not in entries:
            raise ValueError(tr("Playlist attiva non valida"))
        for entry in entries.values():
            validate_tracks(entry)
            if not isinstance(entry.get("name"), str) or not entry["name"].strip():
                raise ValueError(tr("Nome playlist non valido"))
        self.entries, self.active = entries, active

    def save(self):
        if not self.writable:
            raise ValueError(tr("Archivio non caricato. Salvataggio disabilitato per proteggere i dati."))
        write_json(self.path, {"version": 1, "active": self.active, "playlists": self.entries})

    def export(self, path):
        if path.resolve() in (self.path.resolve(), self.legacy.resolve()):
            raise ValueError(tr("Scegli un file diverso dagli archivi di DrakoWave."))
        write_json(path, {"items": self.current["items"], "idx": self.current["idx"]})

    def suggest(self, prefix="Playlist"):
        names = {entry["name"].casefold() for entry in self.entries.values()}
        number = 1
        while f"{prefix} {number}".casefold() in names:
            number += 1
        return f"{prefix} {number}"

    def checked_name(self, name, exclude=None):
        name = name.strip()
        if not name:
            raise ValueError(tr("Inserisci un nome."))
        if any(key != exclude and e["name"].casefold() == name.casefold()
               for key, e in self.entries.items()):
            raise ValueError(tr("Esiste già una playlist con questo nome."))
        return name

    def create(self, name=None, duplicate=False):
        name = self.checked_name(self.suggest() if name is None else name)
        source = self.current if duplicate else {"items": [], "idx": -1}
        self.active = str(uuid4())
        self.entries[self.active] = dict(name=name, items=source["items"].copy(), idx=source["idx"])

    def rename(self, name):
        self.current["name"] = self.checked_name(name, self.active)

    def delete(self):
        del self.entries[self.active]
        if self.entries:
            self.active = next(iter(self.entries))
        else:
            self.create()
