#!/bin/sh
# Optional standalone helper. Never elevate from the player.
set -eu
missing=""
need() {
    if ! command -v "$2" >/dev/null 2>&1; then
        printf '%s optional: missing %s (%s)\n' "$1" "$2" "$3" >&2
        case " $missing " in *" $3 "*) ;; *) missing="$missing $3";; esac
    fi
}
need iOS usbmuxd usbmuxd
need iOS idevicepair libimobiledevice
need iOS ideviceinfo libimobiledevice
need iOS idevice_id libimobiledevice
need iOS ifuse ifuse
if ! command -v jmtpfs >/dev/null; then
    need Android mtpfs mtpfs
fi
if ! command -v fusermount3 >/dev/null; then
    need USB fusermount fuse2
fi
[ -n "$missing" ] || exit 0
if ! command -v pacman >/dev/null; then
    echo "See docs/INSTALL.md for distribution packages." >&2
    exit 0
fi
set --
for pkg in $missing; do set -- "$@" "extra/$pkg"; done
printf 'Optional Arch Linux packages: %s\n' "$*" >&2
[ -t 0 ] || exit 0
printf 'Install these packages via sudo pacman? [Y/N] ' >&2
read -r answer || exit 0
case "$answer" in
    yes|y|Y) sudo pacman -S --needed "$@" ;;
    *) echo 'Optional installation skipped.' >&2 ;;
esac
