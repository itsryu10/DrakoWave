from hashlib import sha256
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

import updates


class UpdateTests(unittest.TestCase):
    def test_normal_release_candidate(self):
        rc = dict(tag_name="v0.2.3-rc2", draft=False, prerelease=False)
        self.assertIsNone(updates.latest([rc], False))
        self.assertEqual(updates.latest([rc], True), rc)
        self.assertLess(updates.version("v0.2.3-beta-rc1"), updates.version(rc["tag_name"]))
        self.assertLess(updates.version(rc["tag_name"]), updates.version("v0.2.3"))

    def test_channels(self):
        stable = dict(tag_name="v0.2.0", draft=False, prerelease=False)
        beta = dict(tag_name="v0.3.0-beta", draft=False, prerelease=True)
        releases = [stable, beta, dict(beta, draft=True, tag_name="v9.0.0")]
        self.assertEqual(updates.latest(releases, False), stable)
        self.assertEqual(updates.latest(releases, True), beta)

    def test_signed_upgrade_and_rollback(self):
        root = Path(self.enterContext(TemporaryDirectory()))
        old = root / "old"
        old.mkdir()
        (old / "player.py").touch()
        updates.switch(root, old)
        key = old / "release.pem"
        private = root / "private"
        subprocess.run(["openssl", "genpkey", "-algorithm", "ED25519", "-out", private], check=True)
        subprocess.run(["openssl", "pkey", "-in", private, "-pubout", "-out", key], check=True)
        with ZipFile(root / "test.zip", "w") as archive:
            for name in ("player.py", "updates.py", "LICENSE", "icon.png"):
                archive.writestr(name, "# fixture")
            archive.write(key, key.name)
        data = (root / "test.zip").read_bytes()
        tag = "v0.3.0"
        manifest = json.dumps(dict(repo=updates.REPO, tag=tag, sha256=sha256(data).hexdigest())).encode()
        message = root / "manifest"
        message.write_bytes(manifest)
        signature = subprocess.check_output(["openssl", "pkeyutl", "-sign", "-rawin", "-inkey", private, "-in", message])
        with self.assertRaises(ValueError):
            updates.authenticate(tag, manifest + b" ", signature, key)
        digest = updates.authenticate(tag, manifest, signature, key)
        for rejected in ("v0.1.0", updates.VERSION):
            older = json.dumps(dict(repo=updates.REPO, tag=rejected, sha256=digest)).encode()
            message.write_bytes(older)
            signed = subprocess.check_output(["openssl", "pkeyutl", "-sign", "-rawin", "-inkey", private, "-in", message])
            with self.assertRaises(ValueError):
                updates.authenticate(rejected, older, signed, key)
        with self.assertRaises(ValueError):
            updates.activate(root, data + b"x", digest, old)
        current = root / "current"
        self.assertEqual(current.resolve(), old)
        updates.activate(root, data, digest, old)
        self.assertNotEqual(current.resolve(), old)
        updates.rollback(root)
        self.assertEqual(current.resolve(), old)

    def test_release_flag_cannot_promote_a_candidate(self):
        final = dict(tag_name="v0.2.3", draft=False, prerelease=False)
        prior = dict(final, tag_name="v0.2.2")
        for flag in (True, False):
            candidate = dict(final, tag_name="v0.2.3-rc2", prerelease=flag)
            self.assertEqual(updates.latest([candidate, prior], False), prior)
            self.assertEqual(updates.latest([candidate, prior], True), candidate)
            self.assertEqual(updates.latest([candidate, final], True), final)
