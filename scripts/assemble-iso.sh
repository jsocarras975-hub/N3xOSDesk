#!/usr/bin/env bash
set -euo pipefail

N3XOS_VERSION="${N3XOS_VERSION:-1.0}"
N3XOS_CODENAME="${N3XOS_CODENAME:-Horizon}"
SQUASHFS_COMP_LEVEL="${SQUASHFS_COMP_LEVEL:-6}"
ISO_NAME="n3xos-${N3XOS_VERSION}-amd64.iso"
ISO_OUT="/dist/${ISO_NAME}"

WORK="/work"
ROOTFS="${WORK}/rootfs"
ISO="${WORK}/iso"

rm -rf "${WORK}"
mkdir -p "${ROOTFS}" "${ISO}/casper" "${ISO}/boot/grub/fonts" "${ISO}/EFI/BOOT" "${ISO}/.disk" /dist

echo "[1/6] Importing rootfs stream into ${ROOTFS}..."
tar -xpf - -C "${ROOTFS}"

# Strip container-only artifacts and restore live-friendly stubs
rm -f "${ROOTFS}/.dockerenv" "${ROOTFS}/usr/sbin/policy-rc.d"
if [[ -f "${ROOTFS}/usr/share/n3xos/hosts" ]]; then
    cp "${ROOTFS}/usr/share/n3xos/hosts" "${ROOTFS}/etc/hosts"
fi
mkdir -p "${ROOTFS}/etc" "${ROOTFS}/tmp" "${ROOTFS}/var/tmp"
chmod 1777 "${ROOTFS}/tmp" "${ROOTFS}/var/tmp"
ln -sf ../run/systemd/resolve/stub-resolv.conf "${ROOTFS}/etc/resolv.conf"
: > "${ROOTFS}/etc/machine-id"

echo "[2/6] Extracting kernel and initramfs for Casper live boot..."
VMLINUZ_PATH="$(ls -1 "${ROOTFS}"/boot/vmlinuz-* | sort -V | tail -n1)"
INITRD_PATH="$(ls -1 "${ROOTFS}"/boot/initrd.img-* | sort -V | tail -n1)"
if [[ -z "${VMLINUZ_PATH}" || -z "${INITRD_PATH}" ]]; then
    echo "ERROR: Missing kernel or initrd inside ${ROOTFS}/boot/" >&2
    exit 1
fi
cp "${VMLINUZ_PATH}" "${ISO}/casper/vmlinuz"
cp "${INITRD_PATH}" "${ISO}/casper/initrd"

if [[ -f "${ROOTFS}/n3xos-filesystem.manifest" ]]; then
    cp "${ROOTFS}/n3xos-filesystem.manifest" "${ISO}/casper/filesystem.manifest"
else
    touch "${ISO}/casper/filesystem.manifest"
fi

du -sx --block-size=1 "${ROOTFS}" | cut -f1 > "${ISO}/casper/filesystem.size"

echo "[3/6] Compressing rootfs to SquashFS (zstd level ${SQUASHFS_COMP_LEVEL})..."
mksquashfs "${ROOTFS}" "${ISO}/casper/filesystem.squashfs" \
    -comp zstd -Xcompression-level "${SQUASHFS_COMP_LEVEL}" \
    -b 1M -noappend

# Free unpacked rootfs immediately to keep peak disk usage minimal
rm -rf "${ROOTFS}"

echo "[4/6] Writing disk metadata and GRUB2 boot config..."
printf 'N3xOS %s "%s" - Release amd64 (%s)\n' \
    "${N3XOS_VERSION}" "${N3XOS_CODENAME}" "$(date -u +%Y%m%d)" > "${ISO}/.disk/info"
touch "${ISO}/.disk/base_installable"
printf 'https://github.com/n3xos/n3xos\n' > "${ISO}/.disk/release_notes_url"

cat > "${ISO}/README.diskdefines" <<EOF
#define DISKNAME  N3xOS ${N3XOS_VERSION} (${N3XOS_CODENAME})
#define TYPE  binary
#define TYPEbinary  1
#define ARCH  amd64
#define ARCHamd64  1
#define DISKNUM  1
#define DISKNUM1  1
#define TOTALNUM  0
#define TOTALNUM0  1
EOF

cp /config/grub/grub.cfg "${ISO}/boot/grub/grub.cfg"
if [[ -f /usr/share/grub/unicode.pf2 ]]; then
    cp /usr/share/grub/unicode.pf2 "${ISO}/boot/grub/fonts/unicode.pf2"
fi

echo "[5/6] Building hybrid BIOS + UEFI GRUB2 images..."
cat > "${WORK}/grub-embed.cfg" <<'EOF'
search --no-floppy --set=root --file /.disk/info
set prefix=($root)/boot/grub
configfile $prefix/grub.cfg
EOF

BIOS_CORE="${WORK}/core.img"
grub-mkimage \
    -O i386-pc \
    -c "${WORK}/grub-embed.cfg" \
    -o "${BIOS_CORE}" \
    -p /boot/grub \
    biosdisk iso9660 linux linux16 normal boot configfile search search_fs_file search_label \
    all_video gfxterm gfxmenu png font serial terminal part_msdos part_gpt fat ext2
cat /usr/lib/grub/i386-pc/cdboot.img "${BIOS_CORE}" > "${ISO}/boot/grub/bios.img"

grub-mkstandalone \
    -O x86_64-efi \
    -o "${ISO}/EFI/BOOT/BOOTX64.EFI" \
    --modules="part_gpt part_msdos fat iso9660 ext2 normal boot linux configfile search search_fs_file search_label all_video gfxterm gfxmenu png font serial terminal efi_gop efifwsetup" \
    "boot/grub/grub.cfg=${WORK}/grub-embed.cfg"

dd if=/dev/zero of="${ISO}/boot/grub/efi.img" bs=1M count=16 status=none
mkfs.vfat -F 16 -n "N3XOS_EFI" "${ISO}/boot/grub/efi.img" >/dev/null
mmd -i "${ISO}/boot/grub/efi.img" ::/EFI ::/EFI/BOOT
mcopy -i "${ISO}/boot/grub/efi.img" "${ISO}/EFI/BOOT/BOOTX64.EFI" ::/EFI/BOOT/BOOTX64.EFI

echo "[6/6] Assembling hybrid bootable ISO at ${ISO_OUT}..."
xorriso -as mkisofs \
    -iso-level 3 \
    -full-iso9660-filenames \
    -volid "N3XOS_${N3XOS_VERSION}" \
    -output "${ISO_OUT}" \
    -eltorito-boot boot/grub/bios.img \
        -no-emul-boot \
        -boot-load-size 4 \
        -boot-info-table \
        --grub2-boot-info \
        --grub2-mbr /usr/lib/grub/i386-pc/boot_hybrid.img \
    -eltorito-alt-boot \
        -e boot/grub/efi.img \
        -no-emul-boot \
    -isohybrid-gpt-basdat \
    "${ISO}"

(cd /dist && sha256sum "${ISO_NAME}" > "${ISO_NAME}.sha256")
if [[ -n "${HOST_UID:-}" && -n "${HOST_GID:-}" ]]; then
    chown "${HOST_UID}:${HOST_GID}" "${ISO_OUT}" "${ISO_OUT}.sha256"
fi

rm -rf "${WORK}"
ls -lh "${ISO_OUT}" "${ISO_OUT}.sha256"
