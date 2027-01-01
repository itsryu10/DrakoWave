"""DrakoWave artwork shared by window, menu and tray."""
from pathlib import Path
from PyQt6.QtGui import QIcon

ROOT = Path(__file__).resolve().parent.parent / "assets"


def application_icon():
    icon = QIcon()
    for size in (16, 24, 32, 48, 64, 128, 256, 512):
        icon.addFile(str(ROOT / "icons" / f"{size}.png"))
    return icon if not icon.isNull() else QIcon(str(ROOT / "icons" / "512.png"))


def logo():
    return QIcon(str(ROOT / "icons" / "512.png"))
