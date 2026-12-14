#!/usr/bin/env bash
set -euo pipefail

N3XOS_VERSION="${N3XOS_VERSION:-1.0}"
N3XOS_CODENAME="${N3XOS_CODENAME:-Horizon}"
N3XOS_FLAVOR="${N3XOS_FLAVOR:-full}"
SQUASHFS_COMP_LEVEL="${SQUASHFS_COMP_LEVEL:-6}"
case "${N3XOS_FLAVOR}" in
    full)
        ISO_NAME="n3xos-${N3XOS_VERSION}-amd64.iso"
        VOLID="N3XOS_${N3XOS_VERSION}"
        FLAVOR_LABEL=""
        ;;
    lite)
        ISO_NAME="n3xos-${N3XOS_VERSION}-lite-amd64.iso"
        VOLID="N3XOS_${N3XOS_VERSION}_LITE"
        FLAVOR_LABEL=" (Lite)"
        ;;
    *)
        echo "ERROR: N3XOS_FLAVOR must be 'full' or 'lite', got '${N3XOS_FLAVOR}'" >&2
        exit 2
        ;;
esac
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

# Secure Boot chain: Microsoft-signed shim -> Canonical-signed GRUB.
# These come from the rootfs packages shim-signed / grub-efi-amd64-signed,
# so their versions always match the installed system. Fail the build
# rather than silently shipping an unsigned bootloader that Secure Boot
# machines (most Windows PCs) would refuse to start.
SHIM_SRC=""
for cand in \
    "${ROOTFS}/usr/lib/shim/shimx64.efi.signed.latest" \
    "${ROOTFS}/usr/lib/shim/shimx64.efi.signed"; do
    if [[ -f "${cand}" ]]; then SHIM_SRC="${cand}"; break; fi
done
GRUB_SIGNED_SRC=""
for cand in \
    "${ROOTFS}/usr/lib/grub/x86_64-efi-signed/gcdx64.efi.signed" \
    "${ROOTFS}/usr/lib/grub/x86_64-efi-signed/grubx64.efi.signed"; do
    if [[ -f "${cand}" ]]; then GRUB_SIGNED_SRC="${cand}"; break; fi
done
MM_SRC=""
for cand in \
    "${ROOTFS}/usr/lib/shim/mmx64.efi" \
    "${ROOTFS}/usr/lib/shim/mmx64.efi.signed"; do
    if [[ -f "${cand}" ]]; then MM_SRC="${cand}"; break; fi
done
if [[ -z "${SHIM_SRC}" || -z "${GRUB_SIGNED_SRC}" ]]; then
    echo "ERROR: Signed shim/GRUB not found in rootfs (shim='${SHIM_SRC}' grub='${GRUB_SIGNED_SRC}')." >&2
    echo "       Refusing to build an ISO that cannot boot with Secure Boot enabled." >&2
    exit 1
fi
cp "${SHIM_SRC}" "${ISO}/EFI/BOOT/BOOTX64.EFI"
cp "${GRUB_SIGNED_SRC}" "${ISO}/EFI/BOOT/grubx64.efi"
if [[ -n "${MM_SRC}" ]]; then
    cp "${MM_SRC}" "${ISO}/EFI/BOOT/mmx64.efi"
fi
# GRUB modules for the signed GRUB prefix (/boot/grub on the ISO filesystem)
mkdir -p "${ISO}/boot/grub/x86_64-efi"
if [[ -d "${ROOTFS}/usr/lib/grub/x86_64-efi" ]]; then
    cp "${ROOTFS}"/usr/lib/grub/x86_64-efi/*.mod "${ISO}/boot/grub/x86_64-efi/" 2>/dev/null || true
    cp "${ROOTFS}"/usr/lib/grub/x86_64-efi/*.lst "${ISO}/boot/grub/x86_64-efi/" 2>/dev/null || true
fi

echo "[3/6] Compressing rootfs to SquashFS (zstd level ${SQUASHFS_COMP_LEVEL})..."
mksquashfs "${ROOTFS}" "${ISO}/casper/filesystem.squashfs" \
    -comp zstd -Xcompression-level "${SQUASHFS_COMP_LEVEL}" \
    -b 1M -noappend

# Free unpacked rootfs immediately to keep peak disk usage minimal
rm -rf "${ROOTFS}"

echo "[4/6] Writing disk metadata and GRUB2 boot config..."
printf 'N3xOS %s "%s"%s - Release amd64 (%s)\n' \
    "${N3XOS_VERSION}" "${N3XOS_CODENAME}" "${FLAVOR_LABEL}" "$(date -u +%Y%m%d)" > "${ISO}/.disk/info"
touch "${ISO}/.disk/base_installable"
printf 'https://github.com/jsocarras975-hub/N3xOSDesk\n' > "${ISO}/.disk/release_notes_url"

cat > "${ISO}/README.diskdefines" <<EOF
#define DISKNAME  N3xOS ${N3XOS_VERSION} (${N3XOS_CODENAME})${FLAVOR_LABEL}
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

# UEFI: BOOTX64.EFI is the signed shim copied from the rootfs above; it
# chain-loads grubx64.efi (signed GRUB) from the same directory. The stub
# grub.cfg points GRUB at the real menu on the ISO filesystem, which is
# how Ubuntu's own live images boot under Secure Boot.
cp "${WORK}/grub-embed.cfg" "${ISO}/EFI/BOOT/grub.cfg"

dd if=/dev/zero of="${ISO}/boot/grub/efi.img" bs=1M count=16 status=none
mkfs.vfat -F 16 -n "N3XOS_EFI" "${ISO}/boot/grub/efi.img" >/dev/null
mmd -i "${ISO}/boot/grub/efi.img" ::/EFI ::/EFI/BOOT ::/boot ::/boot/grub
mcopy -i "${ISO}/boot/grub/efi.img" "${ISO}/EFI/BOOT/BOOTX64.EFI" ::/EFI/BOOT/BOOTX64.EFI
mcopy -i "${ISO}/boot/grub/efi.img" "${ISO}/EFI/BOOT/grubx64.efi" ::/EFI/BOOT/grubx64.efi
if [[ -f "${ISO}/EFI/BOOT/mmx64.efi" ]]; then
    mcopy -i "${ISO}/boot/grub/efi.img" "${ISO}/EFI/BOOT/mmx64.efi" ::/EFI/BOOT/mmx64.efi
fi
mcopy -i "${ISO}/boot/grub/efi.img" "${WORK}/grub-embed.cfg" ::/EFI/BOOT/grub.cfg
mcopy -i "${ISO}/boot/grub/efi.img" "${WORK}/grub-embed.cfg" ::/boot/grub/grub.cfg

echo "[6/6] Assembling hybrid bootable ISO at ${ISO_OUT}..."
xorriso -as mkisofs \
    -iso-level 3 \
    -full-iso9660-filenames \
    -volid "${VOLID}" \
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
