"""Resolve python-mpv from the AppDir even when ldconfig has no system mpv."""
import ctypes.util
import sys
from pathlib import Path

original_find = ctypes.util.find_library
try:
    ctypes.util.find_library = lambda name: (
        str(Path(sys._MEIPASS) / "libmpv.so.2") if name == "mpv" else original_find(name))
    import mpv
finally:
    ctypes.util.find_library = original_find
