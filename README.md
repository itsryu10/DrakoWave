<p align="center">
  <img src="DrakoWave-logo.png" width="128" height="128" alt="DrakoWave logo">
</p>

<h1 align="center">DrakoWave</h1>

<p align="center">
  <strong>A Linux desktop player for your local music and video collection</strong>
</p>

<p align="center">
  <a href="RELEASE-v0.2.2-beta-rc1.md"><img src="https://img.shields.io/badge/version-v0.2.2--beta--rc1-7957d5" alt="Version v0.2.2-beta-rc1"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-GPL--3.0--only-238636" alt="License GPL-3.0-only"></a>
  <img src="https://img.shields.io/badge/Linux-x86__64-30363d?logo=linux&amp;logoColor=white" alt="Linux x86-64">
  <img src="https://img.shields.io/badge/Python-3.14-3776ab?logo=python&amp;logoColor=white" alt="Python 3.14">
</p>

DrakoWave brings playback, artwork and named playlists together in a PyQt6 interface powered by **libmpv**. Keep your files where they are, build different playlists from the same collection and switch between a full player and a compact bar. The interface is in **Italian**. This guide uses the labels you will see on screen.

> [!IMPORTANT]
> **Source-only prerelease.** AppImage is planned for the first Stable release. [Installation and rollback](INSTALL.md) · [Release notes](RELEASE-v0.2.2-beta-rc1.md)

