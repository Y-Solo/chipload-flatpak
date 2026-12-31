#!/usr/bin/env python3
"""Resolve the latest Chipload Linux x86_64 AppImage and pin it in the manifest.

Runs on GitHub Actions (GITHUB_TOKEN available) or locally. Tracks the latest
non-draft, non-prerelease v<version> GitHub release.
"""
from __future__ import annotations

import hashlib
import json
import os
import pathlib
import re
import sys
import urllib.request

UPSTREAM = "chipload/chipload"
MANIFEST = pathlib.Path("flatpak/io.github.chipload.Chipload.yml")
METAINFO = pathlib.Path("flatpak/io.github.chipload.Chipload.metainfo.xml")
VERSION_FILE = pathlib.Path("VERSION")

HEADERS = {
    "Accept": "application/vnd.github+json",
    "User-Agent": "chipload-flatpak-updater",
}
token = os.environ.get("GITHUB_TOKEN")
if token:
    HEADERS["Authorization"] = f"Bearer {token}"


def fetch(url: str) -> bytes:
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=120) as resp:
        return resp.read()


def main() -> int:
    releases = json.loads(fetch(f"https://api.github.com/repos/{UPSTREAM}/releases?per_page=30"))

    candidates = []
    for rel in releases:
        if rel.get("draft") or rel.get("prerelease"):
            continue
        tag = rel.get("tag_name", "").lstrip("vV")
        if not re.fullmatch(r"\d+(?:\.\d+)*", tag):
            continue
        candidates.append((tuple(int(p) for p in tag.split(".")), rel))
    if not candidates:
        print("No stable Chipload release found", file=sys.stderr)
        return 1

    _, rel = max(candidates, key=lambda item: item[0])
    tag = rel["tag_name"].lstrip("vV")
    version = tag

    def resolve_asset(name: str) -> tuple[str, int, str]:
        asset = next((a for a in rel.get("assets", []) if a.get("name") == name), None)
        if asset is None:
            raise SystemExit(f"{rel['tag_name']} has no {name} asset")
        url = asset["browser_download_url"]
        size = int(asset["size"])
        digest = asset.get("digest") or ""
        if digest.startswith("sha256:"):
            sha256 = digest.split(":", 1)[1]
        else:
            print(f"No GitHub asset digest for {name}; downloading it to hash it", file=sys.stderr)
            h = hashlib.sha256()
            req = urllib.request.Request(url, headers={"User-Agent": "chipload-flatpak-updater"})
            with urllib.request.urlopen(req, timeout=900) as resp:
                for chunk in iter(lambda: resp.read(1 << 20), b""):
                    h.update(chunk)
            sha256 = h.hexdigest()
        return url, size, sha256

    app_ref = f"chipload-{version}-linux-x86_64.AppImage"
    cli_ref = f"chipload-cli-{version}-linux-x86_64.tar.gz"
    url, size, sha256 = resolve_asset(app_ref)
    cli_url, cli_size, cli_sha256 = resolve_asset(cli_ref)

    block = (
        "# BEGIN MANAGED EXTRA-DATA\n"
        "      - type: extra-data\n"
        "        filename: chipload.AppImage\n"
        "        only-arches:\n"
        "          - x86_64\n"
        f"        url: {url}\n"
        f"        sha256: {sha256}\n"
        f"        size: {size}\n"
        "      - type: extra-data\n"
        "        filename: chipload-cli.tar.gz\n"
        "        only-arches:\n"
        "          - x86_64\n"
        f"        url: {cli_url}\n"
        f"        sha256: {cli_sha256}\n"
        f"        size: {cli_size}\n"
        "      # END MANAGED EXTRA-DATA"
    )
    text = MANIFEST.read_text()
    new_text, count = re.subn(
        r"^[ \t]*# BEGIN MANAGED EXTRA-DATA\n.*?^[ \t]*# END MANAGED EXTRA-DATA",
        block,
        text,
        flags=re.S | re.M,
    )
    if count != 1:
        print("Managed extra-data block not found exactly once", file=sys.stderr)
        return 1
    if new_text != text:
        MANIFEST.write_text(new_text)

    published = (rel.get("published_at") or "")[:10]
    meta = METAINFO.read_text()
    new_meta, count = re.subn(
        r'<release version="[^"]+" date="[^"]+"/>',
        f'<release version="{version}" date="{published}"/>',
        meta,
        count=1,
    )
    if count == 1 and new_meta != meta:
        METAINFO.write_text(new_meta)

    version_line = f"{version} (released {published})\n"
    if not VERSION_FILE.exists() or VERSION_FILE.read_text() != version_line:
        VERSION_FILE.write_text(version_line)

    print(f"Resolved Chipload {version} ({published})")
    print(f"url={url}")
    print(f"sha256={sha256} size={size}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
