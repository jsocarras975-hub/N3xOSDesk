#!/usr/bin/env bash
# N3xOS weekly Timeshift snapshot (run by n3xos-timeshift-snapshot.timer).
#
# Honest no-op until the user has set Timeshift up: if Timeshift has no
# configuration yet, there is no snapshot device/mode chosen, so we log
# that and exit successfully instead of guessing a target disk.
set -uo pipefail

if [ ! -f /etc/timeshift/timeshift.json ] && [ ! -f /etc/timeshift.json ]; then
    echo "n3xos-timeshift-snapshot: Timeshift is not configured yet; skipping weekly snapshot."
    exit 0
fi

if ! command -v timeshift >/dev/null 2>&1; then
    echo "n3xos-timeshift-snapshot: timeshift command not found but a config exists." >&2
    exit 1
fi

# --tags W marks it weekly so Timeshift's own retention counts apply.
# --scripted suppresses interactive prompts for unattended runs.
exec timeshift --create --comments "N3xOS weekly snapshot" --tags W --scripted
