#!/bin/sh
set -eu
cd "$(dirname "$0")"
for tool in ffmpeg ffprobe; do
    command -v "$tool" >/dev/null || { echo "Dipendenza obbligatoria mancante: $tool" >&2; exit 1; }
done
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
for file in branding.py collections_store.py covers.py dashboard.py devices.py phone-models.json phones.py diagnostics.py draco.py engine.py library_store.py media_kind.py media_library.py mpris.py output_policy.py playback_queue.py player.py playlist_models.py playlist_panel.py playlists.py preferences.py settings.py themes.py tray.py updates.py video.py; do
    install -m644 "$file" "$version/"
done
cp -R icons icon.png LICENSE THIRD_PARTY.md "$version/"
# Snapshot the runtime so a checkout update cannot break rollback.
mkdir "$version/venv"
cp -R .venv/bin .venv/lib .venv/pyvenv.cfg "$version/venv/"
"$version/venv/bin/python" -E -s -c 'import PyQt6.QtWidgets, mpv, PIL, mutagen'
# Retain a previous standalone helper on upgrades without downloading packages.
if [ -x "$base/current/mtp/mtpfs" ] && ! command -v mtpfs >/dev/null; then
    cp -R "$base/current/mtp" "$version/"
fi
PATH="$version/mtp:$PATH" sh ./phone-dependencies.sh ||
    echo "Supporto USB incompleto. Il player resta disponibile." >&2
if [ -L "$base/current" ]; then
    ln -sfnT "$(readlink "$base/current")" "$base/previous"
fi
ln -s "$version" "$version/new"
mv -Tf "$version/new" "$base/current"
cat > "$version/launcher" <<'SH'
#!/bin/sh
set -eu
cd "${XDG_DATA_HOME:-$HOME/.local/share}/drakowave/current"
if [ -x "$PWD/mtp/mtpfs" ]; then export PATH="$PWD/mtp:$PATH"; fi
exec ./venv/bin/python -E -s player.py "$@"
SH
install -m755 "$version/launcher" "$bin"
install -Dm644 icon.png "$icon"
sed "s|^Exec=.*|Exec=\"$bin\"|" drakowave.desktop > "$entry"
touch "$base/.source-install"
