# Changelog

## v0.2.0-beta RC1 (local candidate)

- Frameless video now uses the full viewport. Skin-matched playback controls fade over the image without resizing it. Esc restores windowed playback.
- DrakoWave branding, a separate extended Home, asynchronous artwork in Music and album search.
- Qt OpenGL now renders libmpv frames directly. Double-click toggles full screen, idle controls hide and the seek slider requests precise positions.
- Added 3GP recognition, live framebuffer checks and a private AppImage recipe. Binary updates remain disabled pending signatures. Distribution clearance remains pending.
- Added the official dragon logo and a text-free variant for small icons.
- Top navigation replaces the sidebar. Music and video now have independent folder catalogs with stream inspection, search, refresh and cached video thumbnails.
- Nine palettes across all skins, percentage transparency, rename and removal of personal combinations.
- Live media diagnostics, chapter selection, additional local formats, optional passthrough, audio continuity settings, VA-API selection, synchronization and HDR tone-mapping controls.
- Vetro, iPod Classic, iPod Nano and Barra support compact and expanded modes, live color and transparency controls, saved presets and migration of legacy colors.
- The library retains playlist search, multi-selection, drag and drop, custom artwork, SQLite sessions, independent playback queue and resume. Favorites and history remain stored and hidden.
- Music and video filters use ffprobe for ambiguous containers. Video uses a dedicated window with track selectors and full screen on the same libmpv session.
- Settings now cover audio, video, playback, appearance, library folders and artwork, desktop integration and updates.
- Stable and Beta channels support manual and optional startup checks. Network installation requires an official verification key, consent, a signed manifest for a newer version and archive verification.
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
