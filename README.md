# N3xOS 1.0 ("Horizon")

**N3xOS** is a friendly, Windows-familiar Linux distribution built on **Ubuntu 26.04 LTS ("Resolute Raccoon")** with **KDE Plasma 6**, designed from the ground up so anyone moving from Windows feels right at home—with **zero terminal required**.

## Highlights

- **Windows 11-Inspired Horizon Desktop (KDE Plasma 6):**
  - Centered bottom taskbar with custom N3xOS Start button, pinned everyday apps, system tray, clock with date, and bottom-right Peek/Show Desktop strip.
  - One-click switching between **Windows 11 Centered** and **Windows 10 Classic Left** taskbar, **Light / Dark** Horizon glass themes, accent colors, and **Double-click** (default) or **Single-click** navigation.
  - Aero Snap-style window tiling (`ElectricBorderMaximize` / `ElectricBorderTiling`), frosted glass blur, and familiar Windows keyboard shortcuts (`Win` Start Menu, `Win+E` Files, `Win+L` Lock, `Win+D` Desktop, `Win+Shift+S` Screenshot, `Ctrl+Shift+Esc` System Monitor, `Win+Tab` Overview, `Win+R` Run) are configured in the shipped Plasma defaults. CI proves the ISO boots to the live desktop; first-run layout/shortcut/wallpaper behavior on real hardware is verified with [docs/HARDWARE-TEST.md](docs/HARDWARE-TEST.md), so treat any shortcut that does not fire on your machine as a bug to report, not a promise already proven.
- **Zero-Terminal App Experience (No Snap Bloat):**
  - `snapd` is pinned out (`Pin-Priority: -10`).
  - **Discover App Store** comes pre-configured with **Flathub** (`flatpak` backend) for thousands of GUI apps.
  - **Firefox** installs natively from Mozilla's official `.deb` APT repository.
- **N3xOS Welcome & Setup Center:**
  - Custom PyQt6 application launched on first boot to guide users through live desktop customization, one-click Flathub app installs (Bottles, ONLYOFFICE, Brave, Discord, Spotify, OBS Studio, GIMP, VS Code), GPU/Wi-Fi drivers, Timeshift system backups, and a Windows-to-N3xOS quick reference guide.
- **Move from Windows (in N3xOS Welcome):**
  - Detects Windows (NTFS) partitions, mounts one **read-only** only when you click, and copies Documents, Pictures, Desktop, Music, Videos plus Chrome/Edge/Firefox bookmarks (to `Documents/N3xOS-Imported-Bookmarks`) — never writing to the Windows drive and never overwriting existing files. Cancel-safe with progress.
  - Double-clicking a `.exe`/`.msi` opens it with **Bottles** (if installed) or Wine. Google Drive opens in Dolphin via `kio-gdrive` (`gdrive:/`, add the account in System Settings > Online Accounts); OneDrive opens on the web (no official Linux app).
- **Safe Updates, Backups, Accessibility & Spanish:**
  - `unattended-upgrades` installs **Ubuntu security updates only** (`Ubuntu:resolute-security`), daily, and **never reboots on its own**; toggle it in Welcome > Backups & Safety. A weekly Timeshift snapshot timer runs once Timeshift is set up (it logs a no-op until then).
  - Welcome has an **English/Español toggle** (footer, remembered; Spanish system locale starts in Spanish), large-text presets, KMag magnifier and Orca screen reader launchers (Look & Feel > Accessibility).
  - Night light is on by default (warm 8pm–7am), and clipboard history (Win+V) keeps the last 50 items.
- **Windows App & Gaming Ready:**
  - Pre-installed **Wine** (`wine64` + `wine32:i386`), **Winetricks**, **Steam** (+ `steam-devices` controller rules), **Lutris**, **Feral GameMode**, **MangoHud** (`mangohud %command%`), **Gamescope** (`gamescope -f -- %command%`), **32/64-bit Vulkan Mesa drivers**, full **FFmpeg/GStreamer** media codecs, **LibreOffice**, **VLC**, and **Timeshift**. **ProtonUp-Qt** (GE-Proton) is one click away in the Welcome App Center.
- **Calamares Graphical Installer:**
  - Branded N3xOS installer with guided disk partitioning, LUKS disk encryption support, `os-prober` Windows dual-boot detection, and automatic live-session cleanup.
- **Hybrid BIOS + UEFI Bootable ISO:**
  - UEFI boots through the Microsoft-signed shim and Canonical-signed GRUB, so Secure Boot can stay enabled.
  - Docker-based build pipeline requiring zero root mounts or `live-build` fragility. CI boot-tests every ISO in QEMU (UEFI + Legacy BIOS) before passing.

## Repository Layout