[Features](#features) · [Screenshots](#screenshots) · [Requirements](#system-requirements) · [Installation](#installation) · [User guide](#user-guide) · [Privacy](#privacy-and-storage) · [Troubleshooting](#troubleshooting) · [Roadmap](#roadmap)

## Source candidate v0.2.2-beta RC1

Long titles and artist names fit on one line. Hover over the text to read the full metadata. The player reserves space for the cover, playback controls and volume as the window changes size.

Use **LISTA** (Ctrl+L) to switch between the compact player and the library. **Home** opens in extended mode with playlist cards, tagged albums, video previews and library totals. Use the top navigation to open **Playlist**, **Musica** or **Video**. The catalogs scan independent folder lists from **Impostazioni → Libreria e copertine** and **Libreria video**. Choose **Aggiorna** to rescan. Removing a folder leaves files and existing playlists intact. Video previews and stream information are cached under `~/.cache/drakowave/catalog`. Clear that cache with the application closed if you want to discard previews. Unreadable files are omitted from catalogs. Playlist editing remains available separately. On narrow windows the playlist chooser replaces the second column. Video opens in a dedicated window sharing the same libmpv session. Drag the video to move its frameless window or drag an edge to resize. Double-click or press F for full screen with the original aspect ratio. Esc restores the previous window and aspect preference. Move the pointer to reveal the skin-matched controls. The overlay and pointer fade from view after about three idle seconds. Text subtitles move above the overlay while it is visible.

Open **ⓘ** or press **Ctrl+I** in the main window for live technical information. The reported audio rate is measured at mpv’s output. The renderer target describes the application output. Subsequent mixing and the actual display signal require external verification. Leave passthrough disabled unless the receiver and link support the selected formats. With passthrough the receiver may control volume. Gapless output depends on format changes and decoder handoff. No sample rate is forced. Native DSD, bit-perfect output and Dolby Vision output are unverified.

**Aspetto** includes nine reusable palettes for each skin. Select a palette, adjust shell, controls and transparency, then save a personal copy. Only personal combinations can be renamed or deleted.

See [Arch and CachyOS testing](packaging/README.md). **Impostazioni → Aggiornamenti** offers manual checks and optional checks at startup. **Stable** excludes prereleases. **Beta** includes both stable releases and prereleases. Checks contact GitHub and are off by default.

Automatic installation is disabled. See [installation and recovery](INSTALL.md) for manual upgrades.

### Phones and tablets

Open **Dispositivi** to search Music and Video separately. Unlock the device, authorize the computer and select file transfer on Android. DrakoWave checks USB every 1.5 seconds and attempts a private read-only mount if no matching desktop mount exists. On iOS, confirm Trust on the device. Use **Aggiorna** to retry. DrakoWave scans accessible GVfs or KIO FUSE MTP/AFC directories and recognized ifuse, jmtpfs or simple-mtpfs mounts. Known product identifiers resolve to commercial names offline. Select a volume to browse it separately. A USB connection alone may provide no readable files. iOS exposes only authorized folders. Protected content and private app storage remain unavailable.

The browser reads files in place, loads metadata and previews asynchronously and stops playback when the mount disappears. A temporary playback queue keeps the previous music session in SQLite. There are no device write actions. Physical phone compatibility remains unverified.

### Playback and output

- Video ends at EOF even when music repeat is enabled. Choose another film manually. Video library previews preserve the music queue. Window geometry is saved. Wayland controls placement.
- mpv negotiates decoding and PCM output independently. With a missing selected device, DrakoWave requests the default route with passthrough disabled. Compressed passthrough remains opt-in because advertised formats alone cannot verify the receiver chain.
- Ctrl+I separates source information, decoder output, filters, renderer target, drops and the live audio endpoint when available. KDE HDR state describes the desktop. The OpenGL video surface uses SDR. PQ and HLG request BT.709 with a BT.1886 target. For detected Dolby Vision profiles 5, 7 and 8 the player requests software decoding and FFmpeg libplacebo processing of frame metadata. Missing metadata, filters or Vulkan support can cause failure or incorrect colors. Native Dolby Vision, enhancement layers and Profile 5 color accuracy remain unverified.

## Features

- **Music and video** — Play local files with libmpv, seek through a track, adjust volume, shuffle playback or repeat a music track.
- **Playlists** — Create, name, duplicate and export multiple lists. DrakoWave automatically saves changes, the active list and each list’s selected track.
- **Artwork** — See embedded images, nearby cover files and playlist thumbnails. Online lookup is optional and off by default.
- **Appearance** — Choose Vetro, iPod Classic, iPod Nano or Barra. Save named combinations of shell color, control color and transparency.
- **Desktop controls** — Use MPRIS playback controls and the system tray on compatible desktops.

### Media formats

DrakoWave recognizes the following file extensions when adding media. Playback depends on the container, codecs and installed libmpv build. Individual format and codec combinations have not all been tested.

| Media | Recognized extensions |
| --- | --- |
| Audio | `.mp3`, `.flac`, `.wav`, `.ogg`, `.m4a`, `.opus`, `.aac`, `.wma`, `.oga`, `.alac`, `.aif`, `.aiff`, `.aifc`, `.ape`, `.wv`, `.dsd`, `.dsf`, `.dff`, `.ac3`, `.eac3`, `.dts`, `.thd`, `.mka` |
| Video | `.mp4`, `.mkv`, `.avi`, `.webm`, `.mov`, `.m4v`, `.wmv`, `.flv`, `.mpeg`, `.mpg`, `.ts`, `.mts`, `.m2ts`, `.vob`, `.3gp`, `.ogv` |

### Tested media

Earlier live tests used synthetic H.264/AAC MKV and 10-bit HEVC 4K at 59.94 fps on a Radeon RX 9070 XT. Silent FLAC reached PipeWire. The [release notes](RELEASE-v0.2.1-beta-rc1.md) distinguish decoder checks from displayed frames and hardware verification.

## Screenshots

![Home during playback of a synthetic video](docs/home.png)
![Internal video playback after seeking in the red and blue test clip](docs/video.png)

## System requirements

See [USB requirements](INSTALL.md#usb-support) for automatic mounts. Missing phone tools do not block startup.

| Component | Reference environment and requirements |
| --- | --- |
| Linux | **CachyOS x86-64** is the tested platform. Arch Linux uses the same installation steps below and has not been tested independently. Other distributions and architectures are unverified. |
| Desktop | A graphical session, working graphics drivers and audio output. MPRIS uses the session D-Bus. Tray controls require a desktop with system tray support. |
| Python | Python 3.14.10 was tested. No minimum version has been established. |
| Playback | Install the system `mpv` package, including the shared libmpv library. The reference version is mpv 0.42.0. Install FFmpeg for ffprobe stream classification. Both source and local builds need libmpv. |
| Interface | Qt 6 with PyQt6 6.12.2, including Qt Widgets and Qt D-Bus. The virtual environment uses the Qt runtime supplied through PyQt6 dependencies. |
| Python libraries | [requirements.txt](requirements.txt) pins PyQt6, python-mpv 1.0.8, Mutagen 1.48.1 and Pillow 13.0.0. |

## Installation

Follow the [per-user installation guide](INSTALL.md). After extracting the release and preparing a dedicated .venv with the pinned requirements, run `./install-user.sh`. Open **DrakoWave** from the applications menu or run `~/.local/bin/drakowave`.

### Back up your playlists

Close DrakoWave before backing up, updating or restoring. After saving your first playlist, run the following to create a dated copy of your library and preferences outside the project.

```bash
backup="$HOME/DrakoWave-backup-$(date +%Y%m%d-%H%M%S)"
cp -a "$HOME/.config/beatframe" "$backup" && ls -l "$backup"
```

For the development version, check that the backup contains `library-v2.sqlite3`. Back up your media separately. Playlists store paths, so keep the original folder structure. To restore with the player closed, first move the current profile to a separate safe location. Restore the complete saved profile into an empty directory at the original location. Keep database files and any associated journal together.

### Playlist migration and downgrade (development branch)

The first start creates a private backup of existing playlist JSON files and imports `playlists.json` version 1, falling back to `playlist.json` only if the former is absent. Original JSON files are retained unchanged. A failed validation blocks saving. The SQLite database takes precedence on subsequent starts. Changes made by an older installation to the JSON files are detected but never merged automatically.

From the source folder with the player closed, the following commands create a verified SQLite backup and a separate version 1 library for an older installation. Both require a new destination file.

```bash
.venv/bin/python -m library_store backup "$HOME/.config/beatframe" "$HOME/drakowave-backup.sqlite3"
.venv/bin/python -m library_store export-v1 "$HOME/.config/beatframe" "$HOME/drakowave-v1.json"
```

For recovery, place a copy of the SQLite backup named `library-v2.sqlite3` in a fresh profile. For downgrade, place the version 1 export as `playlists.json` in a separate clean profile for the older version. The export preserves the lists, their order, duplicate paths, cursors and active list. Only the SQLite backup includes the playback queue, listening position, favorites, listening history and custom artwork. The development version upgrades SQLite schemas 2 and 3 to 4 in a transaction, retaining the filename. Back up the database before upgrading if you need to run an earlier development build. Never replace the only copy of an existing profile.

### Update or uninstall

Back up the profile before updating. Repeat the installer from a fresh release directory. Run `./uninstall-user.sh` to archive the installation and remove the menu entry. See [rollback instructions](INSTALL.md#update-and-rollback).

## User guide

### Add music and video

Drag local files into the window or select the folder button (**Apri file o cartella**) to add a directory and its subfolders. To add individual files without replacing the playback queue, use **Playlist → right-click → Aggiungi brani…**. Double-click a playlist row to play it.

### Organize playlists

Open **Playlist** or **LISTA** and use the selector to switch lists. Switching, editing or deleting lists leaves playback and its queue intact. Double-clicking a row or opening files starts a new queue from that list. Previous and Next follow the queue even when another list is open. The queue is restored on launch. When the saved file is available and seekable, DrakoWave prepares it **paused** at the saved position. Press Play to continue. Shuffle uses each occurrence once per cycle and Previous retraces the shuffle history.

| Action | Italian control |
| --- | --- |
| Create a list | **right-click → Nuova playlist…** |
| Rename or copy the active list | **right-click → Rinomina…** or **Duplica…** |
| Remove a selected track | **Rimuovi** or **Delete** with the list focused |
| Delete a list | **right-click → Elimina playlist…** |
| Save the library immediately | **Salva playlist** |
| Export the active list’s paths and track index | **right-click → Esporta JSON…** |

Use **Ctrl+F** to search the current view by filename, title, artist or album. The filter updates after 150 ms. Local metadata can appear progressively. Double-clicking a filtered playlist row plays from the full list. **Riproduci risultati** plays only matches.

- Select rows with Ctrl, Shift or Ctrl+A. Right-click to play, copy or move tracks, view track details, change artwork or remove a selection. **Sposta in playlist** preserves the original files and selection order. **Ctrl+Enter** plays the selection. **Ctrl+Z** in the list restores the last removal if the destination has not changed.
- Drag rows within an unfiltered playlist, or use **Alt+Up/Down**. Drop on the selector to choose a playlist. Drop local files or folders in the panel to import without starting playback. Escape clears a search, cancels an active folder scan or closes the panel.
- Existing favorites and history are retained in SQLite and hidden from navigation. Custom images are copied into SQLite. A track image applies to all occurrences of its path. Playlist images belong to individual lists. Media tags stay untouched.

DrakoWave saves the current queue occurrence and elapsed time approximately every 10 seconds during playback, after a pause or seek settles, and on normal exit. After a crash, the last completed save is used. A missing file keeps its position for a later retry. A change in file size or modification time invalidates the saved time. Playback precision depends on the media and decoder.

Removing entries or deleting playlists leaves the original media on disk. A single-list export does not contain the full library.

### Control playback and appearance

Use **Play / Pausa**, **Precedente** and **Successivo** to control playback. Drag the progress slider to seek and the volume slider to adjust sound. Toggle **Casuale** for shuffle or **Ripeti brano** to loop a music track.

Open **Impostazioni → Aspetto** (Ctrl+,) to change skin and colors. The first launch imports legacy colors. **Ripristina questa skin** restores its defaults. Use **Libreria e copertine** to save music folders and import audio into the active list.

On supported desktops, use the tray menu for playback, **Mostra / Nascondi** to show or hide the window and **Esci** to quit. MPRIS exposes playback status, title, artist and a temporary local artwork URL to desktop clients and supports basic transport controls.

### Manage cover art

DrakoWave looks for embedded art first, then nearby images, then cached downloads. To supply artwork yourself, place an image beside the track.

- For one track, match its base name, for example `Sunrise.flac` and `Sunrise.jpg`.
- For an album, use `cover`, `folder`, `front`, `artwork` or `album` with a lowercase `.jpg`, `.jpeg`, `.png` or `.webp` extension. In folders with multiple media files, the album tag must match the folder name for shared artwork to apply, ignoring case.

To enable optional lookup, open **Impostazioni → Libreria e copertine** and check **Cerca online con MusicBrainz e Cover Art Archive**. Uncheck it to disable future searches. The preference persists across launches.

## Privacy and storage

DrakoWave retains the original `beatframe` configuration directory for compatibility.

| Location | Contents |
| --- | --- |
| `~/.config/beatframe/library-v2.sqlite3` | Playlists, ordered occurrences, active list, queue, cursors, listening position and file size/modification time |
| `~/.config/beatframe/backup-v1-*/` | Original JSON snapshots from migration |
| `~/.config/beatframe/playlists.json` | Version 1 library retained after migration |
| `~/.config/beatframe/playlist.json` | Legacy list imported when the new library is absent and retained after migration |
| `~/.config/beatframe/settings.json` | Theme and online artwork preference |
| `~/.cache/drakowave/covers/` | Downloaded artwork, also available when online lookup is disabled |

**Online artwork lookup is off by default.** When enabled, missing covers can trigger requests for the current track or visible playlist thumbnails.

1. For eligible tags, DrakoWave sends the case-normalized **album artist** (falling back to track artist) and **album title** in an HTTPS search query to MusicBrainz.
2. For a matching release, it requests the front image from Cover Art Archive using the **MusicBrainz release ID**. Image requests may follow redirects.
3. The requests identify DrakoWave and its version through the User-Agent header. Servers receiving requests can see the connecting IP address. The lookup does not upload media files, local paths, playlist names or a separate track-title field.

Disabling lookup leaves cached images on disk. To clear them, close the player and remove the contents of the cover cache using your file manager. Review exported playlists before sharing them because paths may reveal your account name and directory structure.

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| The window does not open | Run `.venv/bin/python player.py` from the source folder in a graphical desktop session. Read the first error in the terminal. For Qt platform errors, check the desktop session and Qt plugin dependencies. |
| Missing Python module | Run `.venv/bin/python -m pip install -r requirements.txt` and then `.venv/bin/python -m pip check`. |
| libmpv cannot load | Run `mpv --version` and check that the system `mpv` package is installed. The Python binding needs the shared library. |
| No sound or playback fails | Check the player volume, desktop mixer and output device. Try the same file with `mpv "/full/path/to/file.flac"`, substituting its real path. If it also fails there, check the file, codecs and system audio setup. |
| Artwork is missing | Check the embedded image, filename and album folder rules. Restart after changing local files. Online lookup needs usable artist and album tags. Only simulated service responses have been tested. |
| A file moved or disappeared | Reconnect the drive or restore the original path. Otherwise add the file from its new location and remove the stale entry from each affected playlist. |

### Report a bug

Search [GitHub Issues](https://github.com/itsryu10/DrakoWave/issues) before opening a report. Include the release tag, distribution, desktop, installation method, Python and mpv versions, steps to reproduce, expected result and actual behavior. Redact personal paths, playlist contents and private metadata from logs and screenshots.

### Run the tests

From the source folder, install FFmpeg for the generated audio fixtures and run the test suite with Qt in offscreen mode.

```bash
QT_QPA_PLATFORM=offscreen .venv/bin/python -m unittest discover -v
```

Run the live video check from the checkout with `PYTHONPATH=. QT_QPA_PLATFORM=wayland .venv/bin/python packaging/check_video.py`. Repeat with `xcb` under XWayland. This opens a test window and generates temporary media using FFmpeg.

## Roadmap

Planned areas of work, with no scheduled release dates, include

- Improve audio output handling and playback error reporting.
- Reduce resource use when browsing large collections.
- Improve playlist organization and recovery of missing files.
- Explore native Linux packaging and distribution.

## Author & Acknowledgments

DrakoWave is an independent open-source media player created, designed, developed, and maintained by **itsryu10**.

The project reflects the author's vision, creative direction, technical decisions, and commitment to delivering a modern and customizable multimedia experience on Linux.

OpenAI ChatGPT and Codex were used as AI-assisted development tools to support the implementation, optimization, debugging, testing, and documentation of the project.

DrakoWave is an independent project and is not officially affiliated with or endorsed by OpenAI.

## License

DrakoWave is licensed under the [GNU General Public License v3.0 only](LICENSE) (`GPL-3.0-only`). See [third-party notices](THIRD_PARTY.md) for dependency licenses.
