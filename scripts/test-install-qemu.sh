#!/usr/bin/env bash
# Automated installed-system boot test (Phase D).
#
# WHAT THIS PROVES
#   The exact rootfs shipped in the ISO, unpacked onto a real partitioned
#   disk (GPT: 512 MiB ESP + ext4 root), with the same post-install steps
#   Calamares is configured to do (remove casper/calamares, remove live
#   autologin + install icon, create a sudo user, write fstab/hostname,
#   regenerate initramfs, install the signed shim -> signed GRUB chain to
#   the ESP with a fallback BOOTX64.EFI), boots from that disk in QEMU/UEFI
#   to systemd and a login prompt, with no live medium attached.
#
# WHAT THIS DOES NOT PROVE
#   Calamares itself. Calamares has no supported unattended/headless mode,
#   so its UI, partitioning choices, LUKS, dual-boot resizing and module
#   execution are NOT exercised here; this script mimics its configured
#   end state instead. Real Calamares installs still need the manual
#   checklist in docs/HARDWARE-TEST.md. Do not claim "Calamares passed"
#   from a green run of this script. See docs/INSTALL-TEST.md.
#
# Requirements: xorriso, squashfs-tools, gdisk, dosfstools, e2fsprogs,
# util-linux (losetup), qemu-system-x86, OVMF, and sudo (loop mounts).
# The test user is `tester` / `n3xos-test-password` on a throwaway disk.
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ISO_PATH="${ROOT_DIR}/dist/n3xos-1.0-amd64.iso"
TIMEOUT_SEC=600
RAM_MB=4096
DISK_SIZE_GB=24
WORK_DIR="${ROOT_DIR}/build/install-test"

while [[ $# -gt 0 ]]; do
    case "$1" in
        --iso) ISO_PATH="$2"; shift 2 ;;
        --timeout) TIMEOUT_SEC="$2"; shift 2 ;;
        --ram) RAM_MB="$2"; shift 2 ;;
        --disk-size-gb) DISK_SIZE_GB="$2"; shift 2 ;;
        --work-dir) WORK_DIR="$2"; shift 2 ;;
        *)
            echo "Usage: $0 [--iso PATH] [--timeout SECONDS] [--ram MB] [--disk-size-gb GB] [--work-dir DIR]" >&2
            exit 2
            ;;
    esac
done

if [[ ! -f "${ISO_PATH}" ]]; then
    echo "ERROR: ISO not found at ${ISO_PATH}" >&2
    exit 1
fi
for tool in xorriso unsquashfs sgdisk mkfs.vfat mkfs.ext4 losetup qemu-system-x86_64; do
    if ! command -v "${tool}" >/dev/null 2>&1; then
        echo "ERROR: required tool '${tool}' not found" >&2
        exit 1
    fi
done

SUDO=()
if [[ "$(id -u)" -ne 0 ]]; then
    SUDO=(sudo)
fi

rm -rf "${WORK_DIR}"
mkdir -p "${WORK_DIR}/mnt"
SQUASHFS="${WORK_DIR}/filesystem.squashfs"
DISK_IMG="${WORK_DIR}/installed-disk.img"
MNT="${WORK_DIR}/mnt"
SERIAL_LOG="${WORK_DIR}/serial.log"
MON_SOCK="${WORK_DIR}/monitor.sock"
BOOT_PPM="${WORK_DIR}/installed-boot.ppm"
LOOP_DEV=""
QEMU_PID=""

cleanup() {
    if [[ -n "${QEMU_PID}" ]]; then
        kill "${QEMU_PID}" >/dev/null 2>&1 || true
        wait "${QEMU_PID}" >/dev/null 2>&1 || true
    fi
    # Unmount deepest first; ignore failures (already unmounted is fine).
    for mp in "${MNT}/run" "${MNT}/sys" "${MNT}/proc" "${MNT}/dev/pts" "${MNT}/dev" "${MNT}/boot/efi" "${MNT}"; do
        if mountpoint -q "${mp}" 2>/dev/null; then
            "${SUDO[@]}" umount "${mp}" >/dev/null 2>&1 || "${SUDO[@]}" umount -l "${mp}" >/dev/null 2>&1 || true
        fi
    done
    if [[ -n "${LOOP_DEV}" ]]; then
        "${SUDO[@]}" losetup -d "${LOOP_DEV}" >/dev/null 2>&1 || true
    fi
}
trap cleanup EXIT

echo "==> [1/6] Extracting casper/filesystem.squashfs from ${ISO_PATH}..."
xorriso -osirrox on -indev "${ISO_PATH}" \
    -extract /casper/filesystem.squashfs "${SQUASHFS}" >/dev/null 2>&1
