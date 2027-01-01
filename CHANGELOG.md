# Changelog

## DrakoWave v0.2.3 RC2 (unreleased)

- Install from source in an isolated Python environment with a per-user launcher and menu icon. See the [distribution guide](docs/SOURCE.md).
- Handle the loadfile argument layouts used by mpv 0.37 and newer releases.
- Switch between English and Italian during playback. Browse settings by category and hover over controls for help.
- Customize skin colors independently, share presets as JSON and scroll long titles.
- Inspect the active renderer, decoder and dropped frames in Diagnostics.
- Recognize release candidate tags on the Beta channel even when GitHub marks a release as regular.

## v0.2.3-beta RC1

- Ship a native Pacman package with system dependencies, desktop integration and optional phone tools. Retire the per-user installer and experimental AppImage scripts.
- Separate source, assets, resources, tests, packaging and documentation. Share the installed icon set and update resource paths.
- Refresh the homepage, screenshots, release links, migration and build guides. See [release notes](docs/releases/RELEASE-v0.2.3-beta-rc1.md).

## v0.2.2-beta RC1

- Keep artwork, metadata, transport and volume separate on resize. Add layout regression coverage across all skins.
- Include offline phone names, separate volume browsing, access diagnostics and opt-in dependency installation.
- Verify MPRIS artwork on an isolated bus. See [release notes](docs/releases/RELEASE-v0.2.2-beta-rc1.md).

## v0.2.1-beta RC1

- Prevent opaque native siblings during video initialization and style menu popups.
- Add USB detection, pairing, read-only mounting, retry and owned-volume cleanup.
- Add desktop and simulated phone regression tests. See [release notes](docs/releases/RELEASE-v0.2.1-beta-rc1.md).

## v0.2.0-beta RC1

- Source-only beta with per-user installation, archived uninstall and rollback. AppImage work is suspended until Stable.
- Added read-only device browsing for mounted MTP/AFC folders, search, preview and disconnect handling.
- Restored shell alpha updates and desktop artwork URLs. Right-click playlist actions support moving several occurrences together.
- Video remembers geometry and stops at EOF. Library previews preserve the previous music session.
- Added per-file SDR targets, a libplacebo conversion path, delayed video start until window setup and live output diagnostics.

- Frameless video now uses the full viewport. Skin-matched playback controls fade over the image without resizing it. Esc restores windowed playback.
- DrakoWave branding, a separate extended Home, asynchronous artwork in Music and album search.
- Qt OpenGL now renders libmpv frames directly. Double-click toggles full screen, idle controls hide and the seek slider requests precise positions.
- Added 3GP recognition and live framebuffer checks.
- Added the official dragon logo and a text-free variant for small icons.
- Top navigation replaces the sidebar. Music and video now have independent folder catalogs with stream inspection, search, refresh and cached video thumbnails.
- Nine palettes across all skins, percentage transparency, rename and removal of personal combinations.
- Live media diagnostics, chapter selection, additional local formats, optional passthrough, audio continuity settings, VA-API selection, synchronization and HDR tone-mapping controls.
- Vetro, iPod Classic, iPod Nano and Barra support compact and expanded modes, live color and transparency controls, saved presets and migration of legacy colors.
- The library retains playlist search, multi-selection, drag and drop, custom artwork, SQLite sessions, independent playback queue and resume. Favorites and history remain stored and hidden.
- Music and video filters use ffprobe for ambiguous containers. Video uses a dedicated window with track selectors and full screen on the same libmpv session.
- Settings now cover audio, video, playback, appearance, library folders and artwork, desktop integration and updates.
- Stable and Beta channels support manual and optional startup checks. Automatic installation remains disabled.
- Internal Arch package using system libraries and FFmpeg.

## v0.1.0-beta (prerelease)

First public beta candidate.

### Added

- Local audio and video playback through libmpv with seeking, volume, shuffle and single-track repeat.
- Folder loading, file selection and drag and drop.
- Named playlists with automatic numbering, duplication, renaming, confirmed deletion and JSON export.
- Atomic library saves, restoration of the active playlist and track selection, and migration from the original single playlist.
- Local and embedded artwork, playlist thumbnails and optional online cover lookup.
- Nine themes, system tray controls and MPRIS integration.
- Linux desktop launcher and PyInstaller build instructions.

### Known limitations

- Changing playlists stops playback.
- Online artwork lookup has not been verified against live services.
