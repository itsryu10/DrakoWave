#!/bin/sh
set -eu
cd "$(dirname "$0")"
bin=$HOME/.local/bin/dracowave
data=${XDG_DATA_HOME:-$HOME/.local/share}
icon=$data/icons/hicolor/512x512/apps/dracowave.png
entry=$data/applications/dracowave.desktop
case "$bin" in *[!a-zA-Z0-9_./' '-]*) echo "Unsupported home path" >&2; exit 1;; esac
for file in "$bin" "$icon" "$entry"; do
    if [ -e "$file" ] || [ -L "$file" ]; then
        echo "Already exists: $file" >&2
        exit 1
    fi
done
install -Dm755 dracowave "$bin"
install -Dm644 icon.png "$icon"
mkdir -p "$(dirname "$entry")"
sed "s|^Exec=.*|Exec=\"$bin\"|" dracowave.desktop > "$entry"
chmod 644 "$entry"
