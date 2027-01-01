<p align="center"><img src="assets/DrakoWave-logo.png" width="180" alt="DrakoWave dragon"></p>
<h1 align="center">DrakoWave</h1>
<p align="center">A customizable Linux player for local music and video. Choose English or Italian in Settings.</p>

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

## Installation and removal

### Arch Linux, CachyOS and compatible derivatives

Install or update from the folder containing the native package.

```bash
sudo pacman -U DrakoWave.pkg.tar.zst
```

Remove with `sudo pacman -R drakowave`. See the [Pacman guide](docs/INSTALL.md) for profile migration and package checks.

### Other Linux desktops

Choose your distribution for dependency commands and removal instructions.

[Ubuntu](docs/SOURCE.md#ubuntu-2404-lts) · [Debian](docs/SOURCE.md#debian-13-trixie) · [Linux Mint](docs/SOURCE.md#linux-mint-22x) · [Pop!_OS](docs/SOURCE.md#pop_os-2404-lts) · [Fedora](docs/SOURCE.md#fedora-workstation) · [openSUSE](docs/SOURCE.md#opensuse-tumbleweed) · [Other distributions](docs/SOURCE.md#other-distributions)

After installing the dependencies, run `python3 packaging/source.py install` from the extracted source directory. Use `python3 packaging/source.py uninstall` to remove it. On openSUSE use `python3.13` for both commands.

The source installer creates a private Python environment and adds DrakoWave to the applications menu. Both installation methods preserve playlists, settings and media on removal.

## License and credits

Released under [GPL-3.0-only](LICENSE).

DrakoWave is an independent open-source media player created, designed, developed, and maintained by **itsryu10**.

The project reflects the author's vision, creative direction, technical decisions, and commitment to delivering a modern and customizable multimedia experience on Linux.

OpenAI ChatGPT and Codex were used as AI-assisted development tools to support the implementation, optimization, debugging, testing, and documentation of the project.

DrakoWave is an independent project and is not officially affiliated with or endorsed by OpenAI.
