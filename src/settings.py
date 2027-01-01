"""Preferences shared by all views."""
from language import tr
import json
import logging
from tempfile import NamedTemporaryFile
from pathlib import Path

from themes import THEMES, LEGACY


def read(path):
    try:
        data = json.loads(path.read_text())
        if isinstance(data, dict):
            return data
    except FileNotFoundError:
        return {}
    except (OSError, ValueError) as error:
        logging.warning(tr("Impostazioni non leggibili: %s"), error)
    return {}


def theme(data):
    if not isinstance(data.get("appearance"), dict):
        data["appearance"] = {}
    key = data.get("theme")
    if not isinstance(key, str):
        return "vetro"
    if key in LEGACY:
        key, shell, accent, alpha = LEGACY[key]
        data.setdefault("appearance", {}).setdefault(key, dict(shell=shell, accent=accent, alpha=alpha))
    return key if key in THEMES else "vetro"


def save(path, key, value):
    update(path, {key: value})


def update(path, changes):
    try:
        data = read(path)
        if all(key in data and data[key] == value for key, value in changes.items()):
            return
        data.update(changes)
        path.parent.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(dir=path.parent, mode="w", delete=False) as out:
            json.dump(data, out, indent=2)
        Path(out.name).replace(path)
    except OSError as error:
        logging.warning(tr("Salvataggio impostazioni fallito: %s"), error)
