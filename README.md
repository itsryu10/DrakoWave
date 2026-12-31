<p align="center">
  <img src="DrakoWave-logo.png" width="128" height="128" alt="DrakoWave logo">
</p>

<h1 align="center">DrakoWave</h1>

<p align="center">
  <strong>A Linux desktop player for your local music and video collection</strong>
</p>

<p align="center">
  <a href="RELEASE-v0.2.0-beta-rc1.md"><img src="https://img.shields.io/badge/version-v0.2.0--beta--rc1-7957d5" alt="Version v0.2.0-beta-rc1"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-GPL--3.0--only-238636" alt="License GPL-3.0-only"></a>
  <img src="https://img.shields.io/badge/Linux-x86__64-30363d?logo=linux&amp;logoColor=white" alt="Linux x86-64">
  <img src="https://img.shields.io/badge/Python-3.14-3776ab?logo=python&amp;logoColor=white" alt="Python 3.14">
</p>

DrakoWave brings playback, artwork and named playlists together in a PyQt6 interface powered by **libmpv**. Keep your files where they are, build different playlists from the same collection and switch between a full player and a compact bar. The interface is in **Italian**. This guide uses the labels you will see on screen.

> [!IMPORTANT]
> **Private RC1 candidate.** The AppImage is intended as the primary download after release review. [Launch and rollback guide](INSTALL.md) · [Changes since the first beta](RELEASE-v0.2.0-beta-rc1.md).

