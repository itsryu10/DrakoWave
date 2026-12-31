# DrakoWave RC1 on Linux

This beta ships source only. AppImage work is suspended until the first Stable release.

## Requirements

Use a graphical Linux desktop with OpenGL, audio output, Python with venv and pip, libmpv, FFmpeg and ffprobe. The reference system runs CachyOS, KDE Plasma, Python 3.14 and mpv 0.42.0. HDR conversion for Dolby Vision requires FFmpeg with the libplacebo filter and working Vulkan. The optional KDE, PulseAudio and PipeWire diagnostic commands are kscreen-doctor, pactl and pw-dump.

## Install for one user

Download and extract the RC1 source from [GitHub](https://github.com/itsryu10/DrakoWave/releases/tag/v0.2.1-beta-rc1). Open the extracted directory. If you have an earlier installation, close it and [back up your profile](README.md#back-up-your-playlists) first.

```bash
python -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
./install-user.sh
"$HOME/.local/bin/drakowave"
```

Use a dedicated virtual environment. The installer copies its runtime, including any extra packages, into a private version directory. For the tested CachyOS setup with PyQt6, Mutagen and Pillow already supplied by the system, create the environment with `python -m venv --system-site-packages .venv` instead. The installer checks imports, installs the icon and creates a KDE applications menu entry. For a desktop shortcut, use the menu's Add to Desktop action. If an unrelated launcher already occupies the destination, archive it before retrying.

## Update and rollback

Close DrakoWave, save the whole profile and repeat installation from a fresh release directory. The active and preceding installations are under `$XDG_DATA_HOME/drakowave`, normally `~/.local/share/drakowave`. Switch back with the player closed.

```bash
base="${XDG_DATA_HOME:-$HOME/.local/share}/drakowave"
"$base/current/venv/bin/python" "$base/current/updates.py" --rollback
```

This changes the application only. Restore the matching profile separately if a schema migration requires it. Automatic installation of updates is disabled during beta.

## Uninstall

Close the player and run `./uninstall-user.sh` in the release directory. It verifies the installed launcher and icon and moves the installation to an archive directory printed by the script. Keep the archive for recovery or discard it after inspection. Remove any desktop shortcut you created. Your library, cache and original media remain in place.

## USB support

The Arch package declares usbmuxd, libimobiledevice, ifuse and mtpfs dependencies.
The per-user installer checks iOS tools. The desktop must provide usbmuxd with
USB activation, libimobiledevice and ifuse. A user-only installation cannot
provision the system service. On Arch with pacman, curl, bsdtar, FUSE 2 and
libmtp, if mtpfs is missing, the installer downloads mtpfs and libid3tag from
the configured extra repository over HTTPS. It verifies both SHA-256 digests
against the local package database and extracts them only into the new
application version. No package is downloaded during playback.

Connect one device per protocol. Unlock it and allow computer access or select
Android file transfer. **Dispositivi → Aggiorna** retries failed access. If
Dolphin already owns an MTP session without a visible filesystem, close that
session and retry. DrakoWave never remounts or unmounts a desktop volume.
