# Notices & Third-Party Licenses

The **N3xOSDesk code in this repository** (build scripts, configs,
Welcome app, branding generator, docs) is MIT-licensed — see
[LICENSE](LICENSE).

The **N3xOS ISO** additionally redistributes third-party software under
its own licenses. The MIT license does **not** cover these components.
Highlights (not exhaustive — every Ubuntu package ships its copyright
file under `/usr/share/doc/<package>/copyright` on the installed system):

- **Ubuntu 26.04 LTS packages** — Canonical/Ubuntu and upstream
  licenses (mostly GPL/LGPL/MIT/Apache-2.0 per package). Ubuntu is a
  trademark of Canonical Ltd.; N3xOS is not affiliated with or endorsed
  by Canonical.
- **KDE Plasma / KDE Frameworks** — GPL/LGPL (KDE e.V.).
- **Calamares installer** — GPL-3.0.
- **Mozilla Firefox** — MPL-2.0, installed from Mozilla's official APT
  repository; Firefox trademarks belong to Mozilla.
- **Steam installer** (`steam-installer`) — Valve's proprietary Steam
  client terms apply when you install/run Steam; the Debian/Ubuntu
  installer package itself is redistributed under its package license.
- **Wine / Winetricks / Lutris / GameMode / MangoHud / Gamescope** —
  LGPL/GPL/MIT per project.
- **LibreOffice** — MPL-2.0/LGPL. **VLC** — GPL/LGPL.
- **FFmpeg / GStreamer codecs** — LGPL/GPL, and some codecs may be
  subject to patent licensing in your jurisdiction; the Ubuntu
  `*-restricted-extras`-style codec packages are redistributed as
  Ubuntu provides them.
- **Flatpak / Flathub** — apps you install from Flathub are under
  their own licenses, shown in Discover before install.
- **Fonts** — Liberation/Carlito/Caladea/Noto under SIL OFL / Apache /
  MIT-style font licenses. Microsoft core fonts are **not** included
  (no EULA preseeding); metric-compatible substitutes ship instead.
- **Linux kernel & firmware** — GPL-2.0 (kernel); `linux-firmware`
  blobs under their vendors' redistribution terms; CPU microcode under
  Intel/AMD terms.

If you redistribute the ISO or a derivative, you are responsible for
complying with each component's license, including source-offer
obligations for copyleft components.
