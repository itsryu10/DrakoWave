# Installing DrakoWave from source

Use a current Linux desktop with OpenGL, working audio, D-Bus and a Wayland
or X11 session. These instructions target x86-64 desktops with glibc 2.34 or
newer, Python 3.11–3.14 and libmpv 0.37 or newer. Other architectures need
compatible wheels for all [Python dependencies](../requirements.txt).

Extract the source archive and open a terminal in the folder containing
`packaging` and `requirements.txt`. Close any running copy before updating
or removing it. Only distribution package installation needs administrator
rights. Run both Python commands as your desktop user. The installer uses a
private virtual environment, checks the dependencies and adds DrakoWave to
the applications menu.

Use the [native package](INSTALL.md) on Arch Linux, CachyOS and compatible
derivatives. Keep one installation method per account.

## Ubuntu 24.04 LTS

Use the Ubuntu main and universe repositories. Check [libmpv2](https://packages.ubuntu.com/noble/libmpv2)
if the package manager cannot find the playback library.

```bash
sudo apt update
sudo apt install python3-venv ffmpeg libmpv2 libxcb-cursor0 libxcb-icccm4 libxcb-keysyms1 libxcb-render-util0 libxkbcommon-x11-0
python3 packaging/source.py install
```

To remove DrakoWave, run `python3 packaging/source.py uninstall`.

## Debian 13 (Trixie)

Use Debian's [libmpv2](https://packages.debian.org/trixie/libmpv2)
and [venv support](https://packages.debian.org/trixie/python3-venv).

```bash
sudo apt update
sudo apt install python3-venv ffmpeg libmpv2 libxcb-cursor0 libxcb-icccm4 libxcb-keysyms1 libxcb-render-util0 libxkbcommon-x11-0
python3 packaging/source.py install
```

To remove DrakoWave, run `python3 packaging/source.py uninstall`.

## Linux Mint 22.x

Use the Ubuntu-based edition. For Debian-based Mint, check the Debian
base version and use the matching Debian instructions.

```bash
sudo apt update
sudo apt install python3-venv ffmpeg libmpv2 libxcb-cursor0 libxcb-icccm4 libxcb-keysyms1 libxcb-render-util0 libxkbcommon-x11-0
python3 packaging/source.py install
```

To remove DrakoWave, run `python3 packaging/source.py uninstall`.

## Pop!_OS 24.04 LTS

Use the [distribution's APT repositories](https://support.system76.com/support/difference-between-pop-ubuntu/).

```bash
sudo apt update
sudo apt install python3-venv ffmpeg libmpv2 libxcb-cursor0 libxcb-icccm4 libxcb-keysyms1 libxcb-render-util0 libxkbcommon-x11-0
python3 packaging/source.py install
```

To remove DrakoWave, run `python3 packaging/source.py uninstall`.

## Fedora Workstation

Use Fedora's [mpv-libs](https://packages.fedoraproject.org/pkgs/mpv/mpv-libs/)
and [ffmpeg-free](https://packages.fedoraproject.org/pkgs/ffmpeg/ffmpeg-free/).
Codec availability depends on your installed builds. If you already have
FFmpeg and ffprobe from another repository, keep your existing provider.

```bash
sudo dnf install python3 python3-pip mpv-libs ffmpeg-free xcb-util-cursor xcb-util-wm xcb-util-keysyms libxkbcommon-x11
python3 packaging/source.py install
```

To remove DrakoWave, run `python3 packaging/source.py uninstall`.

## openSUSE Tumbleweed

The rolling [OSS repository](https://download.opensuse.org/tumbleweed/repo/oss/)
offers versioned Python and FFmpeg packages. Use the same interpreter for
installation and removal. Some codecs may be unavailable in the default build.

```bash
sudo zypper install python313 python313-pip python313-pip-wheel ffmpeg-8 libmpv2 libxcb-cursor0 libxcb-icccm4 libxcb-keysyms1 libxcb-render-util0 libxkbcommon-x11-0
python3.13 packaging/source.py install
```

To remove DrakoWave, run `python3.13 packaging/source.py uninstall`.

## Other distributions

Install Python with venv and pip, libmpv with OpenGL rendering, FFmpeg with
ffprobe, the Qt platform runtime libraries for your session and a working
desktop graphics driver. Check your distribution's package names first.
The installer needs internet access to PyPI or a local wheel directory.

```bash
python3 --version
ffmpeg -version
ffprobe -version
python3 packaging/source.py install
```

To remove DrakoWave, run `python3 packaging/source.py uninstall`.

## Launcher, updates and data

- Open **DrakoWave** from the applications menu or run `~/.local/bin/drakowave`.
  The desktop entry uses an absolute path and the included 512 px icon.
- For an update, extract the new source and repeat the install command.
  A failed dependency check leaves the previous installation active.
  If a different launcher already occupies the destination, the installer
  stops. Review and back up the existing launcher before switching methods.
- The private app and virtual environment live under
  `${XDG_DATA_HOME:-$HOME/.local/share}/drakowave-source`. Keep personal
  files outside this directory. The menu entry lives under the same data
  root in `applications/drakowave.desktop`.
- If you discarded the extracted source, run the installed removal script
  with the same Python interpreter, for example
  `python3 "${XDG_DATA_HOME:-$HOME/.local/share}/drakowave-source/current/packaging/source.py" uninstall`.
- Removal leaves shared system packages, media folders, the profile at
  `~/.config/beatframe` and the cache at `~/.cache/drakowave` intact. Back
  up the complete profile while DrakoWave is closed to keep playlists,
  artwork, preferences, language and custom presets together.
