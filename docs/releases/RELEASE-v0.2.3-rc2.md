# DrakoWave v0.2.3 RC2

This release candidate adds English and Italian interface settings. On first
launch, Italian systems use Italian and other systems use English. Change the
language under **General** without stopping playback.

Under **Appearance**, adjust each skin separately. Save a palette or share
the current colors as JSON. Turn off scrolling here if you prefer truncated
titles. Press **Ctrl+I** during video playback to compare the requested decoder
with the active backend and inspect the OpenGL renderer.

## Installation and updates

Follow the [Arch Linux installation guide](../INSTALL.md) or the [source installation guide](../SOURCE.md). Close DrakoWave
before updating from RC1. The native package keeps the existing profile in
`~/.config/beatframe`. Back up this directory before upgrading.

The Stable channel excludes release candidates. The Beta channel includes
them, regardless of GitHub release status.

## Hardware

Automatic mode lets mpv select a compatible decoder for each stream.
The result depends on the codec, driver and available hardware. Software
decoding can increase CPU and memory use. Renderer telemetry does not
verify the signal reaching a display or audio converter.
