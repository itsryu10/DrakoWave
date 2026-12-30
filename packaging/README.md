# Internal Arch and CachyOS tests

From a clean checkout with base-devel and the PKGBUILD dependencies installed,
run `bash packaging/build-arch.sh`. The output directory contains the HEAD source
archive, generated PKGBUILD, package and SHA256SUMS. Check with
`sha256sum -c SHA256SUMS`. Do not distribute pending the THIRD_PARTY.md review.

In a disposable Arch system, use `sudo pacman -U ./dracowave-*.pkg.tar.zst`
with a single package in the directory. Use the same command with the next
package for upgrades and the saved previous package for downgrades.
Remove with `sudo pacman -R dracowave`. The package does not own user data.
Close the player and back up ~/.config/beatframe before changing versions.
Restore the matching profile before reopening after a downgrade.
This package is separate from the per-user desktop installation.

## Update prototype

The stable channel excludes prereleases. Beta includes stable versions.
Only the first 100 releases and vX.Y.Z or vX.Y.Z-beta[.N] tags are targeted.
Source and pacman installs only check for releases. No production trust key
is provisioned. Never bootstrap trust from a release download.

The simulated user layout uses ~/.local/share/dracowave/current as a symlink
to a version directory containing release.pem (trusted Ed25519 public key).
A release must provide manifest.json with repo, tag and sha256 fields,
manifest.sig (detached signature over exact JSON bytes) and dracowave.zip
(flat source tree, logo, notices and matching public key). The previous
directory is retained. With the player closed, run
`python ~/.local/share/dracowave/previous/updates.py --rollback`
to switch back after an upgrade. This reverts application files only.
Profile migration and recovery require separate backup validation.
