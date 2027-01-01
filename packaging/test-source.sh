#!/bin/bash
# Run from a checkout. For offline tests set PIP_NO_INDEX and PIP_FIND_LINKS.
set -euo pipefail
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
export HOME="$tmp/desktop user" XDG_DATA_HOME="$tmp/app data"
export XDG_CACHE_HOME="$tmp/cache" XDG_CONFIG_HOME="$tmp/config"
export QT_QPA_PLATFORM=offscreen DBUS_SESSION_BUS_ADDRESS=disabled:
unset PYTHONPATH
py=${PYTHON:-python3}
app="$XDG_DATA_HOME/drakowave-source/current"
launcher="$HOME/.local/bin/drakowave"
desktop="$XDG_DATA_HOME/applications/drakowave.desktop"
mkdir -p "$HOME/.local/bin" "$HOME/.config/beatframe"
echo sentinel >"$launcher"
if "$py" packaging/source.py install; then exit 1; fi
grep -qx sentinel "$launcher"
unlink "$launcher"
echo '{"language":"it"}' >"$HOME/.config/beatframe/settings.json"
"$py" packaging/source.py install
test -x "$launcher"
desktop-file-validate "$desktop"
test -f "$app/assets/icons/512.png"
first=$(readlink "$app")
if PIP_NO_INDEX=1 PIP_FIND_LINKS="$tmp" "$py" packaging/source.py install; then exit 1; fi
test "$(readlink "$app")" = "$first"
"$py" packaging/source.py install
test ! -e "$first"
PYTHONPATH="$app/src" "$app/venv/bin/python" -B -m unittest discover -s tests
"$py" "$app/packaging/source.py" uninstall
test ! -L "$launcher" && test ! -L "$desktop" && test ! -L "$app" || exit 1
grep -qx '{"language":"it"}' "$HOME/.config/beatframe/settings.json"
"$py" packaging/source.py uninstall
echo "Source lifecycle passed"
