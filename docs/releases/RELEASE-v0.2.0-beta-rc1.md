# DrakoWave v0.2.0-beta RC1

Release notes covering changes since v0.1.0-beta. The approved dragon logo appears on Home and in About. A text-free variant serves small desktop and tray icons.

![DrakoWave logo](https://raw.githubusercontent.com/itsryu10/DrakoWave/v0.2.0-beta-rc1/icon.png)

![Extended Home with a synthetic video](https://raw.githubusercontent.com/itsryu10/DrakoWave/v0.2.0-beta-rc1/docs/home.png)
![Blue test frame after seeking, with subtitles and track selectors](https://raw.githubusercontent.com/itsryu10/DrakoWave/v0.2.0-beta-rc1/docs/video.png)

## Browse and organize

- DrakoWave opens the extended layout on Home. Jump to playlists, tagged albums
  or videos without stopping playback. Music and Video scan independent folders,
  cache stream information and provide separate searches.
- Switch between compact and extended layouts with Ctrl+L. Choose Vetro,
  iPod Classic, iPod Nano or Barra, adjust RGB, HEX and transparency, try nine
  palettes and save, rename or remove personal combinations.
- SQLite preserves named playlists, item order, duplicates, playback queue,
  custom artwork and resume points. Search metadata, select multiple rows,
  reorder by dragging and right-click to copy or move tracks across playlists. Migration keeps the
  original JSON files. See [backup and recovery](https://github.com/itsryu10/DrakoWave/blob/v0.2.0-beta-rc1/README.md#back-up-your-playlists).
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
- Stable and Beta discovery remain available in Settings.
  Update installation is disabled.
- MPRIS includes local artwork URLs. Transparency adjustments repaint the shell independently of text, artwork and video.
- Resize video at any corner or edge. Window geometry is saved subject to compositor placement rules. Video stops at natural EOF and exits fullscreen, even with music repeat enabled. Video library playback preserves the music session.
- **Dispositivi** browses accessible MTP and AFC mounts in read-only mode. Unlock the phone and authorize file access in Linux first. Search or play music and videos directly. Scanning runs in the background. Disconnection stops device playback.

## Verification and limits

93 automated tests passed on CachyOS. Wayland and XWayland checks covered shell alpha across eight layouts, tray availability, readable MPRIS artwork changing between two silent FLAC files, and H.264/AAC MKV playback with red and blue framebuffer samples, seek, track switching, resizing, fullscreen restoration, fading controls and automatic close. PipeWire received stereo PCM. These tests do not measure acoustic output or the final KDE applet display.

A short synthetic 3840 × 2160 HEVC Main10 clip at 59.94 fps used VA-API copy decoding on a Radeon RX 9070 XT. Starting after surface setup reduced the observed output drop count from 16 to 1 in two short runs. Results depend on content and hardware.

Separate synthetic decoder checks used null output.

- Audio included MP3, AAC, M4A, ALAC, FLAC, AIFF, Ogg Vorbis, Opus, WavPack, WAV, AC-3, E-AC-3, TrueHD and DTS.
- Video included MP4, MOV, M4V, AVI, WMV, FLV, MPEG, TS, M2TS, VOB, WebM and MKV with H.264, MPEG-4, WMV2, FLV1, MPEG-2, VP8, VP9, AV1 and HEVC. Additional HEVC fixtures included 4K PQ, 8K HLG and 12-bit samples.

The embedded renderer uses SDR. KDE HDR state and the actual video signal are separate. A libplacebo filter ran on a synthetic clip. Dolby Vision profile 5, 7 and 8 metadata processing and color accuracy require reference media. Native HDR, HDR10+, VC-1, APE, DSD/DSF/DFF, certified or bit-perfect output, Atmos, DTS-HD MA and DTS:X remain unverified. Automatic audio uses compatible PCM. Enable passthrough only with a verified receiver. A simulated phone mount exercised playback and disconnect. Physical Android and iOS access depends on device permissions and installed mount services.

## Installation

This beta distributes source only. AppImage development and distribution are suspended until the first Stable release. Close the player and back up `~/.config/beatframe`. Install Python, libmpv, FFmpeg and suitable OpenGL drivers through your distribution. Download and extract the source archive, then run these commands from its directory as your normal user.

```bash
python -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
./install-user.sh
"$HOME/.local/bin/drakowave"
```

See the [installation, upgrade and rollback guide](https://github.com/itsryu10/DrakoWave/blob/v0.2.0-beta-rc1/INSTALL.md). Run `./uninstall-user.sh` to archive the installed version.

GPL-3.0-only. Created by itsryu10 with development assistance from OpenAI ChatGPT and Codex.
