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
[GitHub excludes prereleases from Latest](https://docs.github.com/en/rest/releases/releases#create-a-release).
Keep explicit release and asset links in the README.
