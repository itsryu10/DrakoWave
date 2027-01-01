# Building and testing

From a clean source checkout or extracted GitHub source archive on Arch Linux,
install base-devel and the dependencies in [PKGBUILD](PKGBUILD). The pinned
requirements file records Python versions for development. Use distribution
packages for the release build.

```bash
python src/player.py
PYTHONPATH=src QT_QPA_PLATFORM=offscreen DBUS_SESSION_BUS_ADDRESS=disabled: HOME="$(mktemp -d)" python -m unittest discover -s tests
bash packaging/build-arch.sh
```

The script stages selected sources in a temporary directory, fills in the
archive hash in a working PKGBUILD, runs makepkg as your regular user,
runs tests and checks the package digest. Find the public copy in
`build/DrakoWave.pkg.tar.zst`. Inspect with `pacman -Qip` and `pacman -Qlp`.
The working directory under /tmp contains the original makepkg output.
Run `bash tests/desktop.sh` on a desktop with Wayland and XWayland.
Use `PYTHONPATH=src python tests/check_video.py` for video integration.

Before publishing, test installation, updates and removal in a disposable
system with a fresh home and a copy of an earlier profile. Check the menu,
icons, command path and database integrity. Publish the exact source tag.

For DrakoWave v0.2.3 RC2 use tag `v0.2.3-rc2` and package version
`0.2.3rc2-1`. The update checker treats an RC tag as a candidate even
on a regular GitHub release. Only the Beta channel includes candidates.
The RC1 checker predates this tag format. Upgrade RC1 with Pacman.

Publish only the native package alongside GitHub's two generated source
archives. Keep checksums in release notes. Do not upload build directories
or private test reports.

## Source installer checks

Use `bash packaging/test-source.sh` with desktop-file-utils and the
[distribution prerequisites](../docs/SOURCE.md). Set `PYTHON` to select
the interpreter. The test uses a temporary profile, simulates a failed
update and runs the unit suite against the installed copy. Set
`PIP_NO_INDEX=1` and `PIP_FIND_LINKS` to a local wheel directory for
offline runs.
