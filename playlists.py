"""DracoWave playlist storage. Only paths are shared between playlists."""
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
        raise ValueError("Elenco dei brani non valido")
    items = entry["items"]
    if not all(isinstance(item, str) for item in items):
        raise ValueError("Percorso non valido")
    index = entry.get("idx", 0)
    if type(index) is not int:
        raise ValueError("Indice non valido")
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
            raw = self.path.read_text(encoding="utf-8")
        except FileNotFoundError:
            try:
                legacy = json.loads(self.legacy.read_text(encoding="utf-8"))
            except FileNotFoundError:
                legacy = {"items": []}
            validate_tracks(legacy)
            self.current.update(items=legacy["items"], idx=legacy["idx"])
            self.writable = True
            self.save()
            return

        data = json.loads(raw)
        if not isinstance(data, dict) or data.get("version") != 1:
            raise ValueError("Formato archivio non supportato")
        entries, active = data.get("playlists"), data.get("active")
        if not isinstance(entries, dict) or not isinstance(active, str) or active not in entries:
            raise ValueError("Playlist attiva non valida")
        for entry in entries.values():
            validate_tracks(entry)
            if not isinstance(entry.get("name"), str) or not entry["name"].strip():
                raise ValueError("Nome playlist non valido")
        self.entries, self.active = entries, active
        self.writable = True

    def save(self):
        if not self.writable:
            raise ValueError("Archivio non caricato. Salvataggio disabilitato per proteggere i dati.")
        write_json(self.path, {"version": 1, "active": self.active, "playlists": self.entries})

    def export(self, path):
        if path.resolve() in (self.path.resolve(), self.legacy.resolve()):
            raise ValueError("Scegli un file diverso dagli archivi di DracoWave.")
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
            raise ValueError("Inserisci un nome.")
        if any(key != exclude and e["name"].casefold() == name.casefold()
               for key, e in self.entries.items()):
            raise ValueError("Esiste già una playlist con questo nome.")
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
