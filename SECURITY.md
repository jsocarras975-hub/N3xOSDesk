# Security Policy

## Supported versions

| Version | Supported |
|---|---|
| N3xOS 1.0 (Horizon), latest release | ✅ |
| Older / unreleased builds | ❌ — please update first |

N3xOS is built on Ubuntu 26.04 LTS and receives Ubuntu security updates
through `unattended-upgrades` (security pocket only) once installed.

## Reporting a vulnerability

Please report security issues privately, not in a public issue:

- Preferred: GitHub **Security Advisories** for this repository
  (Security tab → "Report a vulnerability"), if available.
- Otherwise, open a GitHub issue asking for a private contact channel
  **without** posting exploit details, then share details privately.

Include: affected version/ISO checksum, what you observed, steps to
reproduce, and impact. Please do not test against other people's
machines or data.

## Scope notes

- The live session is a try-before-you-install environment; do not store
  secrets in it.
- Secure Boot boots through the Microsoft-signed shim and
  Canonical-signed GRUB. If your firmware rejects the ISO, report your
  exact model and firmware version — do not disable Secure Boot on our
  advice alone.
