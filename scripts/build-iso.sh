#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
N3XOS_VERSION="${N3XOS_VERSION:-1.0}"
# Flavor: full (default) or lite; env N3XOS_FLAVOR or --flavor <full|lite>
N3XOS_FLAVOR="${N3XOS_FLAVOR:-full}"
while [[ $# -gt 0 ]]; do
    case "$1" in
        --flavor)
            N3XOS_FLAVOR="$2"
            shift 2
            ;;
        --flavor=*)
            N3XOS_FLAVOR="${1#--flavor=}"
            shift
            ;;
        *)
            echo "Usage: $0 [--flavor full|lite]" >&2
            exit 2
            ;;
    esac
done
case "${N3XOS_FLAVOR}" in
    full) FLAVOR_SUFFIX="" ;;
    lite) FLAVOR_SUFFIX="-lite" ;;
    *)
        echo "ERROR: N3XOS_FLAVOR must be 'full' or 'lite', got '${N3XOS_FLAVOR}'" >&2
        exit 2
        ;;
esac
SQUASHFS_COMP_LEVEL="${SQUASHFS_COMP_LEVEL:-6}"
ROOTFS_IMAGE="n3xos-rootfs:${N3XOS_VERSION}${FLAVOR_SUFFIX}"
BUILDER_IMAGE="n3xos-iso-builder:latest"

# Pick a python3 binary that has Pillow and numpy installed
PY_BIN=""
for cand in python3 /usr/bin/python3; do
    if command -v "${cand}" >/dev/null 2>&1 && "${cand}" -c "import PIL, numpy" >/dev/null 2>&1; then
        PY_BIN="${cand}"
        break
    fi
done
if [[ -z "${PY_BIN}" ]]; then
    echo "ERROR: Could not find python3 with Pillow (PIL) and numpy installed." >&2
    exit 1
fi

echo "==> Step 1: Generating N3xOS Horizon branding assets..."
"${PY_BIN}" "${ROOT_DIR}/scripts/generate-assets.py"

# Auto-detect fast GCP mirror when reachable, else fall back to archive.ubuntu.com
if [[ -z "${UBUNTU_MIRROR:-}" ]]; then
    if curl -sIf --max-time 3 http://us-central1.gce.archive.ubuntu.com/ubuntu/dists/resolute/Release >/dev/null 2>&1; then
        UBUNTU_MIRROR="http://us-central1.gce.archive.ubuntu.com/ubuntu"
    else
        UBUNTU_MIRROR="http://archive.ubuntu.com/ubuntu"
    fi
fi
echo "==> Using Ubuntu APT mirror: ${UBUNTU_MIRROR}"

echo "==> Step 2: Building N3xOS rootfs Docker image (${ROOTFS_IMAGE}, flavor=${N3XOS_FLAVOR})..."
DOCKER_BUILDKIT=1 docker build \
    -f "${ROOT_DIR}/docker/Dockerfile.rootfs" \
    --build-arg "UBUNTU_MIRROR=${UBUNTU_MIRROR}" \
    --build-arg "N3XOS_VERSION=${N3XOS_VERSION}" \
    --build-arg "N3XOS_FLAVOR=${N3XOS_FLAVOR}" \
    -t "${ROOTFS_IMAGE}" \
    "${ROOT_DIR}"

echo "==> Step 3: Building N3xOS ISO builder image (${BUILDER_IMAGE})..."
DOCKER_BUILDKIT=1 docker build \
    -f "${ROOT_DIR}/docker/Dockerfile.iso-builder" \
    -t "${BUILDER_IMAGE}" \
    "${ROOT_DIR}"

mkdir -p "${ROOT_DIR}/dist"
CONTAINER_NAME="n3xos-export-$$"
cleanup() {
    docker rm -f "${CONTAINER_NAME}" >/dev/null 2>&1 || true
}
trap cleanup EXIT

echo "==> Step 4: Exporting rootfs and assembling bootable ISO..."
docker create --name "${CONTAINER_NAME}" "${ROOTFS_IMAGE}" /bin/true >/dev/null
docker export "${CONTAINER_NAME}" | docker run --rm -i \
    -e "N3XOS_VERSION=${N3XOS_VERSION}" \
    -e "N3XOS_FLAVOR=${N3XOS_FLAVOR}" \
    -e "SQUASHFS_COMP_LEVEL=${SQUASHFS_COMP_LEVEL}" \
    -e "HOST_UID=$(id -u)" \
    -e "HOST_GID=$(id -g)" \
    -v "${ROOT_DIR}/dist:/dist" \
    -v "${ROOT_DIR}/config/grub:/config/grub:ro" \
    "${BUILDER_IMAGE}"

echo "==> Build complete! Artifacts in ${ROOT_DIR}/dist:"
ls -lh "${ROOT_DIR}/dist/"
