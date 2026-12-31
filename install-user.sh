#!/bin/sh
set -eu
cd "$(dirname "$0")"
python=$PWD/.venv/bin/python
"$python" -c 'import PyQt6.QtWidgets, mpv, PIL, mutagen'
root=${XDG_DATA_HOME:-$HOME/.local/share}
base=$root/drakowave
bin=$HOME/.local/bin/drakowave
entry=$root/applications/drakowave.desktop
icon=$root/icons/hicolor/512x512/apps/drakowave.png
case "$bin" in *[!a-zA-Z0-9_./' '-]*) exit 1;; esac
for file in "$entry" "$icon" "$bin"; do
    if [ -L "$file" ] || { [ -e "$file" ] && [ ! -f "$base/.source-install" ]; }; then
        echo "Existing installation: $file" >&2
        exit 1
    fi
done
mkdir -p "$base" "$(dirname "$bin")" "$(dirname "$entry")"
version=$(mktemp -d "$base/source.XXXXXXXX")
for file in *.py; do
    case "$file" in test_*) continue;; esac
    install -m644 "$file" "$version/"
done
cp -R icons icon.png LICENSE THIRD_PARTY.md "$version/"
ln -s "$PWD/.venv" "$version/venv"
if [ -L "$base/current" ]; then
    ln -sfnT "$(readlink "$base/current")" "$base/previous"
fi
ln -s "$version" "$version/new"
mv -Tf "$version/new" "$base/current"
cat > "$version/launcher" <<'SH'
#!/bin/sh
set -eu
cd "${XDG_DATA_HOME:-$HOME/.local/share}/drakowave/current"
exec ./venv/bin/python player.py "$@"
SH
install -m755 "$version/launcher" "$bin"
install -Dm644 icon.png "$icon"
sed "s|^Exec=.*|Exec=\"$bin\"|" drakowave.desktop > "$entry"
touch "$base/.source-install"
