"""Local stream inspection. Cache by path and file revision."""
from functools import lru_cache
import json
from pathlib import Path
import subprocess

AUDIO_EXTS = set(".mp3 .flac .wav .ogg .oga .m4a .opus .aac .wma .alac .aif .aiff .aifc .ape .wv .dsd .dsf .dff .ac3 .eac3 .dts .mka .thd".split())
VIDEO_EXTS = set(".mp4 .mkv .avi .webm .mov .m4v .wmv .flv .mpeg .mpg .ts .mts .m2ts .vob .3gp .ogv".split())


@lru_cache(maxsize=8192)
def probe(path, stamp):
    try:
        result = subprocess.run(
            ["ffprobe", "-v", "error", "-protocol_whitelist", "file",
             "-show_entries", "format=format_name,duration:format_tags=album:stream=index,codec_type,codec_name,width,height,pix_fmt,color_transfer,color_primaries,bits_per_raw_sample,bits_per_sample,sample_rate,channels:stream_disposition=attached_pic,still_image,timed_thumbnails:stream_side_data",
             "-of", "json", "-i", path],
            capture_output=True, timeout=8, check=True)
        data = json.loads(result.stdout)
    except (ValueError, OSError, subprocess.SubprocessError):
        return {}
    info = data.get("format", {})
    for stream in data.get("streams", []):
        kind = stream.get("codec_type")
        if kind == "video" and any(stream.get("disposition", {}).values()):
            continue
        if kind in ("audio", "video"):
            info.setdefault(kind, stream)
    return info


def inspect_file(path):
    try:
        info = Path(path).stat()
    except OSError:
        return {}
    return probe(path, (info.st_size, info.st_mtime_ns))


def video_stream(path):
    info = inspect_file(path)
    if "video" in info:
        return True
    return False if "audio" in info else None


@lru_cache(maxsize=1)
def pixel_depths():
    try:
        result = subprocess.run(["ffprobe", "-v", "error", "-show_pixel_formats", "-of", "json"],
                                timeout=4, check=True, capture_output=True)
        return {fmt["name"]: fmt["components"][0]["bit_depth"]
                for fmt in json.loads(result.stdout)["pixel_formats"] if fmt.get("components")}
    except (OSError, KeyError, ValueError, subprocess.SubprocessError):
        return {}


def technical_info(path):
    info = inspect_file(path)
    if "video" not in info:
        return info
    stream = info["video"].copy()
    stream["depth"] = pixel_depths().get(stream.get("pix_fmt"))
    # Mastering data and dynamic metadata may be attached to frames only.
    try:
        result = subprocess.run(
            ["ffprobe", "-v", "error", "-protocol_whitelist", "file", "-threads", "2",
             "-select_streams", str(stream["index"]), "-read_intervals", "%+#4",
             "-show_entries", "frame_side_data=side_data_type", "-of", "json", "-i", path],
            capture_output=True, check=True, timeout=6)
        side = [entry for frame in json.loads(result.stdout).get("frames", [])
                for entry in frame.get("side_data_list", [])]
        stream["side_data_list"] = stream.get("side_data_list", []) + side
    except (OSError, ValueError, subprocess.SubprocessError):
        pass
    return dict(info, video=stream)
