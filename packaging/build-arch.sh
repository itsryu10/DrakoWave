#!/bin/bash
set -euo pipefail
mkdir -p build
dest="$PWD/build"
out=$(mktemp -d /tmp/drakowave.XXXXXXXX)
tar -czf "$out/drakowave.tar.gz" --transform="s,^,drakowave/," LICENSE src/*.py tests/*.py assets/icons/*.png resources/phone-models.json packaging/{drakowave.sh,drakowave.desktop,phone-dependencies.sh,*.metainfo.xml} docs/THIRD_PARTY.md
hash=$(sha256sum "$out/drakowave.tar.gz" | cut -d' ' -f1)
sed "s/SOURCE_HASH/$hash/" packaging/PKGBUILD > "$out/PKGBUILD"
cd "$out"
mkdir home
export HOME=$out/home
export XDG_CONFIG_HOME=$HOME/config XDG_STATE_HOME=$HOME/state XDG_DATA_HOME=$HOME/data XDG_CACHE_HOME=$HOME/cache
export PACKAGER="itsryu10"
makepkg --cleanbuild
cp drakowave-*-any.pkg.tar.zst DrakoWave.pkg.tar.zst
sha256sum DrakoWave.pkg.tar.zst | tee checksum | sha256sum -c -
install -m644 DrakoWave.pkg.tar.zst "$dest/"
echo "$dest/DrakoWave.pkg.tar.zst"
