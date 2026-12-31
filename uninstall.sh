#!/bin/sh
set -eu
cd "$(dirname "$0")"
bin=$HOME/.local/bin/drakowave
data=${XDG_DATA_HOME:-$HOME/.local/share}
icon=$data/icons/hicolor/512x512/apps/drakowave.png
entry=$data/applications/drakowave.desktop
cmp drakowave "$bin"
cmp icon.png "$icon"
sed "s|^Exec=.*|Exec=\"$bin\"|" drakowave.desktop | cmp - "$entry"
rm -- "$entry" "$icon" "$bin"
