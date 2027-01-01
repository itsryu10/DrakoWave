"""Read-only live mpv telemetry. Renderer target is not a display measurement."""
from language import tr
from PyQt6.QtCore import QTimer, QThreadPool, pyqtSignal
from PyQt6.QtWidgets import QDialog, QVBoxLayout, QPlainTextEdit
from media_kind import technical_info


def hdr(stream):
    side = stream.get("side_data_list", [])
    labels = [str(x.get("side_data_type", "")) for x in side]
    transfer = stream.get("color_transfer")
    modes = []
    for entry in side:
        if "dv_profile" in entry:
            modes.append(tr("Dolby Vision profilo ") + str(entry["dv_profile"])
                         + tr(" · compatibilità BL ")
                         + str(entry.get("dv_bl_signal_compatibility_id", tr("n/d"))))
    if any("2094-40" in label or "HDR10+" in label for label in labels):
        modes.append("HDR10+")
    if transfer == "smpte2084":
        modes.append("PQ" + (tr(" · metadati statici HDR10") if any("Mastering display" in label for label in labels) else ""))
    elif transfer == "arib-std-b67":
        modes.append("HLG")
    return " / ".join(modes) or transfer or tr("n/d")


def describe(p, info, renderer=None):
    def get(key):
        try:
            return getattr(p, key)
        except Exception:
            return None

    def show(*values):
        return " · ".join(tr("n/d") if x is None else f"{x:.4f}".rstrip("0").rstrip(".") if isinstance(x, float) else str(x) for x in values)

    def params(name):
        data = get(name)
        return data if isinstance(data, dict) else {}

    video = info.get("video", {})
    audio = info.get("audio", {})
    v = params("video_params")
    decoded = params("video_dec_params")
    target = params("video_target_params")
    a = params("audio_params")
    out = params("audio_out_params")
    lines = [tr("Contenitore   ") + show(info.get("format_name") or get("file_format"))]
    if v or video:
        hw = get("hwdec_current")
        transfer = v.get("gamma")
        destination = target.get("gamma")
        mode = tr("n/d")
        if transfer and destination:
            mode = f"{transfer} → {destination}"
            if transfer in ("pq", "hlg") and destination in ("bt.1886", "srgb", "gamma2.2"):
                mode += " · HDR → SDR"
        lines += ["", "VIDEO", tr("Codec / dimensioni / FPS   ") + show(get("video_format"), get("width"), get("height"), get("container_fps")),
                  tr("Pixel / bit / primarie / matrice   ") + show(video.get("pix_fmt") or v.get("pixelformat"), video.get("depth") or video.get("bits_per_raw_sample") or v.get("plane-depth"), v.get("primaries"), v.get("colormatrix")),
                  tr("Segnale sorgente   ") + hdr(video),
                  tr("Decoder (pixel / curva)   ") + show(decoded.get("pixelformat"), decoded.get("gamma")),
                  "Renderer   " + show(get("current_vo"), renderer or "OpenGL" if get("current_vo") == "libmpv" else None),
                  tr("Filtri video   ") + show(", ".join(f.get("name", "") for f in get("vf") or []) or tr("nessuno")),
                  tr("Conversione   ") + mode,
                  tr("Obiettivo renderer (primarie / curva)   ") + show(target.get("primaries"), destination), tr("Tone mapping configurato   ") + show(get("tone_mapping")),
                  "hwdec   " + show(get("hwdec")),
                  "hwdec-current   " + show(hw),
                  "video-codec   " + show(get("video_codec")),
                  tr("Decodifica   ") + show("software" if hw == "no" else hw),
                  tr("Persi (decoder / uscita)   ") + show(get("decoder_frame_drop_count"), get("frame_drop_count")),
                  tr("Scarto A/V (s)   ") + show(get("avsync"))]
    if a or audio:
        src, dst = a.get("samplerate"), out.get("samplerate")
        rate = tr("n/d") if not src or not dst else (tr("sì") if src != dst else tr("stessa frequenza"))
        tracks = get("track_list") or []
        selected = next((t for t in tracks if t.get("type") == "audio" and t.get("selected")), {})
        first = selected.get("ff-index") == audio.get("index")
        bits = audio.get("bits_per_raw_sample") or audio.get("bits_per_sample") if first else None
        lines += ["", "AUDIO", tr("Codec / bit sorgente   ") + show(get("audio_codec_name"), bits or None),
                  tr("Decodificato (canali / Hz / formato)   ") + show(a.get("channels"), src, a.get("format")),
                  tr("Uscita mpv (canali / Hz / formato)   ") + show(out.get("channels"), dst, out.get("format")),
                  tr("Cambio frequenza in mpv   ") + rate,
                  tr("Backend / dispositivo selezionato   ") + show(get("current_ao"), get("audio_device"))]
        if str(get("audio_codec_name")).startswith("dsd") and out.get("format"):
            lines.append(tr("DSD decodificato in PCM · uscita DSD nativa non verificata"))
    lines += ["", tr("Dati fino al renderer e all’uscita di mpv. Display, mixer e DAC non misurati.")]
    return "\n".join(lines)


class Diagnostics(QDialog):
    ready = pyqtSignal(object, object)

    def __init__(self, win):
        super().__init__(win)
        self.win = win
        self.setWindowTitle(tr("DrakoWave · Diagnostica multimediale"))
        self.resize(760, 550)
        self.body = QPlainTextEdit()
        self.body.setReadOnly(True)
        QVBoxLayout(self).addWidget(self.body)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh)
        self.ready.connect(self.receive)
        self.desktop = None, tr("n/d")
        self.endpoint = ""
        self.polling = False
        self.endpoint_ready.connect(self.update_endpoint)
        self.generation = None
        self.info = {}

    def showEvent(self, event):
        super().showEvent(event)
        self.refresh()
        self.timer.start(1000)

    def hideEvent(self, event):
        self.timer.stop()
        super().hideEvent(event)

    def receive(self, generation, info):
        if generation == self.generation:
            self.info = info

    endpoint_ready = pyqtSignal(object)

    def update_endpoint(self, result):
        self.endpoint, self.desktop = result
        self.polling = False

    def refresh(self):
        w = self.win
        if w._closing or not w._loaded or not w.queue.current:
            self.body.setPlainText(tr("Nessuna riproduzione"))
            return
        if self.generation != w._generation:
            self.generation = generation = w._generation
            path = w.queue.current.path
            self.info = {}

            def read():
                try:
                    self.ready.emit(generation, technical_info(path))
                except RuntimeError:
                    pass

            QThreadPool.globalInstance().start(read)
        if not self.polling:
            self.polling = True
            from output_policy import sink_details, desktop_hdr
            name = w.video.screen().name() if w._playing_video else None

            def poll():
                try:
                    self.endpoint_ready.emit((sink_details(), (name, desktop_hdr(name))))
                except RuntimeError:
                    pass

            QThreadPool.globalInstance().start(poll)
        text = describe(w.p, self.info, getattr(w.vw, "gl_renderer", None)) + tr("\nSink audio   ") + self.endpoint
        if w._playing_video:
            screen = w.video.screen()
            hdr_state = self.desktop[1] if self.desktop[0] == screen.name() else tr("n/d")
            text += f"\nDisplay   {screen.name()} · {screen.refreshRate():.2f} Hz · HDR KDE {hdr_state}{tr(' · superficie video SDR')}"
        if self.body.toPlainText() != text:
            scroll = self.body.verticalScrollBar()
            pos = scroll.value()
            self.body.setPlainText(text)
            scroll.setValue(pos)
