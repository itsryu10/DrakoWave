"""Per-file output choices for the SDR OpenGL surface and live audio telemetry."""
from language import tr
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
    try:
        result = subprocess.run(["pw-dump"], timeout=2, capture_output=True, check=True)
        endpoint = pipewire_sink(json.loads(result.stdout))
        if endpoint:
            return endpoint
    except (OSError, ValueError, TypeError, KeyError, AttributeError, subprocess.SubprocessError):
        pass
    return tr("Percorso fisico non verificato")


def pipewire_sink(objects):
    nodes = {obj["id"]: obj.get("info", {}) for obj in objects
             if obj.get("type") == "PipeWire:Interface:Node"}
    clients = {obj["id"] for obj in objects if obj.get("type") == "PipeWire:Interface:Client"
               and str(obj.get("info", {}).get("props", {}).get("application.process.id")) == str(os.getpid())}
    streams = {key for key, node in nodes.items() if node.get("props", {}).get("client.id") in clients}
    targets = {obj["info"]["input-node-id"] for obj in objects
               if obj.get("type") == "PipeWire:Interface:Link"
               and obj.get("info", {}).get("output-node-id") in streams
               and obj["info"].get("state") == "active"}
    if len(targets) != 1:
        return
    sink = nodes.get(targets.pop(), {})
    props = sink.get("props", {})
    if props.get("media.class") != "Audio/Sink":
        return
    formats = sink.get("params", {}).get("Format", [])
    active = formats[0] if formats else {}
    return " · ".join(str(x) for x in (props.get("node.description") or props.get("node.name"),
                                       active.get("format"), active.get("rate"),
                                       active.get("position")) if x is not None)


def desktop_hdr(name):
    if name:
        try:
            result = subprocess.run(["kscreen-doctor", "-j"], timeout=2, capture_output=True, check=True)
            for output in json.loads(result.stdout)["outputs"]:
                if output["name"] == name and type(output.get("hdr")) is bool:
                    return "attivo" if output["hdr"] else "disattivato"
        except (OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError):
            pass
    return "n/d"
