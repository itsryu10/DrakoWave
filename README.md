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

A current Arch Linux or CachyOS desktop with OpenGL and audio output. Pacman installs the required libraries. Phone support may require additional USB tools.

## Installation

For the native **Arch Linux and CachyOS** package, open a terminal in the folder containing `DrakoWave.pkg.tar.zst` and run

```bash
sudo pacman -U DrakoWave.pkg.tar.zst
```

Open DrakoWave from the applications menu or run `drakowave`.

## Uninstallation

```bash
sudo pacman -R drakowave
```

Your playlists, settings and media files stay in place.

## License and credits

Released under [GPL-3.0-only](LICENSE).

DrakoWave is an independent open-source media player created, designed, developed, and maintained by **itsryu10**.

The project reflects the author's vision, creative direction, technical decisions, and commitment to delivering a modern and customizable multimedia experience on Linux.

OpenAI ChatGPT and Codex were used as AI-assisted development tools to support the implementation, optimization, debugging, testing, and documentation of the project.

DrakoWave is an independent project and is not officially affiliated with or endorsed by OpenAI.
