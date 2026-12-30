"""Probe container streams off the GUI thread. FFmpeg V excludes attached art."""
from functools import lru_cache
from pathlib import Path
import subprocess


@lru_cache(maxsize=8192)
def probe(path, stamp):
    try:
        result = subprocess.run(
            ["ffprobe", "-v", "error", "-protocol_whitelist", "file",
             "-select_streams", "V", "-show_entries", "stream=index",
             "-of", "csv=p=0", "-i", path],
            capture_output=True, timeout=5, check=True)
        return bool(result.stdout.strip())
    except (OSError, subprocess.SubprocessError):
        return None


def video_stream(path):
    try:
        info = Path(path).stat()
    except OSError:
        return None
    return probe(path, (info.st_size, info.st_mtime_ns))
