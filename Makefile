.PHONY: assets rootfs iso iso-lite test-config test-welcome test-qemu-uefi test-qemu-bios clean

N3XOS_VERSION ?= 1.0
# Flavor: full (default) or lite, e.g. `make iso N3XOS_FLAVOR=lite`
N3XOS_FLAVOR ?= full
SQUASHFS_COMP_LEVEL ?= 6
FLAVOR_SUFFIX := $(if $(filter lite,$(N3XOS_FLAVOR)),-lite,)
ISO_NAME := n3xos-$(N3XOS_VERSION)$(FLAVOR_SUFFIX)-amd64.iso

assets:
	@if python3 -c "import PIL, numpy" >/dev/null 2>&1; then \
		python3 scripts/generate-assets.py; \
	else \
		/usr/bin/python3 scripts/generate-assets.py; \
	fi

# Build only the rootfs Docker image (what test-welcome runs inside).
rootfs: assets
	DOCKER_BUILDKIT=1 docker build \
		-f docker/Dockerfile.rootfs \
		--build-arg "N3XOS_VERSION=$(N3XOS_VERSION)" \
		--build-arg "N3XOS_FLAVOR=$(N3XOS_FLAVOR)" \
		-t n3xos-rootfs:$(N3XOS_VERSION)$(FLAVOR_SUFFIX) \
		.

iso:
	SQUASHFS_COMP_LEVEL=$(SQUASHFS_COMP_LEVEL) N3XOS_VERSION=$(N3XOS_VERSION) N3XOS_FLAVOR=$(N3XOS_FLAVOR) bash ./scripts/build-iso.sh

iso-lite:
	$(MAKE) iso N3XOS_FLAVOR=lite

# Fast config validation (no Docker/ISO needed; needs PyYAML: pip install pyyaml)
test-config:
	python3 -m unittest discover -s tests -v

# Depends on rootfs so the image it runs inside always exists and is current.
test-welcome: rootfs
	docker run --rm -e QT_QPA_PLATFORM=offscreen \
		-v "$(CURDIR)/apps/n3xos-welcome:/test-app:ro" \
		n3xos-rootfs:$(N3XOS_VERSION)$(FLAVOR_SUFFIX) \
		python3 /test-app/test_welcome.py

test-qemu-uefi:
	bash ./scripts/test-iso-qemu.sh --mode uefi --iso dist/$(ISO_NAME)

test-qemu-bios:
	bash ./scripts/test-iso-qemu.sh --mode bios --iso dist/$(ISO_NAME)

clean:
	rm -rf build dist/*.iso dist/*.sha256