chmod u+w "${SQUASHFS}"
ls -lh "${SQUASHFS}"
# CI sets this to reclaim disk before unpacking (the ISO is not needed again).
if [[ "${N3XOS_INSTALL_TEST_DELETE_ISO:-0}" == "1" ]]; then
    echo "==> Deleting ISO after extraction (N3XOS_INSTALL_TEST_DELETE_ISO=1)"
    rm -f "${ISO_PATH}"
fi

echo "==> [2/6] Creating ${DISK_SIZE_GB}G GPT disk (512M ESP + ext4 root)..."
truncate -s "${DISK_SIZE_GB}G" "${DISK_IMG}"
sgdisk --clear \
    --new=1:0:+512M --typecode=1:ef00 --change-name=1:N3XOS_EFI \
    --new=2:0:0 --typecode=2:8300 --change-name=2:N3XOS_ROOT \
    "${DISK_IMG}" >/dev/null
LOOP_DEV="$("${SUDO[@]}" losetup --find --show --partscan "${DISK_IMG}")"
echo "    loop device: ${LOOP_DEV}"
for _ in $(seq 1 20); do
    [[ -b "${LOOP_DEV}p1" && -b "${LOOP_DEV}p2" ]] && break
    sleep 0.5
done
"${SUDO[@]}" mkfs.vfat -F 32 -n N3XOS_EFI "${LOOP_DEV}p1" >/dev/null
"${SUDO[@]}" mkfs.ext4 -q -L N3XOS_ROOT "${LOOP_DEV}p2"
ESP_UUID="$("${SUDO[@]}" blkid -s UUID -o value "${LOOP_DEV}p1")"
ROOT_UUID="$("${SUDO[@]}" blkid -s UUID -o value "${LOOP_DEV}p2")"
echo "    ESP UUID=${ESP_UUID} root UUID=${ROOT_UUID}"

echo "==> [3/6] Unpacking squashfs onto the root partition (Calamares unpackfs equivalent)..."
"${SUDO[@]}" mount "${LOOP_DEV}p2" "${MNT}"
"${SUDO[@]}" unsquashfs -f -d "${MNT}" "${SQUASHFS}" >/dev/null
rm -f "${SQUASHFS}"
"${SUDO[@]}" mkdir -p "${MNT}/boot/efi"
"${SUDO[@]}" mount "${LOOP_DEV}p1" "${MNT}/boot/efi"
df -h "${MNT}" | tail -n 1

echo "==> [4/6] Applying Calamares-configured post-install state in chroot..."
# policy-rc.d stops maintainer scripts trying to start services in chroot.
printf '#!/bin/sh\nexit 101\n' | "${SUDO[@]}" tee "${MNT}/usr/sbin/policy-rc.d" >/dev/null
"${SUDO[@]}" chmod 0755 "${MNT}/usr/sbin/policy-rc.d"
for d in dev dev/pts proc sys run; do
    "${SUDO[@]}" mkdir -p "${MNT}/${d}"
    "${SUDO[@]}" mount --bind "/${d}" "${MNT}/${d}"
done

