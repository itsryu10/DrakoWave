"""USB discovery and ownership of private read-only FUSE mounts."""
from language import tr
import fcntl
import json
import logging
import os
import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path
from threading import Lock, Event

TYPES = {"fuse.ifuse": "ios", "fuse.mtpfs": "mtp", "fuse.jmtpfs": "mtp",
         "fuse.simple-mtpfs": "mtp", "fuse.aft-mtp-mount": "mtp",
         "fuse.go-mtpfs": "mtp"}


MODELS = json.loads((Path(__file__).resolve().parent.parent / "resources/phone-models.json").read_text())


def android_model(vendor, product):
    brand = MODELS["android"].get(vendor.lower())
    if not brand:
        return tr("Dispositivo MTP")
    for code, name in brand["models"].items():
        if product.casefold() in (code.casefold(), name.casefold()):
            return f"{brand['maker']} {name} · Android"
    return f"{brand['maker']}{tr(' · Dispositivo MTP')}"


def attribute(key, field):
    return (Path("/sys/bus/usb/devices") / key[1] / field).read_text().strip()


def mounts():
    result = {}
    for line in Path("/proc/self/mountinfo").read_text().splitlines():
        left, right = line.split(" - ", 1)
        fields = left.split()
        fs, source = right.split()[:2]
        path = Path(re.sub(r"\\([0-7]{3})", lambda m: chr(int(m[1], 8)), fields[4]))
        kind = TYPES.get(fs) or TYPES.get("fuse." + source)
        result[path] = (fields[0], kind, "ro" in fields[5].split(","))
    return result


def usb():
    phones = {}
    for product in Path("/sys/bus/usb/devices").glob("*/product"):
        dev = product.parent
        try:
            name = product.read_text().strip()
            if "iphone" in name.lower() or "ipad" in name.lower():
                kind = "ios"
                name = "iPad" if "ipad" in name.lower() else "iPhone"
            elif (Path("/dev") / ("libmtp-" + dev.name)).exists() or "mtp" in name.lower() or any("mtp" in p.read_text().lower()
                    for p in dev.parent.glob(dev.name + ":*/interface")):
                kind = "mtp"
                name = android_model((dev / "idVendor").read_text().strip(), name)
            else:
                continue
            phones[(kind, dev.name, (dev / "devnum").read_text().strip())] = name
        except OSError:
            continue
    return phones


def command(*args):
    return subprocess.run(args, timeout=6, stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                          text=True, errors="replace", check=True).stdout.strip()


def ios_device(pair=True, serial=None):
    ids = command("idevice_id", "-l").splitlines()
    if serial:
        ids = [uid for uid in ids if uid.replace("-", "").lower() == serial.replace("-", "").lower()]
    if len(ids) != 1:
        raise ValueError(tr("Verifica usbmuxd e collega un solo dispositivo iOS."))
    uid = ids[0]
    try:
        command("idevicepair", "-u", uid, "validate")
    except subprocess.CalledProcessError:
        if not pair:
            raise
        command("idevicepair", "-u", uid, "pair")
        command("idevicepair", "-u", uid, "validate")
    try:
        model = command("ideviceinfo", "-u", uid, "-k", "ProductType")
    except (OSError, subprocess.SubprocessError):
        model = "iOS"
    return uid, MODELS["apple"].get(model, "iPad" if model.startswith("iPad") else tr("Dispositivo iOS"))


