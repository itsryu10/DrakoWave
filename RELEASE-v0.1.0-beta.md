# DracoWave v0.1.0-beta

DracoWave's first public beta is a Linux desktop player for local music and
video. The interface is in Italian.

## What's included

- Play local files with libmpv, drag in tracks or open a folder.
- Create, rename, duplicate and export playlists. DracoWave saves the active
  list and selected track automatically.
- Browse embedded artwork, local covers and playlist thumbnails. Online
  artwork lookup is off by default.
- Choose from nine themes and three layouts. Use tray and MPRIS controls
  on compatible desktops.

## Try the beta

This is a **source-only prerelease**. Download the source archive below,
extract it and follow the CachyOS or Arch Linux instructions in README.md.
You need a graphical desktop and system libmpv. No prebuilt executable
is attached while the bundled dependencies are under review.

## Testing and known limitations

All 21 automated tests passed on CachyOS. The local Linux x86-64 build
passed nine manual checks, including playback, automatic track advance,
artwork, playlists, themes, layouts and persistence. Arch Linux has not
been independently tested.

Switching playlists stops playback. Returning restores the selected track,
without resuming its playback position. Live online cover lookup is unverified.
Moving files can leave broken playlist entries. Codec support depends on mpv.

When reporting an issue, include your distribution, desktop and mpv version.
Remove personal paths and playlist contents from logs and screenshots.

DracoWave is licensed under GPL-3.0-only.
