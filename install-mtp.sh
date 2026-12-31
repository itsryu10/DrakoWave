#!/bin/sh
# Private fallback for Arch desktops with libmtp and FUSE already installed.
# Use the local package database for both the URL and the expected digest.
set -eu
dest=$1/mtp
mkdir -p "$dest"
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
for package in mtpfs libid3tag; do
    row=$(pacman -Spdd --print-format '%h %l' "extra/$package")
    hash=${row%% *}
    url=${row#* }
    case "$url" in https://*) ;; *) exit 1 ;; esac
    curl -fsSL --proto '=https' --max-time 30 "$url" -o "$work/package"
    printf '%s  %s\n' "$hash" "$work/package" | sha256sum --check -
    bsdtar -xf "$work/package" -C "$dest" usr
done
LD_LIBRARY_PATH="$dest/usr/lib" ldd "$dest/usr/bin/mtpfs" > "$work/libs"
if grep -q 'not found' "$work/libs"; then
    cat "$work/libs" >&2
    exit 1
fi
cat > "$dest/mtpfs" <<'WRAPPER'
#!/bin/sh
dir=$(dirname "$0")
export LD_LIBRARY_PATH="$dir/usr/lib"
exec "$dir/usr/bin/mtpfs" "$@"
WRAPPER
chmod 755 "$dest/mtpfs"