class Phones:
    def __init__(self):
        self.runtime = Path(os.environ.get("XDG_RUNTIME_DIR", f"/run/user/{os.getuid()}"))
        self.owned = {}
        self.errors = {}
        self.models = {}
        self.volumes = {}
        self.closed = Event()
        self.lock = Lock()

    def release(self, key):
        path, identity, _ = self.owned[key]
        current = mounts().get(path)
        if current and current[0] == identity:
            command(shutil.which("fusermount3") or "fusermount", "-uz", str(path))
        if path not in mounts() and path.exists():
            path.rmdir()
        del self.owned[key]

    def close(self):
        self.closed.set()
        with self.lock:
            for key in list(self.owned):
                try:
                    self.release(key)
                except (OSError, subprocess.SubprocessError):
                    logging.warning(tr("Smontaggio non riuscito: %s"), self.owned[key][0])

    def attach(self, key, name, multiple=False):
        kind = key[0]
        if kind == "ios":
            uid, name = ios_device(serial=attribute(key, "serial") if multiple else None)
            args = ["ifuse", "-u", uid]
        elif shutil.which("jmtpfs"):
            args = ["jmtpfs", f"-device={int(attribute(key, 'busnum'))},{int(key[2])}"]
        elif multiple:
            raise ValueError(tr("Per più dispositivi MTP usa jmtpfs o volumi desktop distinti."))
        else:
            args = ["mtpfs"]
        if self.closed.is_set():
            return
        private = {item[0] for item in self.owned.values()}
        if any(record[1] == kind and path not in private and path.is_dir()
               for path, record in mounts().items()) or self.desktop_roots(kind):
            return
        path = Path(tempfile.mkdtemp(prefix="drakowave-", dir=self.runtime))
        try:
            command(*args, str(path), "-o", "ro,nosuid,nodev,noexec")
            for _ in range(20):
                record = mounts().get(path)
                if record:
                    break
                time.sleep(.05)
            if not record:
                raise ValueError(tr("Montaggio non riuscito."))
        except (OSError, ValueError, subprocess.SubprocessError):
            current = mounts().get(path)
            if current:
                self.owned[key] = path, current[0], name
                self.release(key)
            elif path.exists():
                path.rmdir()
            raise
        self.owned[key] = path, record[0], name
        if not record[2]:
            self.release(key)
            raise ValueError(tr("Accesso in sola lettura non disponibile."))

    def desktop_roots(self, kind):
        scheme = "afc" if kind == "ios" else "mtp"
        return {path for pattern in (f"gvfs/{scheme}:*", f"kio-fuse-*/{scheme}/*")
                for path in self.runtime.glob(pattern) if not path.is_symlink() and path.is_dir()}

    def poll(self, retry=False):
        with self.lock:
            if self.closed.is_set():
                return (), ()
            devices = usb()
            table = mounts()
            if retry:
                self.errors.clear()
            for key in list(self.errors):
                if key not in devices:
                    del self.errors[key]
            retired = set()
            for key, (path, identity, _) in list(self.owned.items()):
                entry = table.get(path)
                if key not in devices or not entry or entry[0] != identity or not entry[2]:
                    retired.add(path)
                    self.release(key)
            private = {item[0] for item in self.owned.values()}
            roots = {p: kind for p, (_, kind, _) in table.items()
                     if kind and p not in private and p not in retired and p.is_dir()}
            for kind in ("ios", "mtp"):
                roots.update(dict.fromkeys(self.desktop_roots(kind), kind))
            self.models = {k: v for k, v in self.models.items() if k in devices and not retry}
            external = set(roots.values())
            self.volumes = {}
            labels = []
            for key, name in devices.items():
                kind = key[0]
                if key not in self.owned and kind not in external:
                    if key not in self.errors or time.monotonic() >= self.errors[key][0]:
                        try:
                            # Serialize the final mount check across player instances.
                            with (self.runtime / "drakowave-phones.lock").open("a") as directory:
                                fcntl.flock(directory, fcntl.LOCK_EX | fcntl.LOCK_NB)
                                self.attach(key, name, sum(k[0] == kind for k in devices) > 1)
                            self.errors.pop(key, None)
                        except FileNotFoundError as exc:
                            self.errors[key] = time.monotonic()+60, f"{tr('Manca ')}{exc.filename}."
                        except ValueError as exc:
                            self.errors[key] = time.monotonic()+15, str(exc)
                        except (OSError, subprocess.SubprocessError):
                            self.errors[key] = time.monotonic()+15, tr("Sblocca e autorizza il dispositivo, poi riprova.")
                if key in self.owned:
                    path, identity, name = self.owned[key]
                    entry = mounts().get(path)
                    if entry and entry[0] == identity and entry[2]:
                        roots[path] = kind
                        self.volumes[path] = name
                elif key in self.errors and kind not in external:
                    labels.append(self.errors[key][1])
                elif kind == "ios" and kind in roots.values() and sum(k[0] == kind for k in devices) == 1:
                    if key not in self.models:
                        try:
                            self.models[key] = ios_device(pair=False)[1]
                        except (OSError, ValueError, subprocess.SubprocessError):
                            self.models[key] = name
                    name = self.models[key]
                if kind in external and sum(k[0] == kind for k in devices) == 1:
                    candidates = [p for p in roots if roots[p] == kind and p not in private]
                    if len(candidates) == 1:
                        self.volumes[candidates[0]] = name
                labels.append(name)
            readable = tuple(sorted(p for p in roots if os.access(p, os.R_OK | os.X_OK) and p.is_dir()))
            for path in readable:
                if roots[path] == "ios":
                    model = self.volumes.get(path, tr("Dispositivo iOS"))
                    self.volumes[path] = model + (" · Apple · iPadOS" if model.startswith("iPad") else " · Apple · iOS")
                else:
                    self.volumes.setdefault(path, tr("Dispositivo MTP"))
            if len(readable) < len(roots):
                labels.append(tr("Accesso negato a un volume."))
            return readable, tuple(labels)
