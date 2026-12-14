#!/usr/bin/env bash
set -uo pipefail

STAMP="/var/lib/n3xos/.firstboot-done"
mkdir -p /var/lib/n3xos

# Ensure Flathub remote is registered cleanly
if command -v flatpak >/dev/null 2>&1; then
    if ! flatpak remotes --system --columns=name 2>/dev/null | grep -qx "flathub"; then
        flatpak remote-add --system --if-not-exists flathub \
            https://dl.flathub.org/repo/flathub.flatpakrepo >/dev/null 2>&1 || true
    fi
fi

# Enable safe default desktop firewall (deny incoming, allow outgoing)
if command -v ufw >/dev/null 2>&1; then
    ufw default deny incoming >/dev/null 2>&1 || true
    ufw default allow outgoing >/dev/null 2>&1 || true
    ufw --force enable >/dev/null 2>&1 || true
fi

touch "$STAMP"
exit 0
