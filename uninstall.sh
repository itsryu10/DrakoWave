#!/bin/sh
set -eu
cd "$(dirname "$0")"
bin=$HOME/.local/bin/dracowave
data=${XDG_DATA_HOME:-$HOME/.local/share}
icon=$data/icons/hicolor/512x512/apps/dracowave.png
entry=$data/applications/dracowave.desktop
cmp dracowave "$bin"
cmp icon.png "$icon"
sed "s|^Exec=.*|Exec=\"$bin\"|" dracowave.desktop | cmp - "$entry"
rm -- "$entry" "$icon" "$bin"
