<p align="center"><img src="assets/DrakoWave-logo.png" width="184" alt="DrakoWave red dragon"></p>
<h1 align="center">DrakoWave</h1>
<p align="center">A modern and customizable audio and video player for Linux.</p>
<p align="center"><strong>v0.2.3-beta RC1</strong> · <a href="LICENSE">GPL-3.0-only</a></p>
<p align="center"><strong><a href="https://github.com/itsryu10/DrakoWave/releases/download/v0.2.3-beta-rc1/DrakoWave.pkg.tar.zst">Download for Arch Linux and CachyOS</a></strong> · <a href="https://github.com/itsryu10/DrakoWave/releases/tag/v0.2.3-beta-rc1">Beta release notes</a></p>

![Home in DrakoWave RC1](docs/home.png)

## From a compact player to a full library

Press **Ctrl+L** to switch views. Pick up a playlist from Home, browse albums by cover or open a film in its own window. Use the system tray and MPRIS controls on supported desktops. The interface is in Italian.

| Skin | Controls |
| --- | --- |
| Vetro | Translucent shell with direct playback buttons |
| iPod Classic | Light finish with a circular control wheel |
| iPod Nano | A colorful take on the wheel layout |
| Barra | Horizontal controls for a narrow player |

Choose a palette under **Aspetto**, adjust colors and transparency, then save your combination.

## Music and video

Play FLAC, MP3, Opus and other audio files with shuffle and repeat. Open MKV, MP4 or WebM video, select tracks and subtitles and press **F** for full screen. **Ctrl+I** shows playback diagnostics.

![Music catalog in DrakoWave RC1](docs/musica.png)

## Playlists, covers and libraries

Add music and video folders separately. Select **Aggiorna** to rescan. Create, duplicate and export playlists without moving the files. DrakoWave saves the selection for each list and looks for embedded and nearby artwork. Online cover lookup is off by default.

## Android and iOS

Unlock your device and open **Dispositivi**. Select file transfer on Android or trust the computer on iOS. Browse readable files through MTP or AFC mounts. DrakoWave offers read-only browsing. Private app storage and protected content remain inaccessible. [USB setup](docs/INSTALL.md#usb-support)

## System requirements

Use an up-to-date Arch Linux or CachyOS desktop with OpenGL and audio output. Pacman resolves Python, PyQt6, mpv, FFmpeg and the other required libraries. Phone tools are optional.

## Installation

Download **DrakoWave.pkg.tar.zst** above. If you have a per-user installation, follow the [migration guide](docs/INSTALL.md#moving-from-the-per-user-installer) first.

```bash
sudo pacman -U DrakoWave.pkg.tar.zst
```

Launch **DrakoWave** from the applications menu or run `drakowave` as your regular user.

## Updating

Close the player, download the new package and repeat the installation command. Optional GitHub checks under **Impostazioni → Aggiornamenti** can include beta releases.

## Uninstallation

```bash
sudo pacman -R drakowave
```

Your playlists, preferences and media stay in place.

## Known limitations

Codec support depends on the system mpv build. Video output targets SDR. Native Dolby Vision, bit-perfect audio and physical phone compatibility remain unverified.

## Report an issue

[Open an issue](https://github.com/itsryu10/DrakoWave/issues/new) with your version, desktop session, reproduction steps and expected result. Remove personal paths and device identifiers from logs.

## Documentation

[Installation and recovery](docs/INSTALL.md) · [Changelog](CHANGELOG.md) · [Build and test](packaging/README.md) · [Phone catalog](docs/phone-models.md) · [Third-party components](docs/THIRD_PARTY.md)

## License and credits

Released under [GPL-3.0-only](LICENSE).

DrakoWave is an independent open-source media player created, designed, developed, and maintained by **itsryu10**.

The project reflects the author's vision, creative direction, technical decisions, and commitment to delivering a modern and customizable multimedia experience on Linux.

OpenAI ChatGPT and Codex were used as AI-assisted development tools to support the implementation, optimization, debugging, testing, and documentation of the project.

DrakoWave is an independent project and is not officially affiliated with or endorsed by OpenAI.
