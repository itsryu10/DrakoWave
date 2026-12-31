# DrakoWave v0.2.0-beta RC1 on Linux

Only the source is public. The following instructions apply to the binary once cleared. After publication, choose the RC1 prerelease on
[GitHub Releases](https://github.com/itsryu10/DrakoWave/releases) and download
the x86-64 AppImage and its matching .sha256 file into the same folder.
Check the publisher independently. A checksum alone cannot authenticate a build.

Use a recent Linux desktop with OpenGL, audio output and working GPU drivers.
The current build targets **x86-64-v4** and requires **glibc 2.44 or newer**.
Both libavutil and libavfilter import GLIBC_2.44. The build contains 236
packages marked x86_64_v4, including Zen 4 builds. The supported baseline
includes AVX-512 F, BW, CD, DQ and VL and OS support for their register state.
Only the build host was tested. Older CPUs and other v4 machines have not
been qualified. Generic x86-64 in the filename describes the architecture.

Check `getconf GNU_LIBC_VERSION` and, on this distribution,
`/lib64/ld-linux-x86-64.so.2 --help` for x86-64-v4 support.
If either requirement is missing, use the [source instructions](README.md#installation).

Keep the previous application and back up
the entire ~/.config/beatframe directory while the player is closed.

```bash
sha256sum -c DrakoWave-v0.2.0-beta-rc1-x86_64.AppImage.sha256
```

Continue only if verification succeeds.

```bash
chmod +x DrakoWave-v0.2.0-beta-rc1-x86_64.AppImage
./DrakoWave-v0.2.0-beta-rc1-x86_64.AppImage
```

No root privileges or installation step are required. If mounting fails,
check FUSE availability or run with --appimage-extract-and-run. For display
issues try QT_QPA_PLATFORM=wayland or QT_QPA_PLATFORM=xcb in front of the
command. The latter requires XWayland on a Wayland desktop.

For optional menu integration, import the file into a compatible manager,
choose a permanent location and confirm creation of the launcher. Gear Lever
and AppImageLauncher still need separate testing. Remove the launcher through
the same manager. Keep a copy of the image before removing integration.

Stable and Beta checks are advisory. Automatic AppImage installation is disabled
pending a trusted signing key and a verified replacement workflow. Download new
versions alongside older ones. To roll back, close the player, move the current
profile aside, restore the complete matching backup and launch the earlier
image. Never merge live SQLite files. See [profile recovery](README.md#back-up-your-playlists).
