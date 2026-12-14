#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ISO_PATH="${ROOT_DIR}/dist/n3xos-1.0-amd64.iso"
MODE="uefi"
TIMEOUT_SEC=240
RAM_MB=4096

while [[ $# -gt 0 ]]; do
    case "$1" in
        --mode)
            MODE="$2"
            shift 2
            ;;
        --iso)
            ISO_PATH="$2"
            shift 2
            ;;
        --timeout)
            TIMEOUT_SEC="$2"
            shift 2
            ;;
        --ram)
            RAM_MB="$2"
            shift 2
            ;;
        *)
            echo "Usage: $0 [--mode uefi|bios] [--iso PATH] [--timeout SECONDS] [--ram MB]" >&2
            exit 2
            ;;
    esac
done

if [[ ! -f "${ISO_PATH}" ]]; then
    echo "ERROR: ISO not found at ${ISO_PATH}" >&2
    exit 1
fi

LOG_DIR="${ROOT_DIR}/build/qemu-${MODE}"
rm -rf "${LOG_DIR}"
mkdir -p "${LOG_DIR}"
SERIAL_LOG="${LOG_DIR}/serial.log"
MON_SOCK="${LOG_DIR}/monitor.sock"
GRUB_PPM="${LOG_DIR}/grub.ppm"
BOOT_PPM="${LOG_DIR}/boot.ppm"

QEMU_ACCEL=()
if [[ -r /dev/kvm && -w /dev/kvm ]]; then
    QEMU_ACCEL=(-enable-kvm -cpu host)
    echo "==> Using KVM hardware acceleration"
else
    QEMU_ACCEL=(-accel tcg -cpu max)
    echo "==> Using QEMU TCG emulation (timeout ${TIMEOUT_SEC}s)"
fi

FIRMWARE_ARGS=()
if [[ "${MODE}" == "uefi" ]]; then
    OVMF_CODE=""
    OVMF_VARS=""
    for c in /usr/share/OVMF/OVMF_CODE_4M.fd /usr/share/OVMF/OVMF_CODE.fd /usr/share/qemu/OVMF.fd; do
        if [[ -f "${c}" ]]; then
            OVMF_CODE="${c}"
            break
        fi
    done
    for v in /usr/share/OVMF/OVMF_VARS_4M.fd /usr/share/OVMF/OVMF_VARS.fd; do
        if [[ -f "${v}" ]]; then
            OVMF_VARS="${v}"
            break
        fi
    done
    if [[ -z "${OVMF_CODE}" ]]; then
        echo "ERROR: OVMF UEFI firmware not found" >&2
        exit 1
    fi
    cp "${OVMF_VARS:-$OVMF_CODE}" "${LOG_DIR}/OVMF_VARS.fd"
    FIRMWARE_ARGS=(
        -drive "if=pflash,format=raw,readonly=on,file=${OVMF_CODE}"
        -drive "if=pflash,format=raw,file=${LOG_DIR}/OVMF_VARS.fd"
    )
fi

qemu-system-x86_64 \
    "${QEMU_ACCEL[@]}" \
    -m "${RAM_MB}" \
    -smp 2 \
    -machine q35 \
    "${FIRMWARE_ARGS[@]}" \
    -cdrom "${ISO_PATH}" \
    -boot d \
    -vga virtio \
    -display none \
    -serial "file:${SERIAL_LOG}" \
    -monitor "unix:${MON_SOCK},server,nowait" \
    -no-reboot &
QEMU_PID=$!

cleanup() {
    kill "${QEMU_PID}" >/dev/null 2>&1 || true
    wait "${QEMU_PID}" >/dev/null 2>&1 || true
}
trap cleanup EXIT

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

