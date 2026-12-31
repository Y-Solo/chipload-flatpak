#!/bin/sh
set -eu

# Runs offline at install time inside org.freedesktop.Platform. Three payloads:
#   chipload.AppImage      upstream's release AppImage (type-2 AppImage: ELF
#                          stub + SquashFS appended), unpacked directly without
#                          executing or FUSE-mounting it.
#   chipload-cli.tar.gz    upstream's official CLI tarball (contains the
#                          `chipload` CLI including `chipload mcp`).
#   appimage-tools.tar.xz  appimage-offset + unsquashfs (flatpark/prebuilt).
# The AppDir is staged at /app/extra/chipload; the CLI binary at
# /app/extra/chipload-cli/bin/chipload.
extra_root="${EXTRA_ROOT:-/app/extra}"
cd "$extra_root"

for f in chipload.AppImage chipload-cli.tar.gz appimage-tools.tar.xz; do
    [ -f "$f" ] || { echo "missing extra-data: $f" >&2; exit 1; }
done

rm -rf chipload chipload-cli appimage-tools work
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

# Official CLI (and its MCP server): tarball has chipload-cli-<version>-<arch>/chipload.
mkdir -p work chipload-cli/bin
bsdtar --no-same-owner -xf chipload-cli.tar.gz -C work
cli="$(find work -type f -name chipload -perm -u+x | head -1)"
[ -n "$cli" ] || { echo "chipload CLI binary missing from chipload-cli.tar.gz" >&2; exit 1; }
install -m 755 "$cli" chipload-cli/bin/chipload

rm -rf appimage-tools work chipload.AppImage chipload-cli.tar.gz
