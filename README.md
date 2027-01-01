<p align="center"><img src="assets/DrakoWave-logo.png" width="180" alt="DrakoWave dragon"></p>
<h1 align="center">DrakoWave</h1>
<p align="center">A customizable Linux player for local music and video. Choose English or Italian in Settings.</p>

## What's new in v0.2.3 RC2

- Switch between English and Italian under **Settings → General** while music or video keeps playing. Hover over a setting for help.
- Set colors and transparency for each skin, exchange JSON presets and choose whether long titles scroll.
- Press **Ctrl+I** during playback to check the OpenGL renderer, active decoder and dropped frames.
- Install from source in a private Python environment with a desktop launcher.

This is a release candidate. DrakoWave's **Stable** channel excludes RC tags even when GitHub lists one as Latest. The **Beta** channel includes them.

## Music and video

Browse albums by cover, search your music and video folders separately, or press **Ctrl+L** to switch between the library and the compact player.

![The Music view with a local FLAC library](docs/musica.png)

- **Music** — Shuffle a queue, repeat a track or use desktop media controls.
- **Video** — Choose audio tracks and subtitles in a dedicated window. Press **F** for full screen.
- **Playlists and covers** — Create, duplicate and export playlists. DrakoWave remembers the selected track in each list and displays embedded artwork or nearby cover files. Online lookup is optional.
- **Android and iOS** — Open **Devices** to browse accessible media in read-only mode. Unlock your phone and allow file transfer or trust the computer. Access depends on the device and available USB tools.

## Four skins

Choose a layout under **Appearance**, adjust its colors and transparency, and save or share your palette as JSON. Long titles scroll automatically unless you turn scrolling off.

<table>
<tr><th>Vetro</th><th>iPod Classic</th><th>iPod Nano</th></tr>
<tr>
<td align="center"><img src="docs/skins/vetro.png" height="340" alt="Vetro with a translucent dark shell"></td>
<td align="center"><img src="docs/skins/ipod_classic.png" height="340" alt="iPod Classic with a light control wheel"></td>
<td align="center"><img src="docs/skins/ipod_nano.png" height="340" alt="iPod Nano with a narrow magenta shell"></td>
</tr>
<tr><th colspan="3">Barra</th></tr>
<tr><td colspan="3" align="center"><img src="docs/skins/barra.png" width="740" alt="Barra with horizontal playback controls"></td></tr>
</table>

## Requirements

A Linux desktop with OpenGL, audio output, FFmpeg and libmpv. Phone support may require extra USB tools.

## Compatibility and limits

**Tested on CachyOS** with KDE Plasma, Wayland and XWayland on an AMD Radeon RX 9070 XT. Tests covered 4K H.264 playback with VA-API, software fallback, audio and subtitle selection, MPRIS artwork and the native package upgrade from RC1. The source installer passed isolated tests with Python 3.11 through 3.14 on this host.

**Still to be verified** on native Xorg, Intel and NVIDIA GPUs, multi-GPU systems, physical phones and full installations of the other distributions below. Codec availability depends on your FFmpeg and mpv builds. HDR processing targets an SDR surface. Renderer diagnostics cannot confirm the physical display or DAC output.

## Installation and removal

### Which file should I download?

Open the [latest release](https://github.com/itsryu10/DrakoWave/releases/latest) and download the appropriate file from the **Assets** section.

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

Close DrakoWave before updating. **The native package is not digitally signed.** Compare `sha256sum DrakoWave.pkg.tar.zst` with the checksum in the release notes. Keep your system signature policy in place. If it requires signed packages, use the source instructions.

Run this command from the folder containing the package.

```bash
sudo pacman -U DrakoWave.pkg.tar.zst
```

Remove with `sudo pacman -R drakowave`. See the [Pacman guide](docs/INSTALL.md) for profile migration and package checks.

### Other Linux desktops

Choose your distribution for dependency commands and removal instructions.

[Ubuntu](docs/SOURCE.md#ubuntu-2404-lts) · [Debian](docs/SOURCE.md#debian-13-trixie) · [Linux Mint](docs/SOURCE.md#linux-mint-22x) · [Pop!_OS](docs/SOURCE.md#pop_os-2404-lts) · [Fedora](docs/SOURCE.md#fedora-workstation) · [openSUSE](docs/SOURCE.md#opensuse-tumbleweed) · [Other distributions](docs/SOURCE.md#other-distributions)

Run these commands from the extracted source directory after installing the dependencies in the guide.

| Distribution | Install or update | Remove |
| --- | --- | --- |
| Ubuntu 24.04, Debian 13, Linux Mint 22, Pop!_OS 24.04, Fedora Workstation | `python3 packaging/source.py install` | `python3 packaging/source.py uninstall` |
| openSUSE Tumbleweed | `python3.13 packaging/source.py install` | `python3.13 packaging/source.py uninstall` |
| Other compatible Linux desktops | `python3 packaging/source.py install` | `python3 packaging/source.py uninstall` |

The source installer creates a private Python environment and adds DrakoWave to the applications menu. Both installation methods preserve playlists, settings and media on removal.

## License and credits

Released under [GPL-3.0-only](LICENSE).

DrakoWave is an independent open-source media player created, designed, developed, and maintained by **itsryu10**.

The project reflects the author's vision, creative direction, technical decisions, and commitment to delivering a modern and customizable multimedia experience on Linux.

OpenAI ChatGPT and Codex were used as AI-assisted development tools to support the implementation, optimization, debugging, testing, and documentation of the project.

DrakoWave is an independent project and is not officially affiliated with or endorsed by OpenAI.
