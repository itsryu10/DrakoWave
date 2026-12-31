# DrakoWave v0.2.0-beta RC1

Private release draft covering changes since v0.1.0-beta. The approved dragon logo appears on Home and in About. A text-free variant serves small desktop and tray icons.

![Extended Home with a synthetic video](docs/home.png)
![Blue test frame after seeking, with subtitles and track selectors](docs/video.png)

## Browse and organize

- DrakoWave opens the extended layout on Home. Jump to playlists, tagged albums
  or videos without stopping playback. Music and Video scan independent folders,
  cache stream information and provide separate searches.
- Switch between compact and extended layouts with Ctrl+L. Choose Vetro,
  iPod Classic, iPod Nano or Barra, adjust RGB, HEX and transparency, try nine
  palettes and save, rename or remove personal combinations.
- SQLite preserves named playlists, item order, duplicates, playback queue,
  custom artwork and resume points. Search metadata, select multiple rows,
  reorder by dragging and copy tracks across playlists. Migration keeps the
  original JSON files. See [backup and recovery](README.md#back-up-your-playlists).
- Music rows load artwork asynchronously with placeholders and caching.
  Online lookups require permission. Catalog previews and bounded Home
  selections reduce repeated work when browsing.

## Playback and settings

- The dedicated Qt video window renders libmpv directly into its OpenGL
  framebuffer. This fixes the separate MPV window and black embedded area
  seen on Wayland. Double-click or press F for edge-to-edge full screen with
  the original aspect ratio. Esc restores the window. Skin-matched controls
  overlay the image and disappear with the cursor after three idle seconds.
  Move the pointer to select audio, subtitles and chapters or seek precisely.
- Explore audio device selection, normalization, ReplayGain, equalization,
  gapless settings and optional passthrough. Video settings include hardware
  decoding, synchronization and tone mapping. Ctrl+I opens live diagnostics.
  Desktop controls include MPRIS and the system tray.
- Stable and Beta discovery remain available after the repository rename.
  Automatic AppImage installation is disabled pending trusted signatures.
  Follow the [AppImage guide](INSTALL.md) for download, launch, integration,
  troubleshooting and manual rollback.

## Verification and limits

86 automated tests passed. On CachyOS, live source tests sampled red and blue
frames before and after seeking on Wayland and XWayland, including full screen,
audio track switching, subtitle selection, volume changes and chapter detection.
The AAC test tracks contained silence. The tray was detected.

| Wayland sample containers | Decoder observed with an internal green frame |
| --- | --- |
| MP4, M4V, MOV, M2TS | H.264 |
| MKV | HEVC, AV1 |
| WebM | VP8, VP9 |
| AVI, 3GP | MPEG-4 Part 2 |
| TS, VOB, MPEG | MPEG-2 |
| WMV, FLV | Windows Media Video 8, Sorenson Spark respectively |

These are synthetic samples. VA-API copy decoding was observed for H.264,
HEVC, AV1 and VP9. GPU acceleration, HDR and tone mapping depend on the
display path. Hi-Res output, receiver passthrough, native DSD, bit-perfect
delivery, Dolby certification, sustained synchronization and flicker-free
operation across hardware are unverified.

The private AppImage started on Wayland and XWayland. In isolated sessions,
MPRIS reported Paused, Playing and Paused again after restoring a test profile.

The private AppImage contains CPU-specific dependencies. Other distributions,
older CPUs, Gear Lever and AppImageLauncher remain untested. Distribution is
blocked by the [binary dependency review](THIRD_PARTY.md) and author testing.

GPL-3.0-only. Created by itsryu10 with development assistance from OpenAI
ChatGPT and Codex.
