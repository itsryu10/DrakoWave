#!/bin/bash
# Private evaluation only pending corresponding source and redistribution review.
set -euo pipefail
cd "$(dirname "$0")/.."
tools=$PWD/.dev-private
app=$PWD/dist/DrakoWave.AppDir
out=$PWD/dist/DrakoWave-v0.2.0-beta-rc1-x86_64.AppImage
if [[ -f "$out" ]]; then
    previous=$(mktemp -d dist/previous.XXXXXX)
    mv "$out" "$out.sha256" "$previous/"
fi
.venv/bin/pyinstaller --noconfirm --onedir --name drakowave --specpath build \
  --add-data "$PWD/icons:icons" --add-data "$PWD/icon.png:." --add-data "$PWD/LICENSE:." --add-data "$PWD/THIRD_PARTY.md:." \
  --add-binary /usr/lib/libmpv.so.2:. --add-binary /usr/bin/ffmpeg:. \
  --add-binary /usr/bin/ffprobe:. --runtime-hook "$PWD/packaging/mpv_runtime.py" player.py
# Optional KDE JPEG XR plugin needs a missing library on this builder.
find dist/drakowave/_internal -name kimg_jxr.so -delete
if [[ -d "$app" ]]; then mv "$app" "$(mktemp -d dist/old.XXXXXX)/"; fi
mkdir -p "$app/usr/share/"{applications,metainfo,icons/hicolor/512x512/apps}
mv dist/drakowave "$app/usr/bin"
cp drakowave.desktop "$app/"
cp drakowave.desktop "$app/usr/share/applications/"
cp packaging/*.metainfo.xml "$app/usr/share/metainfo/"
cp icon.png "$app/drakowave.png"
for n in 16 24 32 48 64 128 256 512; do
    install -Dm644 "icons/$n.png" "$app/usr/share/icons/hicolor/${n}x${n}/apps/drakowave.png"
done
cat > "$app/AppRun" <<'RUN'
#!/bin/sh
root=$(dirname "$(readlink -f "$0")")
export PATH="$root/usr/bin/_internal:$root/usr/bin:$PATH"
exec "$root/usr/bin/drakowave" "$@"
RUN
chmod +x "$app/AppRun"
ARCH=x86_64 "$tools/squashfs-root/AppRun" --no-appstream --runtime-file "$tools/runtime-x86_64" "$app" "$out"
(cd dist && sha256sum "$(basename "$out")" > "$out.sha256")
