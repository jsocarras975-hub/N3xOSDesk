#!/usr/bin/env bash
set -uo pipefail

STAMP="/var/lib/n3xos/.firstboot-done"
mkdir -p /var/lib/n3xos

# The done-stamp is only written once both checks below are verified.
# On any failure this exits nonzero without stamping, so the unit's
# ConditionPathExists lets it retry on the next boot. Every step is
# idempotent, so re-running after a partial success is safe.
ok=1

# Ensure Flathub remote is registered cleanly, then verify it is present
if command -v flatpak >/dev/null 2>&1; then
    if ! flatpak remotes --system --columns=name 2>/dev/null | grep -qx "flathub"; then
        flatpak remote-add --system --if-not-exists flathub \
            https://dl.flathub.org/repo/flathub.flatpakrepo >/dev/null 2>&1 || ok=0
    fi
    if ! flatpak remotes --system --columns=name 2>/dev/null | grep -qx "flathub"; then
        echo "n3xos-firstboot: Flathub remote not registered; will retry next boot" >&2
        ok=0
    fi
else
    echo "n3xos-firstboot: flatpak not found; will retry next boot" >&2
    ok=0
fi

# Enable safe default desktop firewall (deny incoming, allow outgoing),
# then verify it is actually active
if command -v ufw >/dev/null 2>&1; then
    ufw default deny incoming >/dev/null 2>&1 || ok=0
    ufw default allow outgoing >/dev/null 2>&1 || ok=0
    ufw --force enable >/dev/null 2>&1 || ok=0
    if ! ufw status 2>/dev/null | grep -qi "^Status: active"; then
        echo "n3xos-firstboot: UFW not active; will retry next boot" >&2
        ok=0
    fi
else
    echo "n3xos-firstboot: ufw not found; will retry next boot" >&2
    ok=0
fi

if [ "$ok" -ne 1 ]; then
    exit 1
fi

touch "$STAMP"
exit 0
