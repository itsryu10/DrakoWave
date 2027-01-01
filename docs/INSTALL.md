# Arch Linux and CachyOS

Use a fully updated desktop system with OpenGL and working audio. Download
[DrakoWave.pkg.tar.zst](https://github.com/itsryu10/DrakoWave/releases/download/v0.2.3-beta-rc1/DrakoWave.pkg.tar.zst)
from the official prerelease. Compare `sha256sum DrakoWave.pkg.tar.zst`
with the release notes. The package is unsigned. Keep your system signature
policy intact if it requires signed local packages.

## Install or update

Close DrakoWave and run this in the download directory.

```bash
sudo pacman -U DrakoWave.pkg.tar.zst
```

Open DrakoWave from the menu or run `drakowave` as your regular user.
For future updates download the new asset and repeat the command. GitHub
downloads are outside the distribution's repository update cycle.

## Moving from the per-user installer

1. Close the player. Copy the entire `~/.config/beatframe` directory,
   including SQLite side files, settings and legacy JSON, to private storage.
   Back up your media separately. Preserve the old installation under
   `$XDG_DATA_HOME/drakowave` (normally `~/.local/share/drakowave`).
2. Install the package and launch `/usr/bin/drakowave`. Check your lists
   and settings. The data directory is shared. Avoid running both versions together.
3. Check `type -a drakowave dracowave` and inspect the Exec lines in
   `~/.local/share/applications/{drakowave,dracowave}.desktop`. Move only
   confirmed old launchers from there and `~/.local/bin` to your backup.
   Check matching personal hicolor icons, desktop shortcuts and pinned items.
4. Open a new shell, confirm `command -v drakowave` prints
   `/usr/bin/drakowave` and pin the system menu entry again if needed.
   For rollback close the app, preserve the current data and restore your
   backed-up launchers and matching data snapshot.

## USB support

Android users can use a desktop MTP mount or the optional mtpfs package.
For iOS, use usbmuxd, libimobiledevice and ifuse. Unlock, authorize and
open **Dispositivi**. Device access depends on permissions and pairing.

## Remove

```bash
sudo pacman -R drakowave
```

Pacman leaves your library, settings, media and `~/.cache/drakowave` intact.
