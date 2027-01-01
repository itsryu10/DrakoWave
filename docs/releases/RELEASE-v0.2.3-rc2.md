<p align="center"><img src="https://raw.githubusercontent.com/itsryu10/DrakoWave/v0.2.3-rc2/assets/DrakoWave-logo.png" width="150" alt="DrakoWave dragon"></p>

# DrakoWave v0.2.3 RC2

DrakoWave plays local music and video on Linux. Browse albums by cover, organize playlists, switch between four skins and control playback from the desktop.

## What's new in v0.2.3 RC2

- Switch between English and Italian under **Settings → General** while music or video keeps playing. Hover over a setting for help.
- Set colors and transparency for each skin, exchange JSON presets and choose whether long titles scroll.
- Press **Ctrl+I** during playback to check the OpenGL renderer, active decoder and dropped frames.
- Install from source in a private Python environment with a desktop launcher.

This is a release candidate. DrakoWave's **Stable** channel excludes RC tags even when GitHub lists one as Latest. The **Beta** channel includes them.

![DrakoWave music library](https://raw.githubusercontent.com/itsryu10/DrakoWave/v0.2.3-rc2/docs/musica.png)

![DrakoWave video library](https://raw.githubusercontent.com/itsryu10/DrakoWave/v0.2.3-rc2/docs/video.png)

## Compatibility and limits

**Tested on CachyOS** with KDE Plasma, Wayland and XWayland on an AMD Radeon RX 9070 XT. Tests covered 4K H.264 playback with VA-API, software fallback, audio and subtitle selection, MPRIS artwork and the native package upgrade from RC1. The source installer passed isolated tests with Python 3.11 through 3.14 on this host.

**Still to be verified** on native Xorg, Intel and NVIDIA GPUs, multi-GPU systems, physical phones and full installations of the other distributions below. Codec availability depends on your FFmpeg and mpv builds. HDR processing targets an SDR surface. Renderer diagnostics cannot confirm the physical display or DAC output.

## Installation and removal

### Which file should I download?

Download the appropriate file from the **Assets** section at the bottom of this release page.

| Linux distribution | File to download |
| --- | --- |
| Arch Linux | `DrakoWave.pkg.tar.zst` |
| CachyOS | `DrakoWave.pkg.tar.zst` |
| EndeavourOS | `DrakoWave.pkg.tar.zst` |
| Ubuntu | Source code (zip) |
| Debian | Source code (zip) |
| Linux Mint | Source code (zip) |
| Pop!_OS | Source code (zip) |
| Fedora | Source code (zip) |
| openSUSE | Source code (zip) |
| Other compatible Linux distributions | Source code (zip) |

**Source code (tar.gz)** is an alternative to the ZIP archive and contains the same source files.

**Important:** The `.pkg.tar.zst` package is intended only for compatible Pacman-based distributions.

After downloading the correct file, follow the installation instructions for your distribution below.


### Arch Linux, CachyOS and compatible derivatives

Close DrakoWave before updating. **The native package is not digitally signed.** Compare `sha256sum DrakoWave.pkg.tar.zst` with the checksum below. Keep your system signature policy in place. If it requires signed packages, use the source instructions.

SHA-256 for `DrakoWave.pkg.tar.zst`

```text
02432989f086dfaf5b77be0e3d27ba1d8af290ba06c36e58a850845668e0b5b1
```

Back up `~/.config/beatframe` with the player closed, then run this command from the folder containing the package.

```bash
sudo pacman -U DrakoWave.pkg.tar.zst
```

Remove with `sudo pacman -R drakowave`. See the [Pacman guide](https://github.com/itsryu10/DrakoWave/blob/v0.2.3-rc2/docs/INSTALL.md) for profile migration and package checks.

### Other Linux desktops

Choose your distribution for dependency commands and removal instructions.

[Ubuntu](https://github.com/itsryu10/DrakoWave/blob/v0.2.3-rc2/docs/SOURCE.md#ubuntu-2404-lts) · [Debian](https://github.com/itsryu10/DrakoWave/blob/v0.2.3-rc2/docs/SOURCE.md#debian-13-trixie) · [Linux Mint](https://github.com/itsryu10/DrakoWave/blob/v0.2.3-rc2/docs/SOURCE.md#linux-mint-22x) · [Pop!_OS](https://github.com/itsryu10/DrakoWave/blob/v0.2.3-rc2/docs/SOURCE.md#pop_os-2404-lts) · [Fedora](https://github.com/itsryu10/DrakoWave/blob/v0.2.3-rc2/docs/SOURCE.md#fedora-workstation) · [openSUSE](https://github.com/itsryu10/DrakoWave/blob/v0.2.3-rc2/docs/SOURCE.md#opensuse-tumbleweed) · [Other distributions](https://github.com/itsryu10/DrakoWave/blob/v0.2.3-rc2/docs/SOURCE.md#other-distributions)

Run these commands from the extracted source directory after installing the dependencies in the guide.

| Distribution | Install or update | Remove |
| --- | --- | --- |
| Ubuntu 24.04, Debian 13, Linux Mint 22, Pop!_OS 24.04, Fedora Workstation | `python3 packaging/source.py install` | `python3 packaging/source.py uninstall` |
| openSUSE Tumbleweed | `python3.13 packaging/source.py install` | `python3.13 packaging/source.py uninstall` |
| Other compatible Linux desktops | `python3 packaging/source.py install` | `python3 packaging/source.py uninstall` |

The source installer creates a private Python environment and adds DrakoWave to the applications menu. Both installation methods preserve playlists, settings and media on removal.

## License and credits

Released under [GPL-3.0-only](https://github.com/itsryu10/DrakoWave/blob/v0.2.3-rc2/LICENSE).

DrakoWave is an independent open-source media player created, designed, developed, and maintained by **itsryu10**.

The project reflects the author's vision, creative direction, technical decisions, and commitment to delivering a modern and customizable multimedia experience on Linux.

OpenAI ChatGPT and Codex were used as AI-assisted development tools to support the implementation, optimization, debugging, testing, and documentation of the project.

DrakoWave is an independent project and is not officially affiliated with or endorsed by OpenAI.
