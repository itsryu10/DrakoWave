# DrakoWave v0.2.2-beta RC1

Classic and Nano keep the volume slider below the wheel. The minimum height accounts for the navigation rows and styled controls. Long metadata stays on one line with a full tooltip across all four skins. The tray and MPRIS retain the full title.

This release also includes the changes made after v0.2.1-beta RC1. USB browsing separates volumes, identifies known models offline and reports inaccessible content. Optional system packages require explicit consent. Desktop tests check MPRIS artwork on an isolated bus.

## Installation and verification

Follow [INSTALL.md](https://github.com/itsryu10/DrakoWave/blob/v0.2.2-beta-rc1/INSTALL.md) for traditional per-user installation and rollback. This is a source-only prerelease. AppImage is deferred until Stable.

Run `python -m unittest discover` in the project environment and `bash tests/desktop.sh` in a Plasma session with Wayland and XWayland. Automated geometry checks cover short, long and multiline metadata in compact and extended windows. USB tests use simulated devices. Physical Android and iOS compatibility remains unverified.

GPL-3.0-only. Created and maintained by itsryu10 with development assistance from OpenAI ChatGPT and Codex.
