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
        run.side_effect = [Mock(stdout="[]"), Mock(stdout=json.dumps([
            {"sink": 2, "properties": {"application.process.id": str(os.getpid())}}])),
            Mock(stdout=json.dumps([{"index": 2, "description": "DAC",
                                     "formats": ["pcm"], "sample_specification": "2ch"}]))]
        self.assertIn("non verificato", sink_details())
        self.assertEqual(sink_details(), "DAC · 2ch · pcm")
