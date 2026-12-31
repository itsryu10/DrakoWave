# Offline model catalog

The small hand-maintained factual mapping in phone-models.json is part of
DrakoWave (GPL-3.0-only). No vendor database, logos or photographs are bundled.
Check each Apple ProductType against the device information page, for example
[iPhone 17](https://ipsw.me/iPhone18,3/info/). Match Android USB vendor ID
and exact product strings using manufacturer references such as the
[Samsung S23/S24 comparison](https://www.samsung.com/de/support/mobile-devices/vergleich-galaxy-s24-galaxy-s23/)
and [Pixel models](https://developers.google.com/android/images).
Add verified aliases to the JSON file with a reference, run test_phones and
reinstall. Do not add owner names, serials or USB IDs shared by multiple
models as model names. Unknown devices get generic labels. The Apple USB
serial is used locally to select the right usbmuxd endpoint when several
phones are connected. The catalog makes no network requests.
