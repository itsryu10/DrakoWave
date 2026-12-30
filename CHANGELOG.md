# Changelog

## v0.2.0-beta RC1 (local candidate)

- Responsive Draco navigation, playlist search, media filters and inline favorites. Existing profiles retain their selected theme.

- SQLite sessions, independent queue, resume, multi-selection, favorites, opt-in history and artwork overrides.
- Separate playback and desktop integration modules, atomic preferences and faster large queue edits.
- Five additional palettes, optional release checks and a prototype signed user update path.
- Internal Arch package using system libraries.

## v0.1.0-beta (unreleased)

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
