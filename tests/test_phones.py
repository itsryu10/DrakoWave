from language import tr
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from phones import Phones, ios_device, mounts


class PhoneTests(unittest.TestCase):
    def setUp(self):
        self.manager = Phones()
        self.manager.runtime = Path(self.enterContext(TemporaryDirectory()))
        self.devices = {("mtp", "usb", "1"): "Android"}
        self.table = {}
        self.enterContext(patch("phones.shutil.which", return_value=None))
        self.enterContext(patch("phones.usb", return_value=self.devices))
        self.enterContext(patch("phones.mounts", side_effect=lambda: self.table.copy()))
        self.command = self.enterContext(patch("phones.command", side_effect=self.run_helper))
        self.ro = True
        self.addCleanup(self.manager.close)

    def run_helper(self, *args):
        if args[0] in ("mtpfs", "ifuse"):
            self.assertEqual(args[-2:], ("-o", "ro,nosuid,nodev,noexec"))
            self.table[Path(args[-3])] = ("12", "mtp" if args[0]=="mtpfs" else "ios", self.ro)
        else:
            self.assertEqual(args[-2], "-uz")
            del self.table[Path(args[-1])]

    def test_disconnect(self):
        roots, _ = self.manager.poll()
        self.assertEqual(len(roots), 1)
        self.manager.poll()
        self.assertEqual(self.command.call_count, 1)
        self.devices.clear()
        self.assertEqual(self.manager.poll(), ((), ()))
        self.assertFalse(roots[0].exists())
        self.assertFalse(self.table)

    def test_reuse(self):
        root = self.manager.runtime / "Other mount"
        root.mkdir()
        self.table[root] = ("10", "mtp", False)
        self.assertEqual(self.manager.poll()[0], (root,))
        self.manager.close()
        self.command.assert_not_called()

    def test_replaced_mount(self):
        path, = self.manager.poll()[0]
        self.table[path] = ("88", "mtp", True)
        self.manager.close()
        self.assertIn(path, self.table)
        self.assertEqual(self.command.call_count, 1)

    def test_reject_writable_and_retry(self):
        self.ro = False
        self.assertFalse(self.manager.poll()[0])
        self.assertFalse(self.table)
        self.ro = True
        self.assertFalse(self.manager.poll()[0])
        self.assertTrue(self.manager.poll(True)[0])

    def test_ios_pairing(self):
        self.command.side_effect = ["id", subprocess.CalledProcessError(1, "validate"),
                                    "ok", "ok", "iPhone18,3"]
        self.assertEqual(ios_device(), ("id", "iPhone 17"))
        self.assertEqual(self.command.call_args_list[2].args[-1], "pair")

    def test_ios_mount_and_close(self):
        self.devices.clear()
        self.devices[("ios", "usb", "2")] = "iPhone"
        with patch("phones.ios_device", return_value=("id", "iPhone 17")):
            roots, names = self.manager.poll()
        self.assertEqual(names, ("iPhone 17",))
        self.assertEqual(self.command.call_args.args[:3], ("ifuse", "-u", "id"))
        self.manager.close()
        self.assertFalse(roots[0].exists())

    def test_kio(self):
        root = self.manager.runtime / "kio-fuse-test/mtp/phone"
        root.mkdir(parents=True)
        self.assertEqual(self.manager.poll()[0], (root,))
        self.manager.close()
        self.command.assert_not_called()

    def test_pairing_denied(self):
        self.devices.clear()
        self.devices[("ios", "usb", "2")] = "iPhone"
        denied = subprocess.CalledProcessError(1, "idevicepair")
        self.command.side_effect = ["id", denied, denied]
        self.assertFalse(self.manager.poll()[0])
        self.assertFalse(self.manager.owned)
        self.assertEqual(self.command.call_count, 3)

    def test_multiple(self):
        self.devices[("mtp", "usb2", "2")] = "Second"
        self.assertFalse(self.manager.poll()[0])
        self.command.assert_not_called()

    def test_mountinfo(self):
        with patch.object(Path, "read_text", return_value=r"12 1 0:42 / /mnt/My\040phone ro,nosuid - fuse.ifuse ifuse rw"):
            self.assertEqual(mounts()[Path("/mnt/My phone")], ("12", "ios", True))

    def test_android_names_require_vendor_and_known_model(self):
        from phones import android_model
        self.assertIn("Galaxy S24", android_model("04e8", "SM-S921B"))
        self.assertIn("Pixel 8", android_model("18d1", "Pixel 8"))
        self.assertNotIn("SM-", android_model("04e8", "SM-UNKNOWN"))
        self.assertNotIn("Pixel", android_model("ffff", "Pixel 8"))

    def test_apple_unknown_is_generic(self):
        self.command.side_effect = ["id", "ok", "iPhone99,7"]
        self.assertEqual(ios_device()[1], tr("Dispositivo iOS"))

    def test_two_iphones(self):
        self.devices.clear()
        self.devices.update({("ios", "a", "1"): "iPhone", ("ios", "b", "2"): "iPhone"})
        with patch("phones.attribute", side_effect=lambda key, field: key[1]), patch(
                "phones.ios_device", side_effect=lambda serial: (serial, {"a":"iPhone 17","b":"iPhone 16"}[serial])):
            roots, _ = self.manager.poll()
        self.assertEqual(len(roots), 2)
        self.assertEqual(len(set(self.manager.volumes.values())), 2)
        del self.devices["ios", "a", "1"]
        self.assertEqual(len(self.manager.poll()[0]), 1)
        self.assertIn("iPhone 16", next(iter(self.manager.volumes.values())))

    def test_stale_desktop_volume_does_not_block_reconnect(self):
        stale = self.manager.runtime / "stale"
        self.table[stale] = ("old", "mtp", True)
        root, = self.manager.poll()[0]
        self.assertNotEqual(stale, root)
        self.manager.close()
        self.assertIn(stale, self.table)
