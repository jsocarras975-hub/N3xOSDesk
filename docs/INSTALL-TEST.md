# Automated installed-system boot test

`scripts/test-install-qemu.sh` (CI: `.github/workflows/test-install.yml`,
weekly + manual dispatch, **not** every push) checks that N3xOS still
boots *after installation*, not just as a live ISO.

## What it does

1. Extracts `casper/filesystem.squashfs` from the built ISO.
2. Creates a 24 GB GPT disk image: 512 MiB FAT32 ESP + ext4 root.
3. Unpacks the squashfs onto the root partition (the equivalent of
   Calamares' `unpackfs` module).
4. Applies, in a chroot, the post-install state Calamares is configured
   to produce (`config/calamares/`): purge `casper`/`calamares`/
   `calamares-data` (`packages.conf`), remove the live SDDM autologin,
   the install desktop icon and the filesystem manifest
   (`shellprocess-cleanup.conf`), create a sudo user (`tester`, test-only
   password, throwaway disk), write `fstab`/`hostname`/`hosts`, reset
   `machine-id`, regenerate the initramfs.
5. Installs GRUB modules and the Microsoft-signed shim -> Canonical-signed
   GRUB chain onto the ESP at both `EFI/n3xos/` and the removable-media
   fallback `EFI/BOOT/BOOTX64.EFI` (Calamares `installEFIFallback: true`),
   with a stub `grub.cfg` handing off to `/boot/grub/grub.cfg` on root.
6. Boots the disk in QEMU with OVMF UEFI firmware and **no live medium**,
   and requires serial markers for systemd starting and a login prompt
   (`n3xos-vm login:`) within the timeout. Kernel panic, emergency mode
   or root/ESP mount failures fail fast.

## What it proves

- The shipped rootfs, once unpacked to a real ext4 root, boots through
  the signed shim/GRUB chain, kernel, initramfs (without casper),
  systemd, fstab mounts (including `/boot/efi`) and user/login setup.
- Regressions that only appear post-install (broken initramfs after
  casper removal, bad fstab UUIDs, missing bootloader files, live
  autologin left behind) are caught without manual installs.

## What it does NOT prove

- **Calamares itself.** Calamares has no supported unattended/headless
  mode, so this harness mimics its configured end state instead of
  driving the installer. The Calamares UI flow, its partitioning
  (including LUKS and Windows dual-boot resize), locale/keyboard/user
  pages and module execution order are **not** exercised. A green run
  must never be reported as "Calamares passed".
- Secure Boot acceptance on real firmware (QEMU/OVMF here does not
  enforce Secure Boot), real-hardware drivers, Wi-Fi, suspend, etc.
  Those remain manual checks: see [HARDWARE-TEST.md](HARDWARE-TEST.md).

## Running it locally

Needs `xorriso`, `squashfs-tools`, `gdisk`, `dosfstools`, `qemu-system-x86`,
`ovmf`, and sudo (loop mounts), plus ~25 GB free disk:

```bash
./scripts/build-iso.sh
bash ./scripts/test-install-qemu.sh --iso dist/n3xos-1.0-amd64.iso
```

Logs and a screendump land in `build/install-test/`.