[Features](#features) · [Screenshots](#screenshots) · [Requirements](#system-requirements) · [Installation](#installation) · [User guide](#user-guide) · [Privacy](#privacy-and-storage) · [Troubleshooting](#troubleshooting) · [Roadmap](#roadmap)

## Local candidate v0.2.0-beta RC1

Use **LISTA** (Ctrl+L) to switch between the compact player and the library. **Home** opens in extended mode with playlist cards, tagged albums, video previews and library totals. Use the top navigation to open **Playlist**, **Musica** or **Video**. The catalogs scan independent folder lists from **Impostazioni → Libreria e copertine** and **Libreria video**. Choose **Aggiorna** to rescan. Removing a folder leaves files and existing playlists intact. Video previews and stream information are cached under `~/.cache/drakowave/catalog`. Clear that cache with the application closed if you want to discard previews. Unreadable files are omitted from catalogs. Playlist editing remains available separately. On narrow windows the playlist chooser replaces the second column. Video opens in a dedicated window sharing the same libmpv session. Drag the video to move its frameless window or drag an edge to resize. Double-click or press F for full screen with the original aspect ratio. Esc restores the previous window and aspect preference. Move the pointer to reveal the skin-matched controls. The overlay and pointer fade from view after about three idle seconds. Text subtitles move above the overlay while it is visible.

Open **ⓘ** or press **Ctrl+I** in the main window for live technical information. The reported audio rate is measured at mpv’s output. The renderer target describes the application output. Subsequent mixing and the actual display signal require external verification. Leave passthrough disabled unless the receiver and link support the selected formats. With passthrough the receiver may control volume. Gapless output depends on format changes and decoder handoff. No sample rate is forced. Native DSD, bit-perfect output and Dolby Vision output are unverified.

**Aspetto** includes nine reusable palettes for each skin. Select a palette, adjust shell, controls and transparency, then save a personal copy. Only personal combinations can be renamed or deleted.

See [Arch and CachyOS testing](packaging/README.md). This branch is under development. **Impostazioni → Aggiornamenti** offers manual checks and optional checks at startup. **Stable** excludes prereleases. **Beta** includes both stable releases and prereleases. Checks contact GitHub and are off by default.

The local candidate has no production verification key. Checks can report available versions but network installation stays disabled. A managed installation with an official key requires confirmation, an authentic signed manifest for a newer version and a matching SHA-256 digest. The per-user launcher can switch back to a retained previous build after closing DrakoWave with `python ~/.local/share/drakowave/current/updates.py --rollback`. This switches the application only. Back up the entire profile before changing versions.

## Features

- **Music and video** — Play local files with libmpv, seek through a track, adjust volume, shuffle playback or repeat the current item.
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

## Screenshots

![Home during playback of a synthetic video](docs/home.png)
![Internal video playback after seeking in the red and blue test clip](docs/video.png)

## System requirements

The table covers source builds. For AppImage requirements see [INSTALL.md](INSTALL.md).

| Component | Reference environment and requirements |
| --- | --- |
| Linux | **CachyOS x86-64** is the tested platform. Arch Linux uses the same installation steps below and has not been tested independently. Other distributions and architectures are unverified. |
| Desktop | A graphical session, working graphics drivers and audio output. MPRIS uses the session D-Bus. Tray controls require a desktop with system tray support. |
| Python | Python 3.14.10 was tested. No minimum version has been established. |
| Playback | Install the system `mpv` package, including the shared libmpv library. The reference version is mpv 0.42.0. Install FFmpeg for ffprobe stream classification. Both source and local builds need libmpv. |
| Interface | Qt 6 with PyQt6 6.12.2, including Qt Widgets and Qt D-Bus. The virtual environment uses the Qt runtime supplied through PyQt6 dependencies. |
| Python libraries | [requirements.txt](requirements.txt) pins PyQt6, python-mpv 1.0.8, Mutagen 1.48.1 and Pillow 13.0.0. |

## Installation

Start with the [AppImage guide](INSTALL.md). The following instructions cover building from source once the RC1 tag is published.

Use a terminal on an up-to-date CachyOS or Arch Linux desktop. Run commands as your normal user. Only system package installation needs `sudo`. The examples use Bash and `~` means your home directory.

### 1. Install system dependencies

```bash
sudo pacman -S --needed python python-pip mpv ffmpeg
```

### 2. Get the source

Choose **one** method. Both should leave your terminal in the folder containing `player.py`, `requirements.txt` and `drakowave.spec`.

**Download a ZIP from GitHub**

1. Open [DrakoWave releases](https://github.com/itsryu10/DrakoWave/releases) and select **v0.2.0-beta-rc1**.
2. Under **Assets**, download **Source code (zip)**.
3. Extract the archive using your file manager. Open the extracted folder containing `player.py`, right-click an empty area and choose **Open in Terminal**.

**Clone the release with Git**

```bash
sudo pacman -S --needed git
cd "$HOME"
git clone https://github.com/itsryu10/DrakoWave.git
cd DrakoWave
git switch --detach v0.2.0-beta-rc1
```

Git’s detached HEAD message is expected when selecting a release tag.

### 3. Create a virtual environment and run DrakoWave

The virtual environment keeps the project’s Python packages separate from system Python.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python player.py
```

For future launches, open a terminal in the same source folder and run the following command. No activation is needed.

```bash
.venv/bin/python player.py
```

### Build a local executable

This step is optional. Close the player and run these commands from the source folder. The supplied PyInstaller specification bundles the application, icon and license. Keep system mpv installed.

```bash
sudo pacman -S --needed binutils
.venv/bin/python -m pip install PyInstaller==6.22.3
.venv/bin/python -m PyInstaller --distpath dist/v0.2.0-beta-rc1 --workpath build/v0.2.0-beta-rc1/final drakowave.spec
./dist/v0.2.0-beta-rc1/drakowave
```

### Add DrakoWave to the applications menu

Close the test build. The scripts expect the executable, icon and desktop entry in their own directory. Prepare a separate copy for this version and install it for your account.

```bash
mkdir -p dist/menu-v0.2.0-beta-rc1
cp dist/v0.2.0-beta-rc1/drakowave icon.png drakowave.desktop install.sh uninstall.sh dist/menu-v0.2.0-beta-rc1/
sh dist/menu-v0.2.0-beta-rc1/install.sh
```

The installer puts the executable in `~/.local/bin/drakowave` and the launcher and icon under `$XDG_DATA_HOME` (default `~/.local/share`). It refuses to overwrite existing files. Search for **DrakoWave** in your applications menu. Sign out and back in if the menu has not refreshed.

**Keep the entire `dist/menu-v0.2.0-beta-rc1` folder unchanged.** The uninstaller compares these copies with the installed files before removing anything.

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

### Uninstall

If you installed the menu entry, close DrakoWave and run this from the original source folder under the same account and XDG settings.

```bash
sh dist/menu-v0.2.0-beta-rc1/uninstall.sh
```

The script removes only matching installed files. If a comparison fails, check that you have the original installation folder for that version. Your playlists, settings, cover cache and media remain in place.

If you only ran from source, skip the script. Once any menu installation has been removed, you can discard the source folder and its virtual environment after checking for personal files or exports inside it.

### Update to a later release

1. Close the player, [back up your playlists](#back-up-your-playlists) and read the new release notes for migration instructions.
2. Keep the existing installation until you have tested the new build and verified recovery.
3. For ZIP downloads, extract the new release into a fresh folder. For Git, run the commands below in your clone and enter the exact tag shown on GitHub.

   ```bash
   git fetch --tags origin
   read -r -p "Release tag: " release
   git switch --detach "refs/tags/$release"
   ```

4. Follow the new release’s dependency and startup instructions. Check your playlists before discarding the backup. Rebuild and reinstall the menu entry if desired.

## User guide

### Add music and video

Drag local files into the window or select the folder button (**Apri file o cartella**) to add a directory and its subfolders. To add individual files without replacing the playback queue, use **Playlist → Gestisci → Aggiungi brani…**. Double-click a playlist row to play it.

### Organize playlists

Open **Playlist** or **LISTA** and use the selector to switch lists. Switching, editing or deleting lists leaves playback and its queue intact. Double-clicking a row or opening files starts a new queue from that list. Previous and Next follow the queue even when another list is open. The queue is restored on launch. When the saved file is available and seekable, DrakoWave prepares it **paused** at the saved position. Press Play to continue. Shuffle uses each occurrence once per cycle and Previous retraces the shuffle history.

| Action | Italian control |
| --- | --- |
| Create a list | **Gestisci → Nuova playlist…** |
| Rename or copy the active list | **Gestisci → Rinomina…** or **Duplica…** |
| Remove a selected track | **Rimuovi** or **Delete** with the list focused |
| Delete a list | **Gestisci → Elimina playlist…** |
| Save the library immediately | **Salva playlist** |
| Export the active list’s paths and track index | **Gestisci → Esporta JSON…** |

Use **Ctrl+F** to search the current view by filename, title, artist or album. The filter updates after 150 ms. Local metadata can appear progressively. Double-clicking a filtered playlist row plays from the full list. **Riproduci risultati** plays only matches.

- Select rows with Ctrl, Shift or Ctrl+A. Right-click or use **Gestisci** to copy, schedule playback, apply artwork or remove a selection. **Ctrl+Enter** plays the selection. **Ctrl+Z** in the list restores the last removal if the destination has not changed.
- Drag rows within an unfiltered playlist, or use **Alt+Up/Down**. Drop on the selector to choose a playlist. Drop local files or folders in the panel to import without starting playback. Escape clears a search, cancels an active folder scan or closes the panel.
- **Riproduci dopo** gives the selected block priority even in shuffle mode.
- Existing favorites and history are retained in SQLite and hidden from navigation. Custom images are copied into SQLite. A track image applies to all occurrences of its path. Playlist images belong to individual lists. Media tags stay untouched.

DrakoWave saves the current queue occurrence and elapsed time approximately every 10 seconds during playback, after a pause or seek settles, and on normal exit. After a crash, the last completed save is used. A missing file keeps its position for a later retry. A change in file size or modification time invalidates the saved time. Playback precision depends on the media and decoder.

Removing entries or deleting playlists leaves the original media on disk. A single-list export does not contain the full library.

### Control playback and appearance

Use **Play / Pausa**, **Precedente** and **Successivo** to control playback. Drag the progress slider to seek and the volume slider to adjust sound. Toggle **Casuale** for shuffle or **Ripeti brano** to loop the current item.

Open **Impostazioni → Aspetto** (Ctrl+,) to change skin and colors. The first launch imports legacy colors. **Ripristina questa skin** restores its defaults. Use **Libreria e copertine** to save music folders and import audio into the active list.

On supported desktops, use the tray menu for playback, **Mostra / Nascondi** to show or hide the window and **Esci** to quit. MPRIS exposes playback status, title and artist to desktop clients and supports basic transport controls.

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
sudo pacman -S --needed ffmpeg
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
