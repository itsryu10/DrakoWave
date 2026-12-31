# DrakoWave licensing and RC1 binary review

DrakoWave is GPL-3.0-only. See [LICENSE](LICENSE). The source repository
contains the application, its artwork, tests and packaging instructions.
The RC1 AppImage is withheld. The following notes describe that particular
local build. They do not grant permission to redistribute its dependencies.

## Attribution and component scope

- CPython 3.14.10 belongs to the Python Software Foundation and contributors.
  Preserve the PSF and historical license notices.
- PyQt6 6.12.2 is by Riverbank Computing Limited. Its source archive supplies
  GPLv3. Qt is by The Qt Company and contributors. Check each Qt module,
  platform and image plugin, translation and embedded component separately.
  The PDF plugin pulls in Qt PDF and Chromium-derived code.
- Mutagen by Michael Urman and contributors is GPL-2.0-or-later.
  python-mpv 1.0.8 by Sebastian Götte offers GPL-2.0-or-later or
  LGPL-2.1-or-later. Pillow incorporates PIL by Secret Labs AB and work by
  Fredrik Lundh, Jeffrey A. Clark and contributors.
- mpv 0.42.0 credits the mpv, mplayer2 and MPlayer contributors.
  The local FFmpeg 9.1 build enables GPL and version 3. Its libavcodec
  links x264 and Xvid. The package database says GPL-2.0-only for both.
  The inspected upstream headers allow later versions. Resolve the scope
  of all compiled files and patches before relying on that permission.
- PyInstaller 6.22.3 credits the PyInstaller development team, Giovanni Bajo
  and McMillan Enterprises. Preserve the bootloader exception and its scope.
- The [type 2 runtime](https://github.com/AppImage/type2-runtime/tree/fedfad5)
  credits probonopd and contributors. Include its MIT notice and the applicable
  notices and build materials for musl, libfuse, squashfuse, zstd and zlib.

## Binary release checklist

1. Match the actual payload, embedded Python archives and static runtime
   components to exact revisions, build recipes, patches and notices. A
   package-level license label or a link to the current upstream branch
   cannot establish what was shipped.
2. Provide corresponding sources and build scripts for covered components
   alongside the release, under their applicable terms. Include the project's
   exact source and the dependency-specific notices, license texts and any
   required modification statements. See [GPLv3 §6](https://www.gnu.org/licenses/gpl-3.0.html#section6)
   and [FFmpeg licensing](https://ffmpeg.org/legal.html).
3. For libraries distributed under LGPL terms, document the applicable
   replacement or relinking route and preserve modification and debugging
   rights. See [LGPLv3 §4](https://www.gnu.org/licenses/lgpl-3.0.html#section4)
   and [LGPLv2.1 §6](https://www.gnu.org/licenses/old-licenses/lgpl-2.1.html#section6).
   The dynamic QtCore path was tested using an external copy of the same
   ABI version. This check does not cover statically linked runtime libraries.
4. Rebuild and verify from the collected materials. Check release links
   anonymously and keep the sources accessible with the binary.

For the extracted candidate, run the image with `--appimage-extract` in a
fresh directory. Back up the library under `squashfs-root/usr/bin/_internal/`,
substitute an ABI-compatible build with the same SONAME and launch
`./squashfs-root/AppRun` from that directory. Check the mapped library and
test playback. The original image remains unchanged. This method applies only
to shared libraries loaded from that directory.
