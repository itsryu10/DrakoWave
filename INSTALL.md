# Local Linux x86-64 candidate

Internal testing only. Redistribution review is pending. Use a compatible
CachyOS desktop with mpv and its shared libmpv already installed. No root
access or Python environment is needed for the executable.

From the directory containing the archive and .sha256 file run

```sh
sha256sum -c DrakoWave-v0.1.0-beta-linux-x86_64.tar.gz.sha256 &&
tar -xzf DrakoWave-v0.1.0-beta-linux-x86_64.tar.gz &&
cd DrakoWave-v0.1.0-beta-linux-x86_64
```

Run `./drakowave` directly or run `./install.sh` and open DrakoWave
from the application menu. Sign out and back in if the menu is stale.
The installer uses ~/.local/bin and the XDG user data directory.
It refuses to overwrite existing files. Keep this directory.

Close the player and run `./uninstall.sh` from this directory under the same
account and XDG settings. Only the matching executable, icon and desktop
entry are removed. Playlists, preferences, cache and media remain in place.
See source/README.md for usage, privacy and limitations.
