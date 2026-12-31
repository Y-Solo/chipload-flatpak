#!/bin/sh
set -eu

# Runs offline at install time inside org.freedesktop.Platform. Two payloads:
#   chipload.AppImage      upstream's release AppImage (type-2 AppImage: ELF
#                          stub + SquashFS appended), unpacked directly without
#                          executing or FUSE-mounting it.
#   appimage-tools.tar.xz  appimage-offset + unsquashfs (flatpark/prebuilt).
# The AppDir is staged at /app/extra/chipload.
extra_root="${EXTRA_ROOT:-/app/extra}"
cd "$extra_root"

for f in chipload.AppImage appimage-tools.tar.xz; do
    [ -f "$f" ] || { echo "missing extra-data: $f" >&2; exit 1; }
done

rm -rf chipload appimage-tools
bsdtar --no-same-owner -xf appimage-tools.tar.xz
tools="$extra_root/appimage-tools/bin"
[ -x "$tools/appimage-offset" ] && [ -x "$tools/unsquashfs" ] \
    || { echo "appimage-tools stack incomplete" >&2; exit 1; }

offset="$("$tools/appimage-offset" chipload.AppImage)"
case "$offset" in
    ''|*[!0-9]*) echo "appimage-offset did not return a number: '$offset'" >&2; exit 1 ;;
esac
"$tools/unsquashfs" -no-xattrs -o "$offset" -d chipload chipload.AppImage

[ -x chipload/usr/bin/chipload-gui ] \
    || { echo "usr/bin/chipload-gui missing after unpack" >&2; exit 1; }

rm -rf appimage-tools
