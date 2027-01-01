from collections import Counter
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from threading import Event
import unittest
from unittest.mock import patch

from devices import media, protected


def box(tag, data):
    return (len(data)+8).to_bytes(4, "big") + tag + data


def sample(tag):
    data = box(b"stsd", bytes(4) + (1).to_bytes(4, "big") + box(tag, bytes(24)))
    for parent in (b"stbl", b"minf", b"mdia", b"trak", b"moov"):
        data = box(parent, data)
    return data


class DeviceMediaTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))

    def test_structural_protection(self):
        path = self.root / "test.m4a"
        for tag in (b"enca", b"drms", b"encv"):
            path.write_bytes(sample(tag))
            self.assertTrue(protected(path))
        path.write_bytes(box(b"mdat", sample(b"enca")))
        self.assertFalse(protected(path))

    def test_mixed_files(self):
        (self.root / "locked.m4p").write_bytes(sample(b"drms"))
        (self.root / "broken.m4p").write_bytes(b"bad")
        (self.root / "denied.m4a").touch()
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "anullsrc",
                        "-t", "0.1", "-f", "mp4", self.root / "plain.m4p"], check=True)
        counts = Counter()
        with patch("devices.os.access", side_effect=lambda p, mode: p.name != "denied.m4a"):
            rows = list(media([self.root], Event(), counts))
        self.assertEqual(len(rows), 1)
        self.assertEqual(Path(rows[0][1]).name, "plain.m4p")
        self.assertEqual(counts, Counter(access=1, protected=1, unsupported=1))

    def test_cancel(self):
        token = Event()
        token.set()
        (self.root / "test.wav").touch()
        with patch("devices.inspect_file") as probe:
            self.assertEqual(list(media([self.root], token)), [])
            probe.assert_not_called()

    def test_non_interactive_never_installs(self):
        for name in ("pacman", "sudo"):
            script = self.root / name
            script.write_text("#!/bin/sh\nexit 99\n")
            script.chmod(0o755)
        result = subprocess.run(["/bin/sh", "packaging/phone-dependencies.sh"], stdin=subprocess.DEVNULL,
                                env={"PATH": str(self.root)}, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0)
        self.assertIn("extra/ifuse", result.stderr)
        self.assertIn("extra/mtpfs", result.stderr)
