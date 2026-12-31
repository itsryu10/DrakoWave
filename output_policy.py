"""Per-file output choices for the SDR OpenGL surface and live audio telemetry."""
import json
import os
import subprocess

DOVI_SDR = ("lavfi=[libplacebo=apply_dolbyvision=1:colorspace=bt709:"
            "color_primaries=bt709:color_trc=bt709:format=yuv420p10le]")


def video_options(info):
    stream = info.get("video", {})
    if not stream:
        return ""
    options = ["loop-file=no"]
    if any(entry.get("dv_profile") in (5, 7, 8)
           for entry in stream.get("side_data_list", [])):
        # libmpv's embedded OpenGL path has no negotiated HDR swapchain.
        # Keep frame side data through software decode for libplacebo.
        options.extend(["hwdec=no", "vf=" + DOVI_SDR])
    if stream.get("color_transfer") in ("smpte2084", "arib-std-b67") or len(options) > 1:
        options.extend(["target-prim=bt.709", "target-trc=bt.1886"])
    return ",".join(options)


def sink_details():
    """Only identify an endpoint when this process has an unambiguous stream."""
    def query(kind):
        result = subprocess.run(["pactl", "-f", "json", "list", kind],
                                timeout=2, capture_output=True, check=True)
        return json.loads(result.stdout)
    try:
        ids = {x["sink"] for x in query("sink-inputs")
               if x.get("properties", {}).get("application.process.id") == str(os.getpid())}
        if len(ids) == 1:
            for sink in query("sinks"):
                if sink["index"] in ids:
                    return " · ".join([sink["description"], sink["sample_specification"],
                                       ", ".join(sink["formats"])])
    except (OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError):
        pass
    return "Percorso fisico non verificato"
