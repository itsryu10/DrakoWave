# Distribution and attribution

DrakoWave source, artwork and the [offline model catalog](phone-models.md)
are distributed under [GPL-3.0-only](../LICENSE). The AppStream metadata
declares CC0-1.0. The release tag includes the Python sources and packaging
scripts. Keep these available with each package and retain notices in forks.

Pacman supplies the following components separately. No interpreter, wheels,
codecs, Qt plugins or shared libraries are copied into the package.

| Component | Credits and licensing |
| --- | --- |
| Python | Python Software Foundation and contributors, PSF and historical notices |
| PyQt6 and Qt 6 | Riverbank Computing, GPLv3 edition. The Qt Company and contributors, module-specific LGPL/GPL terms |
| python-mpv | Sebastian Götte, GPL-2.0-or-later or LGPL-2.1-or-later |
| mpv | mpv, mplayer2 and MPlayer contributors, GPL/LGPL per build |
| FFmpeg | FFmpeg developers, licensing varies with enabled codecs and filters |
| Mutagen | Michael Urman and contributors, GPL-2.0-or-later |
| Pillow | PIL and Pillow contributors, MIT-CMU |

Check the installed package metadata and distribution license files for the
exact builds, including optional USB and desktop tools. Bundling third-party
binaries requires a separate review of notices, source and relinking rights.

The source installer uses the same application license. It installs Python
dependencies as wheels in a private environment. Their license notices are
available in the installed distribution metadata. System libraries and
codecs come from the user's Linux distribution.
