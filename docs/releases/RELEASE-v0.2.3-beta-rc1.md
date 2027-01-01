<p align="center"><img src="https://raw.githubusercontent.com/itsryu10/DrakoWave/v0.2.3-beta-rc1/assets/DrakoWave-logo.png" width="184" alt="DrakoWave red dragon"></p>
<h1 align="center">DrakoWave v0.2.3-beta RC1</h1>
<p align="center">A modern and customizable audio and video player for Linux.</p>

## What's new

This beta introduces a native Arch Linux and CachyOS package. Pacman manages the application and its dependencies. The previous per-user installer and experimental AppImage build scripts have been retired.

## Improvements

- Install a system launcher, desktop entry, AppStream metadata and eight icon sizes. The player shares the installed icons.
- Use distribution libraries and declare optional phone and desktop tools separately. The optional helper now prompts in English.
- Separate Python sources, tests, artwork, resources, packaging and documentation. Update the phone catalog path, test commands, version labels and cover request identifier.
- Refresh the homepage with current screenshots, direct beta downloads and guides for migration, recovery and building from source.

## Already in the player

Switch between four skins, browse independent music and video catalogs, manage named playlists and covers, select subtitles and audio tracks, and browse accessible Android and iOS folders. The interface is in Italian.

## Download

[**DrakoWave.pkg.tar.zst**](https://github.com/itsryu10/DrakoWave/releases/download/v0.2.3-beta-rc1/DrakoWave.pkg.tar.zst)

<details>
<summary>SHA-256</summary>

```
9333cf11112db70af47fa1308971103ad2d3c0ffb96a2230c959255e87374614  DrakoWave.pkg.tar.zst
```

</details>

## System requirements

Use an up-to-date Arch Linux or CachyOS desktop with OpenGL and audio output. Pacman resolves Python, PyQt6, mpv, FFmpeg and the other required libraries. Phone tools are optional.

## Installation

Download **DrakoWave.pkg.tar.zst** above. If you have a per-user installation, follow the [migration guide](https://github.com/itsryu10/DrakoWave/blob/v0.2.3-beta-rc1/docs/INSTALL.md#moving-from-the-per-user-installer) first.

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

## License and credits

Released under [GPL-3.0-only](https://github.com/itsryu10/DrakoWave/blob/v0.2.3-beta-rc1/LICENSE).

DrakoWave is an independent open-source media player created, designed, developed, and maintained by **itsryu10**.

The project reflects the author's vision, creative direction, technical decisions, and commitment to delivering a modern and customizable multimedia experience on Linux.

OpenAI ChatGPT and Codex were used as AI-assisted development tools to support the implementation, optimization, debugging, testing, and documentation of the project.

DrakoWave is an independent project and is not officially affiliated with or endorsed by OpenAI.
