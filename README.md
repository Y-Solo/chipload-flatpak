# Chipload Flatpak — personal repository, auto-updated from official releases

This repository packages the official Chipload Linux x86_64 AppImage as a
Flatpak and publishes it as a personal Flatpak repository on GitHub Pages.

## Why this repository exists

Chipload is a free/open-source 2.5D CAM application (GPL-3.0) for CNC routers
and mills: profile, pocket, V-carve, prism, reliefs from STL/depth maps, 3D
material-removal simulation and checked GRBL/LinuxCNC/Mach3-4 G-code.

As of December 2026 Chipload is distributed upstream only as an AppImage (and
platform installers), with **no Flatpak repository** and **no automatic
update**. The user wanted:

- a **sandboxed Flatpak** build of the official Chipload AppImage;
- **automatic updates** handled by Bluefin's `uupd` (`flatpak update --user`);
- **no USB/serial machine control**: Chipload only generates G-code, which is
  written to a USB stick and carried to the CNC. The machine itself is never
  driven directly from this Flatpak.

This repository therefore exists to provide an auditable, personal remote:
the Flatpak is built from Chipload's official AppImage, with a public GitHub
Actions workflow that detects new releases, updates the URL and SHA-256,
builds the package, signs the repository and publishes it. All packaging code
is in this repository; no binary is hidden or prebuilt here.

This repository is **not affiliated with Chipload**, is not official, and is
not published on Flathub.

## Trust chain

| Item | Who controls it / what is verified |
|---|---|
| Application code | `chipload-<version>-linux-x86_64.AppImage` downloaded **only** from `github.com/chipload/chipload/releases/...` (URL and SHA-256 pinned in the manifest). |
| Flatpak packaging | Files in this repository (`flatpak/`), built by GitHub Actions on GitHub runners. |
| Manifest updates | `scripts/update-manifest.py`, run by the scheduled workflow, reading Chipload's GitHub API. |
| Flatpak repository signature | Dedicated GPG key, **private key stored only in GitHub Actions secrets**; public key in `chipload.flatpakrepo`. |
| Hosting | GitHub Pages for this repository. |
| GitHub API / HTTPS | GitHub. |

What this does **not** guarantee:

- Chipload does not GPG-sign the AppImage: trust rests on the official
  `chipload/chipload` GitHub account and on HTTPS;
- the GitHub account owning this repository (and its Actions secrets)
  controls the updates published here;
- Chipload is a young project (~2 months old at the end of 2026). Its G-code
  should be checked and test-cut (air cut) before cutting expensive material.

## Flatpak permissions

Hardened for **local G-code generation only**:

- **removed**: network, all USB/serial devices, whole-home access;
- **kept**: GPU access (`--device=dri`), Wayland/X11, IPC, the common user
  folders (Documents, Downloads, Pictures, Music, Videos, Desktop, Public,
  Templates) and `/run/media` (USB stick for G-code transfer).

Practical consequences: Chipload can read models and write G-code in the common
user folders and on mounted USB sticks, but **cannot** connect to the Internet
and **cannot** send anything to the CNC controller. Verify after installation:

```bash
flatpak info --user --show-permissions io.github.chipload.Chipload
```

## How it works

- The Flatpak uses **extra-data**: the small metadata files are hosted here and
  the AppImage is downloaded by Flatpak from Chipload's official GitHub release
  at install/update time (checksum pinned). The AppImage is unpacked offline
  with `appimage-offset` + `unsquashfs` from
  [`flatpark/prebuilt`](https://github.com/flatpark/prebuilt) (MIT).

## Install on your machine

```bash
flatpak remote-add --user --if-not-exists chipload \
  https://y-solo.github.io/chipload-flatpak/chipload.flatpakrepo
flatpak install --user chipload io.github.chipload.Chipload
```

Automatic updates are then handled by Bluefin's `uupd` (`flatpak update --user`),
like the other user Flatpaks. Manual update:

```bash
flatpak update --user io.github.chipload.Chipload
```

Workflow: slice in Chipload, export the G-code to the USB stick mounted under
`/run/media`, then carry the stick to the CNC. No UGS, driver or serial access
is needed in this Flatpak.

## MCP (portable) — Chipload + OpenCode

Le dépôt embarque aussi le **CLI officiel** `chipload-cli-<version>-linux-x86_64.tar.gz`
(asset séparé de la release, épinglé lui aussi par SHA-256 dans le bloc
`BEGIN MANAGED EXTRA-DATA`), installé comme `/app/bin/chipload-cli`. Ce CLI
contient le **serveur MCP officiel Chipload** (`chipload mcp`, 182 outils :
`inspect`, `new`, `import`, `plan`, `run`, `simulate`, `sheet`, etc.).

- Depuis l'hôte (Claude Desktop, Codex, OpenCode CLI…) :
  ```bash
  flatpak run --user --command=chipload-cli io.github.chipload.Chipload mcp
  ```
- Depuis **OpenCode Flatpak** (V2, `mcp.servers`) :
  ```json
  {
    "$schema": "https://opencode.ai/config.json",
    "mcp": {
      "servers": {
        "chipload": {
          "type": "local",
          "command": [
            "/usr/bin/flatpak-spawn",
            "--host",
            "/usr/bin/flatpak",
            "run",
            "--user",
            "--command=chipload-cli",
            "io.github.chipload.Chipload",
            "mcp"
          ]
        }
      }
    }
  }
  ```
  L'app graphique reste `flatpak run io.github.chipload.Chipload` (wrapper
  `chipload`). Le CLI/MCP a les mêmes permissions fichiers que l'app
  (Dossiers XDG + `/run/media`), sans réseau ni appareil USB.

## Verify what you install

1. Read the manifest: `flatpak/io.github.chipload.Chipload.yml` (URL, SHA-256,
   size in the `BEGIN MANAGED EXTRA-DATA` block).
2. Compare that SHA-256 with the official asset on the GitHub API:
   `https://api.github.com/repos/chipload/chipload/releases`.
3. Read the workflow: `.github/workflows/publish.yml`.
4. After installation: `flatpak info --user --show-permissions io.github.chipload.Chipload`.
