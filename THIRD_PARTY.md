# DrakoWave v0.1.0-beta — copyright and source access

Copyright © 2026 DrakoWave contributors. DrakoWave is distributed under
GPL-3.0-only, without warranty. See LICENSE. The independent components
retain their original copyrights, license choices and disclaimers.

## Linux x86-64 candidate — internal review only

Do not distribute this executable. The license and source collection is incomplete.
In the local archive, legal/files.tsv maps PyInstaller entries to packages.
legal/packages.tsv records local package versions and declarations. A package
can include files under different terms. These declarations do not establish
the license of each individual library. Standard texts are reference copies.
See legal/python-distributions, legal/CPython.txt and the package directories
for collected notices, including NumPy's bundled code and Chromium notices.

- PyQt6 © Riverbank Computing Limited, GPL-3.0-only. Qt is © The Qt Company
  and contributors. Check each Qt module, plugin, translation and embedded
  third-party component, including Qt PDF, against the matching source.
- Mutagen © Michael Urman and contributors, GPL-2.0-or-later.
  python-mpv © 2017–2024 Sebastian Götte, GPL-2.0-or-later or
  LGPL-2.1-or-later. The host supplies libmpv separately.
- Pillow incorporates PIL © Secret Labs AB and work by Fredrik Lundh,
  Jeffrey A. Clark and contributors. Preserve its license and notices.
- CPython © Python Software Foundation and other holders. Preserve the
  historical terms and notices. PyInstaller © PyInstaller Development Team,
  Giovanni Bajo and McMillan Enterprises. See its COPYING.txt for the
  bootloader exception, which does not license other dependencies.

## Source access and outstanding work

The archive includes DrakoWave code, tests, artwork and build instructions
in source/. Copy LICENSE and icon.png into that directory before building.
For a source checkout, use README.md at the repository root.

Before binary distribution, match the package revisions to their upstream
sources and distribution build recipes, including patches, configuration,
build and installation scripts. Record the applicable terms for each file.
Check GPL compatibility, LGPL replacement and relinking rights for the
one-file bundle, file-level MPL/CDDL terms, permissive notices and any
patent terms. Document any applicable exceptions and modifications.

Provide the required corresponding source archives alongside the binary
on the same release page at no extra charge, with checksums, explicit
download links and tested rebuild/relink instructions. Keep them available
while serving the binary. No such dependency source set is available here.
The inventory and project source alone do not fulfill that plan.

## v0.2.0-beta Arch development package

The recipe installs project Python sources, launcher, desktop file, logo and notices.
It excludes PyInstaller, wheels, interpreters, Qt plugins and shared libraries.
The local pacman inventory reports PSF-2.0 for Python, GPL for python-pyqt6,
GPL-2.0-or-later for python-mutagen, GPL-2.0-or-later or LGPL-2.1-or-later
for python-mpv, MIT-CMU for python-pillow, Apache-2.0 for OpenSSL and
GPL/LGPL options for Qt and mpv. These are package-level declarations.
The earlier bundled build remains blocked. Before publishing this new package,
confirm the precise PyQt and Qt module terms, artwork provenance, corresponding
source and rebuild materials. Keep the GPL-3.0-only project license and credits.

## RC1 private AppImage audit

This separate onedir build bundles Python, PyQt6, Qt plugins, libmpv, FFmpeg,
ffprobe and their dependencies with a type 2 AppImage runtime. The host-library
notes above apply to earlier recipes. The builder reports GPL-3.0-only for
FFmpeg, with GPL and version3 enabled, and GPL-2.0-only package labels for
x264 and xvidcore. Resolve these labels against exact upstream revisions and
linked files before considering distribution. Check all remaining dependencies,
runtime, plugins and embedded Python modules too. The package inventory does
not establish compatibility. Matching sources, notices and tested replacement
instructions remain outstanding. Keep this image private.
