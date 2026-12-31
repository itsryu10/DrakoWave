#!/bin/sh
set -eu
data=${XDG_DATA_HOME:-$HOME/.local/share}
base=$data/drakowave
bin=$HOME/.local/bin/drakowave
icon=$data/icons/hicolor/512x512/apps/drakowave.png
entry=$data/applications/drakowave.desktop
test -f "$base/.source-install"
cmp "$bin" "$base/current/launcher"
cmp "$icon" "$base/current/icon.png"
grep -Fx "Exec=\"$bin\"" "$entry" >/dev/null
# Retain a recoverable copy outside the application and icon search paths.
backup=$(mktemp -d "$data/drakowave-uninstalled.XXXXXXXX")
mv "$bin" "$backup/launcher"
mv "$entry" "$icon" "$backup/"
mv "$base" "$backup/application"
printf 'Installation archived in %s\n' "$backup"
