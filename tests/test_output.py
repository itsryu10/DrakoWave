from language import tr
import os
import unittest
from unittest.mock import patch, Mock
from output_policy import video_options, sink_details


class OutputTests(unittest.TestCase):
    def test_sdr_fallback(self):
        self.assertEqual(video_options({}), "")
        self.assertEqual(video_options({"video": {"index": 1}}), "loop-file=no")
        for curve in ("smpte2084", "arib-std-b67"):
            self.assertIn("bt.1886", video_options({"video": {"color_transfer": curve}}))
        opts = video_options({"video": {"side_data_list": [{"dv_profile": 5}]}})
        self.assertIn("apply_dolbyvision=1", opts)
        self.assertIn("hwdec=no", opts)

    @patch("output_policy.subprocess.run")
    def test_sink_identity(self, run):
        import json
        run.side_effect = [Mock(stdout="[]"), Mock(stdout="[]"), Mock(stdout=json.dumps([
            {"sink": 2, "properties": {"application.process.id": str(os.getpid())}}])),
            Mock(stdout=json.dumps([{"index": 2, "description": "DAC",
                                     "formats": ["pcm"], "sample_specification": "2ch"}]))]
        self.assertEqual(tr("Percorso fisico non verificato"), sink_details())
        self.assertEqual(sink_details(), "DAC · 2ch · pcm")

    def test_pipewire_link(self):
        from output_policy import pipewire_sink
        def obj(kind, key, **info):
            return dict(id=key, type="PipeWire:Interface:" + kind, info=info)
        graph = [obj("Client", 1, props={"application.process.id": os.getpid()}),
                 obj("Node", 2, props={"client.id": 1}),
                 obj("Node", 3, props={"media.class": "Audio/Sink", "node.description": "DAC"}),
                 obj("Link", 4, **{"output-node-id": 2, "input-node-id": 3, "state": "active"})]
        self.assertEqual(pipewire_sink(graph), "DAC")
        self.assertIsNone(pipewire_sink(graph[:-1]))

    def test_disconnect_uses_pcm(self):
        from engine import PlaybackMixin
        w = Mock(_closing=False, prefs={"audio_device": "dac", "audio_spdif": "ac3"})
        w.p.audio_device = "dac"
        PlaybackMixin._route_audio(w, [{"name": "auto"}])
        self.assertEqual((w.p.audio_device, w.p.audio_spdif), ("auto", ""))
        PlaybackMixin._route_audio(w, [{"name": "dac"}])
        self.assertEqual((w.p.audio_device, w.p.audio_spdif), ("dac", "ac3"))

    def test_requested_and_active_decoder_are_distinct(self):
        from diagnostics import describe
        from types import SimpleNamespace
        p = SimpleNamespace(current_vo="libmpv", hwdec="auto-safe")
        for backend in ("nvdec", "vaapi", "no"):
            p.hwdec_current = backend
            report = describe(p, {"video": {"index": 1}}, "test GPU")
            self.assertIn("test GPU", report)
            self.assertIn("hwdec   auto-safe", report)
            self.assertIn("hwdec-current   " + backend, report)
            if backend == "no":
                self.assertIn("software", report)

    def test_loadfile_api(self):
        from engine import load_options
        for count, expected in ((3, ("hwdec=no",)), (4, (-1, "hwdec=no"))):
            commands = [{"name": "loadfile", "args": [{}] * count}]
            self.assertEqual(load_options(commands, "hwdec=no"), expected)
            self.assertEqual(load_options(commands, ""), ())
