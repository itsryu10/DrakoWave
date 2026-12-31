#!/bin/sh
# Invoked only by the installer. Never elevate from the player.
set -eu
missing=""
need() {
    if ! command -v "$2" >/dev/null 2>&1; then
        printf '%s opzionale: manca %s (%s)\n' "$1" "$2" "$3" >&2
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
    echo "Consulta INSTALL.md per i pacchetti della distribuzione." >&2
    exit 0
fi
set --
for pkg in $missing; do set -- "$@" "extra/$pkg"; done
printf 'Pacchetti opzionali Arch Linux: %s\n' "$*" >&2
[ -t 0 ] || exit 0
printf 'Autorizzi l’installazione tramite pacman con privilegi amministrativi? [s/N] ' >&2
read -r answer || exit 0
case "$answer" in
    s|S|si|sì|yes|y|Y) sudo pacman -S --needed "$@" ;;
    *) echo 'Installazione opzionale saltata.' >&2 ;;
esac