```text
n3xos/
├── apps/n3xos-welcome/     # PyQt6 N3xOS Welcome & Setup Center + unit/UI tests
├── assets/generated/       # Generated logos, Horizon Light/Dark wallpapers, Plymouth frames
├── config/
│   ├── apt/                # no-snap pinning & Mozilla APT priority
│   ├── calamares/          # Calamares 3.3 installer pipeline, modules, QML slideshow
│   ├── casper/             # Live USB session defaults (user: n3xos)
│   ├── grub/               # Hybrid ISO GRUB2 menu
│   ├── plasma/             # Horizon Look-and-Feel, Win11/Win10 panels, skel, layout switcher
│   ├── plymouth/           # N3xOS Horizon boot splash script & theme descriptor
│   └── system/             # os-release, zram, sysctl, SDDM, UFW/Flathub firstboot unit
├── docker/
│   ├── Dockerfile.rootfs   # Ubuntu 26.04 multi-layer OS rootfs builder
│   └── Dockerfile.iso-builder # Unprivileged SquashFS + GRUB + xorriso ISO packager
├── scripts/
│   ├── generate-assets.py  # Pillow/NumPy brand & wallpaper generator
│   ├── build-iso.sh        # Top-level ISO build orchestrator
│   ├── assemble-iso.sh     # Container-side SquashFS & hybrid ISO assembler
│   ├── test-iso-qemu.sh    # Automated UEFI/BIOS QEMU boot smoke tester
│   └── test-install-qemu.sh # Installed-system disk boot tester
├── Makefile
└── .github/workflows/   # build-iso.yml (every push), build-lite.yml + test-install.yml (weekly/dispatch)
```

## Quick Start

### Prerequisites (Ubuntu / Debian Host)

```bash
sudo apt-get update
sudo apt-get install -y docker.io python3-pil python3-numpy xorriso qemu-system-x86 ovmf
```

### Build the Bootable N3xOS ISO

```bash
./scripts/build-iso.sh
```

Fast test build (lighter zstd SquashFS compression):

```bash
SQUASHFS_COMP_LEVEL=3 ./scripts/build-iso.sh
```

Output ISO and SHA256 checksum are written to `dist/n3xos-1.0-amd64.iso` and `dist/n3xos-1.0-amd64.iso.sha256`.

### Lite flavor

A smaller ISO without LibreOffice, VLC, Wine/Winetricks, Steam, Lutris,
GameMode, MangoHud or Gamescope (Firefox, Discover/Flatpak, Welcome, basic
codecs and Timeshift stay; skipped apps can be installed later):

```bash
N3XOS_FLAVOR=lite ./scripts/build-iso.sh   # or: ./scripts/build-iso.sh --flavor lite
# or: make iso-lite
```

Output: `dist/n3xos-1.0-lite-amd64.iso`. The lite flavor is built and
QEMU boot-tested by `.github/workflows/build-lite.yml`, which runs **only**
on manual dispatch and a weekly schedule — not on every push, so normal
pushes stay one build. The installed flavor is recorded in
`/usr/share/n3xos/flavor`.

Build caching: the rootfs Dockerfile uses BuildKit cache mounts for the apt
archive/list caches, so layers in one build reuse downloaded `.deb`s and
package lists instead of re-fetching them, and the caches never land in the
image. GitHub Actions layer caching (`type=gha`) is deliberately **not**
used: cache mounts are not exported by it, a `docker-container` buildx
builder would double-store the multi-GB rootfs on the runner (disk risk
next to the ISO assembly), and a cached apt layer would silently freeze
package versions until the Dockerfile changes.

Builds track the current Ubuntu 26.04 package archive at build time and are not bit-for-bit reproducible; two builds on different days may contain different package versions.

### Run Automated Tests

```bash
# Fast config validation tests (Calamares/desktop/GRUB/firstboot/assembler; needs PyYAML)
make test-config

# Run N3xOS Welcome & layout switcher offscreen UI tests inside the rootfs image
# (builds the rootfs image first if needed)
make test-welcome

# Boot-test the ISO in QEMU (UEFI via OVMF)
make test-qemu-uefi

# Boot-test the ISO in QEMU (Legacy BIOS)
make test-qemu-bios

# Boot an installed-system disk image in QEMU (see docs/INSTALL-TEST.md)
bash ./scripts/test-install-qemu.sh --iso dist/n3xos-1.0-amd64.iso
```

## Download & Install

Downloadable ISOs are published on the [Releases page](https://github.com/jsocarras975-hub/N3xOSDesk/releases).
The ISO is about 3.7 GB, so each release splits it into parts you join back
together and verify against `SHA256SUMS` before writing it to a USB drive.

- **[docs/USB-GUIDE.md](docs/USB-GUIDE.md)** — beginner guide: download the
  parts, join and checksum-verify the ISO, write it with Rufus, Ventoy, or
  balenaEtcher (Secure Boot stays on), boot the live desktop, and install.
- **[docs/INSTALL-TEST.md](docs/INSTALL-TEST.md)** — automated installed-system
  QEMU boot test (weekly/dispatch CI): what it proves and, honestly, what
  it does not (Calamares itself is not driven).
- **[docs/HARDWARE-TEST.md](docs/HARDWARE-TEST.md)** — real-hardware checklist
  (live boot, Wi-Fi, sound, Welcome, Calamares install, reboot, Windows
  dual-boot, drivers), written for the HP ProBook 640 G5 and Nimo N153.

## License

MIT — see [LICENSE](LICENSE) for the N3xOSDesk code in this repository. The ISO also redistributes third-party software (Ubuntu packages, Firefox, Steam installer, media codecs, and more) under their own licenses — see [NOTICES.md](NOTICES.md).
