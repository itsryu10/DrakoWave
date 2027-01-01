# DrakoWave v0.2.1-beta RC1

Source-only prerelease. Use the [traditional installation](https://github.com/itsryu10/DrakoWave/blob/v0.2.1-beta-rc1/INSTALL.md) and
keep a backup of your profile. No database migration or AppImage.

- The main window keeps its translucent raster surface when libmpv starts.
  Native video initialization previously promoted a full-size child to an
  opaque Wayland subsurface. See the [protocol comparison](../rendering-021.md).
- Menus and combo box popups use the current skin's opaque colors.
- USB polling, authorized iOS pairing and read-only ifuse/mtpfs mounts run
  outside the UI thread. Existing accessible mounts are reused. DrakoWave
  checks mount IDs before detaching its own volumes. No device write actions.
- iPhone18,3 is displayed as iPhone 17. Other devices use available USB or
  ProductType labels.

## Verification and limits

The desktop smoke test on Plasma covered all four skins in compact and
extended mode, alpha updates, synthetic audio, video, track switching and
fullscreen transitions on Wayland and XWayland. It does not certify every
composited frame or every dialog. Run `bash tests/desktop.sh` from the checkout.

USB lifecycle tests used simulated devices. Physical Android and iOS
automounts still need hardware verification. Automatic mounting supports
one device per protocol. Desktop mounts retain their original permissions
and are accessed only for reading. See [USB support](https://github.com/itsryu10/DrakoWave/blob/v0.2.1-beta-rc1/INSTALL.md#usb-support).
