#!/bin/bash
set -euo pipefail
mkdir -p build
out=$(mktemp -d "$PWD/build/arch.XXXXXXXX")
git archive --prefix=dracowave/ --format=tar.gz HEAD > "$out/dracowave.tar.gz"
hash=$(sha256sum "$out/dracowave.tar.gz" | cut -d' ' -f1)
sed "s/SOURCE_HASH/$hash/" packaging/PKGBUILD > "$out/PKGBUILD"
cd "$out"
mkdir home
export HOME=$out/home
export XDG_CONFIG_HOME=$HOME/config XDG_STATE_HOME=$HOME/state XDG_DATA_HOME=$HOME/data XDG_CACHE_HOME=$HOME/cache
makepkg --cleanbuild
sha256sum *.pkg.tar.zst dracowave.tar.gz > SHA256SUMS
sha256sum -c SHA256SUMS
echo "$out"