# packages.conf: remove casper/calamares. users.conf: sudo user.
# shellprocess-cleanup.conf: live autologin, install icon, manifest.
"${SUDO[@]}" chroot "${MNT}" /bin/bash -euo pipefail -c '
    export DEBIAN_FRONTEND=noninteractive
    apt-get purge -y casper calamares calamares-data
    rm -f /etc/sddm.conf.d/20-live-autologin.conf
    rm -f /etc/skel/Desktop/install-n3xos.desktop
    rm -f /home/*/Desktop/install-n3xos.desktop
    rm -f /n3xos-filesystem.manifest
    GROUPS_LIST=""
    for g in adm cdrom dip plugdev video audio netdev sudo; do
        if getent group "$g" >/dev/null; then
            GROUPS_LIST="${GROUPS_LIST:+$GROUPS_LIST,}$g"
        fi
    done
    useradd -m -s /bin/bash -G "$GROUPS_LIST" tester
    echo "tester:n3xos-test-password" | chpasswd
    echo "n3xos-vm" > /etc/hostname
    printf "127.0.0.1 localhost\n127.0.1.1 n3xos-vm\n" > /etc/hosts
    : > /etc/machine-id
    rm -f /var/lib/dbus/machine-id
    ln -s /etc/machine-id /var/lib/dbus/machine-id
    update-initramfs -u -k all
'

# fstab (Calamares fstab module equivalent)
printf 'UUID=%s / ext4 defaults 0 1\nUUID=%s /boot/efi vfat umask=0077 0 1\n' \
    "${ROOT_UUID}" "${ESP_UUID}" | "${SUDO[@]}" tee "${MNT}/etc/fstab" >/dev/null
cat "${MNT}/etc/fstab"

echo "==> [5/6] Installing signed shim -> signed GRUB chain to the ESP..."
KVER="$(ls -1 "${MNT}/boot" | sed -n 's/^vmlinuz-//p' | sort -V | tail -n1)"
if [[ -z "${KVER}" || ! -f "${MNT}/boot/initrd.img-${KVER}" ]]; then
    echo "ERROR: kernel/initrd not found in installed root" >&2
    exit 1
fi
echo "    kernel: ${KVER}"
# grub-install lays down GRUB modules under /boot/grub; --removable +
# --no-nvram because a chroot has no EFI NVRAM to write.
"${SUDO[@]}" chroot "${MNT}" grub-install \
    --target=x86_64-efi --efi-directory=/boot/efi \
    --bootloader-id=n3xos --removable --no-nvram --recheck

# Main GRUB menu on the root filesystem. No `quiet`: serial markers are
# the pass evidence. console=ttyS0 makes systemd spawn a serial getty.
"${SUDO[@]}" tee "${MNT}/boot/grub/grub.cfg" >/dev/null <<EOF
set timeout=3
set default=0
insmod part_gpt
insmod ext2
search --no-floppy --fs-uuid --set=root ${ROOT_UUID}
menuentry "N3xOS (installed, automated test)" {
    linux /boot/vmlinuz-${KVER} root=UUID=${ROOT_UUID} ro console=tty0 console=ttyS0,115200n8 systemd.show_status=true
    initrd /boot/initrd.img-${KVER}
}
EOF

# Signed chain, same sources assemble-iso.sh uses for the ISO.
SHIM_SRC=""
for cand in "${MNT}/usr/lib/shim/shimx64.efi.signed.latest" "${MNT}/usr/lib/shim/shimx64.efi.signed"; do
    if [[ -f "${cand}" ]]; then SHIM_SRC="${cand}"; break; fi
done
# Installed systems need grubx64.efi.signed. gcdx64.efi.signed is the
# CD/ISO variant whose embedded config searches for /.disk/info and
# drops to a grub> prompt on a hard disk (observed in CI run 1).
GRUB_SIGNED_SRC=""
for cand in "${MNT}/usr/lib/grub/x86_64-efi-signed/grubx64.efi.signed"; do
    if [[ -f "${cand}" ]]; then GRUB_SIGNED_SRC="${cand}"; break; fi
done
MM_SRC=""
for cand in "${MNT}/usr/lib/shim/mmx64.efi" "${MNT}/usr/lib/shim/mmx64.efi.signed"; do
    if [[ -f "${cand}" ]]; then MM_SRC="${cand}"; break; fi
done
if [[ -z "${SHIM_SRC}" || -z "${GRUB_SIGNED_SRC}" ]]; then
    echo "ERROR: signed shim/GRUB not found in installed root" >&2
    exit 1
fi
# ESP layout mirrors a real install: EFI/n3xos/ plus the removable-media
# fallback EFI/BOOT/BOOTX64.EFI (Calamares installEFIFallback: true).
# Each shim sits next to its grubx64.efi and a stub grub.cfg that hands
# off to the real menu on the root filesystem.
for esp_dir in "${MNT}/boot/efi/EFI/n3xos" "${MNT}/boot/efi/EFI/BOOT"; do
    "${SUDO[@]}" mkdir -p "${esp_dir}"
    "${SUDO[@]}" cp "${GRUB_SIGNED_SRC}" "${esp_dir}/grubx64.efi"
    if [[ -n "${MM_SRC}" ]]; then
        "${SUDO[@]}" cp "${MM_SRC}" "${esp_dir}/mmx64.efi"
    fi
    printf 'search --no-floppy --fs-uuid --set=root %s\nset prefix=($root)/boot/grub\nconfigfile $prefix/grub.cfg\n' \
        "${ROOT_UUID}" | "${SUDO[@]}" tee "${esp_dir}/grub.cfg" >/dev/null
done
"${SUDO[@]}" cp "${SHIM_SRC}" "${MNT}/boot/efi/EFI/n3xos/shimx64.efi"
"${SUDO[@]}" cp "${SHIM_SRC}" "${MNT}/boot/efi/EFI/BOOT/BOOTX64.EFI"

# Remove chroot-only policy stub, then unmount everything before QEMU
# opens the disk (a mounted filesystem + QEMU writes would corrupt it).
"${SUDO[@]}" rm -f "${MNT}/usr/sbin/policy-rc.d"
sync
for mp in "${MNT}/run" "${MNT}/sys" "${MNT}/proc" "${MNT}/dev/pts" "${MNT}/dev" "${MNT}/boot/efi" "${MNT}"; do
    "${SUDO[@]}" umount "${mp}"
done
"${SUDO[@]}" losetup -d "${LOOP_DEV}"
LOOP_DEV=""

echo "==> [6/6] Booting installed disk in QEMU (UEFI, no live medium)..."
OVMF_CODE=""
OVMF_VARS=""
for c in /usr/share/OVMF/OVMF_CODE_4M.fd /usr/share/OVMF/OVMF_CODE.fd /usr/share/qemu/OVMF.fd; do
    if [[ -f "${c}" ]]; then OVMF_CODE="${c}"; break; fi
done
for v in /usr/share/OVMF/OVMF_VARS_4M.fd /usr/share/OVMF/OVMF_VARS.fd; do
    if [[ -f "${v}" ]]; then OVMF_VARS="${v}"; break; fi
done
if [[ -z "${OVMF_CODE}" ]]; then
    echo "ERROR: OVMF UEFI firmware not found" >&2
    exit 1
fi
cp "${OVMF_VARS:-$OVMF_CODE}" "${WORK_DIR}/OVMF_VARS.fd"

QEMU_ACCEL=()
if [[ -r /dev/kvm && -w /dev/kvm ]]; then
    QEMU_ACCEL=(-enable-kvm -cpu host)
    echo "==> Using KVM hardware acceleration"
else
    QEMU_ACCEL=(-accel tcg -cpu max)
    echo "==> Using QEMU TCG emulation (timeout ${TIMEOUT_SEC}s)"
fi

qemu-system-x86_64 \
    "${QEMU_ACCEL[@]}" \
    -m "${RAM_MB}" \
    -smp 2 \
    -machine q35 \
    -drive "if=pflash,format=raw,readonly=on,file=${OVMF_CODE}" \
    -drive "if=pflash,format=raw,file=${WORK_DIR}/OVMF_VARS.fd" \
    -drive "file=${DISK_IMG},format=raw,if=ide,index=0" \
    -boot c \
    -vga virtio \
    -display none \
    -serial "file:${SERIAL_LOG}" \
    -monitor "unix:${MON_SOCK},server,nowait" \
    -no-reboot &
QEMU_PID=$!

send_mon() {
    python3 -c '
import socket, sys, time
s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
s.connect(sys.argv[1])
s.sendall((sys.argv[2] + "\n").encode())
time.sleep(0.2)
s.close()
' "${MON_SOCK}" "$1" 2>/dev/null || true
}
for _ in $(seq 1 30); do
    [[ -S "${MON_SOCK}" ]] && break
    sleep 0.5
done

FOUND_SYSTEMD=0
FOUND_LOGIN=0
FOUND_FAILURE=""
START_TS=$(date +%s)
while true; do
    ELAPSED=$(( $(date +%s) - START_TS ))
    if [[ -f "${SERIAL_LOG}" ]]; then
        grep -qE "systemd\[1\]: systemd" "${SERIAL_LOG}" 2>/dev/null && FOUND_SYSTEMD=1
        grep -qE "n3xos-vm login:" "${SERIAL_LOG}" 2>/dev/null && FOUND_LOGIN=1
        if grep -qiE "kernel panic|you are in emergency mode|failed to mount /boot/efi|unable to mount root|no such device: /.disk|^grub> " "${SERIAL_LOG}" 2>/dev/null; then
            FOUND_FAILURE="panic/emergency/mount failure marker in serial log"
        fi
    fi
    if [[ "${FOUND_SYSTEMD}" -eq 1 && "${FOUND_LOGIN}" -eq 1 ]]; then
        break
    fi
    if [[ -n "${FOUND_FAILURE}" ]]; then
        break
    fi
    if [[ "${ELAPSED}" -ge "${TIMEOUT_SEC}" ]]; then
        FOUND_FAILURE="timeout after ${TIMEOUT_SEC}s"
        break
    fi
    if ! kill -0 "${QEMU_PID}" >/dev/null 2>&1; then
        FOUND_FAILURE="QEMU exited early"
        break
    fi
    sleep 2
done

send_mon "screendump ${BOOT_PPM}"
sleep 1

echo "==> Installed-system boot summary:"
echo "    systemd reached   : ${FOUND_SYSTEMD}"
echo "    login prompt      : ${FOUND_LOGIN}"
echo "    serial log        : ${SERIAL_LOG}"
[[ -f "${BOOT_PPM}" ]] && echo "    screendump        : ${BOOT_PPM}"
if [[ -f "${SERIAL_LOG}" ]]; then
    echo "--- Tail of serial.log ---"
    tail -n 40 "${SERIAL_LOG}" || true
fi

if [[ "${FOUND_SYSTEMD}" -eq 1 && "${FOUND_LOGIN}" -eq 1 && -z "${FOUND_FAILURE}" ]]; then
    echo "==> PASS: installed N3xOS disk booted to systemd + login in QEMU (UEFI)."
    echo "    (Proves the installed boot chain; Calamares UI itself was not run.)"
    exit 0
else
    echo "==> FAIL: installed-system boot test failed: ${FOUND_FAILURE:-markers missing}" >&2
    exit 1
fi
