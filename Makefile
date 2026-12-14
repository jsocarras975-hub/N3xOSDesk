.PHONY: assets rootfs iso test-welcome test-qemu-uefi test-qemu-bios clean

N3XOS_VERSION ?= 1.0
SQUASHFS_COMP_LEVEL ?= 6

assets:
	@if python3 -c "import PIL, numpy" >/dev/null 2>&1; then \
		python3 scripts/generate-assets.py; \
	else \
		/usr/bin/python3 scripts/generate-assets.py; \
	fi

iso:
	SQUASHFS_COMP_LEVEL=$(SQUASHFS_COMP_LEVEL) N3XOS_VERSION=$(N3XOS_VERSION) bash ./scripts/build-iso.sh

test-welcome:
	docker run --rm -e QT_QPA_PLATFORM=offscreen \
		-v "$(CURDIR)/apps/n3xos-welcome:/test-app:ro" \
		n3xos-rootfs:$(N3XOS_VERSION) \
		python3 /test-app/test_welcome.py

test-qemu-uefi:
	bash ./scripts/test-iso-qemu.sh --mode uefi

test-qemu-bios:
	bash ./scripts/test-iso-qemu.sh --mode bios

clean:
	rm -rf build dist/*.iso dist/*.sha256
