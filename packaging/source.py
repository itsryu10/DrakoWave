#!/usr/bin/env python3
"""Install or remove a private, per-user copy of DrakoWave."""
import argparse
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tempfile

SOURCE = Path(__file__).resolve().parents[1]
DATA = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share")
ROOT = DATA / "drakowave-source"
CURRENT = ROOT / "current"
BIN = Path.home() / ".local/bin/drakowave"
MENU = DATA / "applications/drakowave.desktop"
LINKS = {BIN: CURRENT / "launch", MENU: CURRENT / "drakowave.desktop"}
MARKER = ".drakowave-source-install"


def previous():
    if ROOT.is_symlink():
        raise ValueError(f"Refusing to use a symbolic link as install directory: {ROOT}")
    if not os.path.lexists(CURRENT):
        return None
    if CURRENT.is_symlink():
        old = CURRENT.readlink()
        if (old.parent == ROOT and old.name.startswith("app-") and not old.is_symlink()
                and (old / MARKER).is_file()):
            return old
    raise ValueError(f"Unrecognized installation at {CURRENT}")


def owned(link, target):
    return link.is_symlink() and link.readlink() == target


def uninstall():
    old = previous()
    if old:
        for link, target in LINKS.items():
            if owned(link, target):
                link.unlink()
        CURRENT.unlink()
        shutil.rmtree(old)
    print("Source installation removed. Your profile and media have been kept.")


def desktop_exec(path):
    # Escape both the desktop file string and the Exec argument.
    text = str(path).replace("%", "%%")
    for char in ('\\', '"', '$', '`'):
        text = text.replace(char, '\\' + char)
    return '"' + text.replace('\\', '\\\\') + '"'


def prepare(app):
    for name in ("ffmpeg", "ffprobe"):
        if not shutil.which(name):
            raise ValueError(f"Missing command: {name}. See docs/SOURCE.md.")
    for pattern in ("src/*.py", "assets/icons/*.png", "resources/phone-models.json",
                    "LICENSE", "docs/THIRD_PARTY.md", "packaging/source.py"):
        for source in SOURCE.glob(pattern):
            dest = app / source.relative_to(SOURCE)
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, dest)
    env = app / "venv"
    subprocess.run([sys.executable, "-I", "-m", "venv", env], check=True)
    python = env / "bin/python"
    pip_env = {key: value for key, value in os.environ.items()
               if key not in {"PIP_PREFIX", "PIP_TARGET", "PIP_USER", "PIP_ROOT", "PIP_PYTHON"}}
    pip_env["PIP_CONFIG_FILE"] = os.devnull
    subprocess.run([python, "-I", "-m", "pip", "install", "--only-binary=:all:",
                    "-r", SOURCE / "requirements.txt"], check=True, env=pip_env)
    subprocess.run([python, "-I", "-m", "pip", "check"], check=True)
    subprocess.run([python, "-E", "-s", "-B", "-c",
                    "import player, preferences, mpv, mutagen, PIL"],
                   cwd=app / "src", check=True)
    launch = app / "launch"
    launch.write_text("#!/bin/sh\nexec " + shlex.join([
        str(python), "-E", "-s", "-B", str(app / "src/player.py")]) + ' "$@"\n')
    launch.chmod(0o755)
    desktop = (SOURCE / "packaging/drakowave.desktop").read_text()
    desktop = desktop.replace("/usr/bin/drakowave", desktop_exec(BIN))
    desktop = desktop.replace("Icon=drakowave", f"Icon={CURRENT}/assets/icons/512.png")
    (app / "drakowave.desktop").write_text(desktop)
    (app / MARKER).touch()


def install():
    old = previous()
    for link, target in LINKS.items():
        if os.path.lexists(link) and not owned(link, target):
            raise ValueError(f"Existing launcher left untouched: {link}")
    ROOT.mkdir(mode=0o700, parents=True, exist_ok=True)
    app = Path(tempfile.mkdtemp(prefix="app-", dir=ROOT))
    created = []
    pending = app / "activate"
    try:
        if SOURCE == old:
            raise ValueError("Install from an extracted source tree.")
        prepare(app)
        for link, target in LINKS.items():
            link.parent.mkdir(parents=True, exist_ok=True)
            if not owned(link, target):
                link.symlink_to(target)
                created.append(link)
        pending.symlink_to(app)
        pending.replace(CURRENT)
    except BaseException:
        if not owned(CURRENT, app):
            for link in created:
                if owned(link, LINKS[link]):
                    link.unlink()
            shutil.rmtree(app)
        raise
    if old:
        shutil.rmtree(old)
    print(f"Installed DrakoWave. Launch from the applications menu or run {BIN}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("install", "uninstall"))
    args = parser.parse_args()
    if os.geteuid() == 0:
        parser.error("Run as your regular desktop user.")
    if not DATA.is_absolute() or any(c in str(DATA) + str(BIN) for c in "\n\r\\"):
        parser.error("Expected absolute, single-line user paths.")
    if args.action == "install" and not (3, 11) <= sys.version_info[:2] <= (3, 14):
        parser.error("Use Python 3.11 through 3.14 with venv support.")
    try:
        install() if args.action == "install" else uninstall()
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"DrakoWave: {error}\n")