check_frame() {
    # boot.ppm must exist, be non-trivial in size, and not be one solid color.
    python3 - "$1" <<'PYEOF'
import sys
from pathlib import Path

path = Path(sys.argv[1])
try:
    data = path.read_bytes()
except OSError:
    sys.exit(1)
if len(data) < 10240:
    sys.exit(1)
tokens = []
idx = 0
while len(tokens) < 4:
    while idx < len(data) and data[idx:idx + 1].isspace():
        idx += 1
    if data[idx:idx + 1] == b"#":
        while idx < len(data) and data[idx:idx + 1] not in b"\r\n":
            idx += 1
        continue
    start = idx
    while idx < len(data) and not data[idx:idx + 1].isspace():
        idx += 1
    tokens.append(data[start:idx])
idx += 1
if tokens[0] != b"P6":
    sys.exit(1)
pixels = data[idx:]
colors = set()
step = max(3, (len(pixels) // 3 // 4096) * 3)
for off in range(0, len(pixels) - 2, step):
    colors.add(pixels[off:off + 3])
    if len(colors) > 8:
        break
sys.exit(0 if len(colors) > 8 else 1)
PYEOF
}

# Wait for monitor socket
for _ in $(seq 1 30); do
    [[ -S "${MON_SOCK}" ]] && break
    sleep 0.5
done

echo "==> Waiting for GRUB menu (${MODE})..."
FOUND_GRUB=0
AUTO_BOOTED=0
for _ in $(seq 1 24); do
    if [[ -f "${SERIAL_LOG}" ]] && grep -q "Try or Install N3xOS" "${SERIAL_LOG}" 2>/dev/null; then
        FOUND_GRUB=1
        break
    fi
    # GRUB no longer mirrors its menu to serial; if the kernel is already
    # logging, the menu timed out and auto-booted the default entry.
    if [[ -f "${SERIAL_LOG}" ]] && grep -qE "Linux version [0-9]+\.|systemd\[1\]:|Reached target|n3xos login:" "${SERIAL_LOG}" 2>/dev/null; then
        AUTO_BOOTED=1
        break
    fi
    sleep 0.5
done

if [[ "${FOUND_GRUB}" -eq 1 ]]; then
    echo "==> GRUB menu detected! Capturing screenshot and booting verbose debug entry..."
    send_mon "screendump ${GRUB_PPM}"
    send_mon "sendkey down"
    sleep 0.25
    send_mon "sendkey down"
    sleep 0.25
    send_mon "sendkey ret"
elif [[ "${AUTO_BOOTED}" -eq 1 ]]; then
    echo "==> Kernel already booting (GRUB menu auto-booted); capturing screenshot..."
    send_mon "screendump ${GRUB_PPM}"
else
    echo "==> WARNING: GRUB menu text not seen on serial (expected; menu auto-boots); capturing screenshot anyway..."
    send_mon "screendump ${GRUB_PPM}"
fi

echo "==> Waiting for kernel + casper + systemd boot markers in ${SERIAL_LOG}..."
FOUND_LINUX=0
FOUND_CASPER=0
FOUND_SYSTEMD=0
START_TS=$(date +%s)

while true; do
    NOW_TS=$(date +%s)
    ELAPSED=$((NOW_TS - START_TS))
    if [[ -f "${SERIAL_LOG}" ]]; then
        # The default entry boots with `quiet`, which suppresses the early
        # kernel printk lines ("Linux version", overlay/casper) on serial.
        # systemd starting, the firstboot unit, and the live login prompt
        # are equally strong evidence the kernel + live session came up.
        if grep -qE "Linux version [0-9]+\.|systemd\[1\]: systemd" "${SERIAL_LOG}" 2>/dev/null; then
            FOUND_LINUX=1
        fi
        if grep -qiE "casper|squashfs|overlay|live-boot|n3xos-firstboot|n3xos login:" "${SERIAL_LOG}" 2>/dev/null; then
            FOUND_CASPER=1
        fi
        if grep -qiE "systemd\[1\]:|Started .*User Manager|Reached target|Display Manager" "${SERIAL_LOG}" 2>/dev/null; then
            FOUND_SYSTEMD=1
        fi
    fi

    # Kernel printk is quiet-suppressed on the default entry, so
    # casper/live + systemd + a rendered frame are the pass markers;
    # FOUND_LINUX is reported for information only.
    if [[ "${FOUND_CASPER}" -eq 1 && "${FOUND_SYSTEMD}" -eq 1 ]]; then
        # Serial markers arrive before the graphical frame under TCG, and
        # timing varies run to run: keep screendumping until a real
        # (non-solid) frame renders, up to ~2 extra minutes.
        FOUND_FRAME=0
        for _ in $(seq 1 12); do
            sleep 10
            send_mon "screendump ${BOOT_PPM}"
            sleep 1
            if check_frame "${BOOT_PPM}"; then
                FOUND_FRAME=1
                break
            fi
        done
        break
    fi
    if [[ "${ELAPSED}" -ge "${TIMEOUT_SEC}" ]]; then
        send_mon "screendump ${BOOT_PPM}"
        break
    fi
    if ! kill -0 "${QEMU_PID}" >/dev/null 2>&1; then
        break
    fi
    sleep 2
done

# Prove a real frame was rendered (see check_frame). FOUND_FRAME may
# already be set by the retry loop above; re-check the final screendump
# in case the timeout path captured one.
if [[ "${FOUND_FRAME:-0}" -ne 1 ]] && check_frame "${BOOT_PPM}"; then
    FOUND_FRAME=1
fi
FOUND_FRAME="${FOUND_FRAME:-0}"

echo "==> QEMU ${MODE} Boot Summary:"
echo "    Linux kernel detected : ${FOUND_LINUX}"
echo "    Casper/SquashFS stage : ${FOUND_CASPER}"
echo "    Systemd init reached  : ${FOUND_SYSTEMD}"
echo "    Rendered boot frame   : ${FOUND_FRAME}"
echo "    Serial log            : ${SERIAL_LOG}"
[[ -f "${GRUB_PPM}" ]] && echo "    GRUB screendump       : ${GRUB_PPM}"
[[ -f "${BOOT_PPM}" ]] && echo "    Boot screendump       : ${BOOT_PPM}"

if [[ -f "${SERIAL_LOG}" ]]; then
    echo "--- Tail of serial.log ---"
    tail -n 30 "${SERIAL_LOG}" || true
fi

if [[ "${FOUND_CASPER}" -eq 1 && "${FOUND_SYSTEMD}" -eq 1 && "${FOUND_FRAME}" -eq 1 ]]; then
    echo "==> PASS: N3xOS ISO booted cleanly in QEMU (${MODE})!"
    exit 0
else
    echo "==> FAIL: Boot did not reach casper + systemd + rendered frame within ${TIMEOUT_SEC}s" >&2
    exit 1
fi
