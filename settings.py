"""Preferences shared by all views."""
import json
import logging
from tempfile import NamedTemporaryFile
from pathlib import Path

from themes import THEMES


def read(path):
    try:
        data = json.loads(path.read_text())
        if isinstance(data, dict):
            return data
    except FileNotFoundError:
        return {}
    except (OSError, ValueError) as error:
        logging.warning("Impostazioni non leggibili: %s", error)
    return {}


def theme(data):
    key = data.get("theme")
    return key if isinstance(key, str) and key in THEMES else "draco_default"


def save(path, key, value):
    try:
        data = read(path)
        if key in data and data[key] == value:
            return
        data[key] = value
        path.parent.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(dir=path.parent, mode="w", delete=False) as out:
            json.dump(data, out, indent=2)
        Path(out.name).replace(path)
    except OSError as error:
        logging.warning("Salvataggio impostazioni fallito: %s", error)
