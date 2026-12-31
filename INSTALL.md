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

The player needs Python, the imports in requirements.txt, libmpv, ffmpeg and
ffprobe. USB support is optional. On Arch and CachyOS, the interactive
installer lists missing tools and offers to install the corresponding
official **extra** packages via pacman. Only an explicit yes starts sudo.
Declining, running non-interactively or a package error leaves the player
usable. No service is enabled by the installer. Previous private MTP helpers
are retained during upgrades without any download.

- For iOS, use usbmuxd with USB activation, libimobiledevice and ifuse.
  Unlock the phone and confirm Trust. If pairing fails, reconnect with a
  data cable and select **Dispositivi → Aggiorna**.
- For Android, select File Transfer. Use mtpfs or jmtpfs and FUSE.
  For several simultaneous MTP sessions use jmtpfs or separate desktop
  mounts. A charging-only connection provides no files.
- On other distributions install equivalent tools through the distribution
  package manager. On Debian the iOS utilities are in libimobiledevice-utils.
  If Dolphin holds an exclusive session without exposing files, close it
  and retry. Existing desktop mounts keep their permissions. DrakoWave
  only reads them and never detaches them.

Authorization cannot expose private app storage or make protected music playable.
