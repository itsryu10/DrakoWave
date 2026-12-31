# -*- mode: python ; coding: utf-8 -*-


from PyInstaller.depend import dylib

# python-mpv loads the host's libmpv via ctypes. Keep its codec stack external.
dylib.exclude_list = dylib.MatchList(dylib._excludes | {r'libmpv[.]so($|[.])'})

a = Analysis(
    ['player.py'],
    pathex=[],
    binaries=[],
    datas=[('icons', 'icons'), ('icon.png', '.'), ('LICENSE', '.')],
    # Keep both application modules explicit in the one-file manifest.
    hiddenimports=['covers', 'playlists'],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
# The optional KDE JPEG XR plugin requires libjxrglue, absent on this host.
# The optional KDE HEIF plugin also pulls in a separate x264 codec stack.
a.binaries = [
    entry for entry in a.binaries
    if not entry[0].endswith(('/kimg_jxr.so', '/kimg_heif.so'))
    and not entry[0].startswith(('libheif.so', 'libx264.so', 'libx265.so'))
]
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='drakowave',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
