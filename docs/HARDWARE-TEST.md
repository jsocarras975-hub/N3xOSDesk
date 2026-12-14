# N3xOS Hardware Test Checklist

QEMU proves the ISO boots in a virtual machine. Only real hardware proves it
boots on *your* laptop — Wi-Fi cards, sound chips, touchpads, and firmware
quirks do not exist in QEMU. Use this checklist the first time N3xOS meets a
real machine, and record the results at the bottom.

**Target machines:**

- **HP ProBook 640 G5** (16 GB RAM, currently Windows 11; planned Linux-only)
- **Nimo N153** (AMD Ryzen 5 6600H, Radeon 660M graphics)

The same checklist works for any other laptop. Test the live session fully
before installing anything.

## Before you start

- [ ] **Back up everything important** on the test machine to somewhere else
      (external drive or cloud). An erase-disk install has no undo.
- [ ] Plug in the charger and leave it plugged in for the whole test.
- [ ] Make the USB with [USB-GUIDE.md](USB-GUIDE.md) and verify the checksum.
      Write down which release/tag and which tool (Rufus/Ventoy/Etcher) you used.
- [ ] **Secure Boot stays ON.** If N3xOS only boots with it off, that is a
      bug to record, not a setting to accept quietly.
- [ ] For dual-boot tests:
  - [ ] In Windows, shrink the Windows partition first (Disk Management →
        Shrink Volume) to leave free space for N3xOS.
  - [ ] Turn off **Fast Startup** in Windows (Control Panel → Power Options →
        "Choose what the power buttons do") so Windows fully shuts down.
  - [ ] If BitLocker is on, save the recovery key somewhere you can reach
        without this computer. Changing boot settings can trigger a
        recovery-key prompt.
- [ ] Note the machine's exact model, RAM, storage size, and current OS
      (Windows version) in the results table.

## 1. Live boot (nothing installed yet)

Boot from the USB (HP: `Esc` then `F9`; try `F12`/`F8`/`F11`/`Esc` on the
Nimo) and choose the UEFI entry for the USB.

- [ ] Boot menu lists the USB; N3xOS menu appears
- [ ] Live desktop loads without errors (note how long it took)
- [ ] Screen is at the native resolution; text is sharp, not stretched
- [ ] Brightness keys work
- [ ] Keyboard works, including function keys (volume, mute)
- [ ] Touchpad: pointer, tap-to-click, two-finger scroll, right-click
- [ ] Wi-Fi: networks listed, connects to your network, web page loads
      (test 5 GHz too if your router offers it)
- [ ] Sound: play a video or test sound — speakers work, volume keys work
- [ ] Headphones: plug in, sound switches to them, unplug switches back
- [ ] Bluetooth: can see nearby devices (pairing optional in live session)
- [ ] Webcam: open the camera app, picture appears
- [ ] USB ports: plug in a mouse or drive, it is recognized
- [ ] Battery: icon shows a sensible percentage; unplug charger, it notices
- [ ] **N3xOS Welcome** opens and every page displays correctly
- [ ] Firefox opens and loads a page; LibreOffice opens a document
- [ ] Suspend: close the lid, wait a minute, open it — wakes back up,
      Wi-Fi reconnects
- [ ] Shut down cleanly from the live session

If something fails here, write down exactly what happened before installing.
Live-session failures usually repeat after install.

## 2. Install with Calamares

- [ ] Installer opens from the live desktop and is fully readable
      (no cut-off buttons or overlapping text)
- [ ] Language, keyboard layout, and time zone screens work; typing in the
      test box matches your keyboard
- [ ] Wi-Fi step connects (or can be skipped cleanly)
- [ ] Disk screen shows the correct drive and size
  - **Erase disk** (planned for the HP ProBook): the summary clearly says
    the whole disk will be erased
  - **Install alongside** (dual-boot): Windows is detected by name and the
    space slider behaves sensibly
- [ ] Encryption option (if you choose it): passphrase fields accept input
- [ ] User screen: name, username, password, auto-login choice all work
- [ ] Summary screen matches the choices you made — read it before confirming
- [ ] Install completes without errors (note how long it took)
- [ ] Restart prompt appears; removing the USB when told to works

## 3. First boot of the installed system

- [ ] Machine boots straight to the N3xOS login (no USB needed)
- [ ] Login with your password works; wrong password is rejected politely
- [ ] **N3xOS Welcome** opens on first login
- [ ] Wi-Fi reconnects automatically; web page loads
- [ ] Sound, brightness, touchpad, and function keys still work
- [ ] Display resolution and scaling look right
- [ ] Run system updates (Discover or Welcome) — they complete and, if a
      restart is requested, the machine restarts and logs back in fine
- [ ] Drivers: open Welcome's driver section (and/or Additional Drivers);
      note anything offered — especially Wi-Fi and graphics — and whether
      installing it helped or hurt
- [ ] Discover app store opens; install one small app from Flathub, run it,
      remove it
- [ ] Firefox plays a video with sound (codecs check)
- [ ] Suspend/resume works installed, not just live; wake from keyboard/lid
- [ ] Battery drains at a sane rate during 30 minutes of normal use
- [ ] Timeshift: create a first snapshot from Welcome; it completes
- [ ] Shut down and cold-boot once more, start to finish, no USB

## 4. Dual-boot checks (only if Windows was kept)

- [ ] Boot menu (GRUB) appears and lists both N3xOS and Windows
- [ ] Choosing Windows boots Windows normally, files intact
- [ ] Choosing N3xOS boots N3xOS normally
- [ ] Clock shows the correct time in **both** systems after switching
      (a wrong clock in one of them is a known, fixable quirk — record it)
- [ ] Windows still updates and restarts without removing the boot menu
- [ ] Shared files: if you keep documents on the Windows partition, N3xOS
      can open them read-only at minimum

## 5. Machine-specific notes

### HP ProBook 640 G5

- Boot menu: `Esc` at power-on, then `F9`. BIOS setup is `F10` if ever needed.
- Planned as Linux-only (erase disk) once the live test passes. The Windows
  activation key lives in the firmware, so Windows could be reinstalled later
  if ever needed — but back up files first regardless.
- Watch for: Wi-Fi card detection, fingerprint reader (may not work — record
  it, it is not a blocker), and the pointing stick if fitted.

### Nimo N153

- Boot-menu key is not documented here yet — try `F12`, `F11`, `F7`, `Esc`,
  and record which one worked in the results table.
- AMD Ryzen 5 6600H with Radeon 660M graphics: the open Mesa drivers should
  handle the desktop, video playback, and light gaming with no extra driver
  install. Record any screen tearing, flicker, or suspend problems — those
  are the things to watch on AMD laptops.
- Watch for: Wi-Fi card detection (the most common laptop Linux problem),
  fan noise/heat at idle, and battery life versus Windows.

## Results

Copy this table for each test run. "Pass / Fail / Notes" per section is
enough; detail matters most for failures.

| Item | HP ProBook 640 G5 | Nimo N153 |
| --- | --- | --- |
| Date | | |
| Release / ISO tag | | |
| USB tool (Rufus/Ventoy/Etcher) | | |
| Boot menu key | | |
| Secure Boot on? | | |
| Live boot | | |
| Wi-Fi | | |
| Sound / headphones | | |
| Touchpad / keyboard | | |
| Suspend / resume | | |
| Welcome app | | |
| Calamares install (erase / alongside) | | |
| First boot + updates | | |
| Drivers needed | | |
| Dual-boot (Windows entry works) | | |
| Battery life impression | | |
| Problems found | | |

## Reporting a problem

Include: machine model, release tag, live or installed, what you did, what
you expected, what happened instead, and a photo of any error screen. "Wi-Fi
missing on the Nimo, live session, no networks listed" is a report someone
can act on; "doesn't work" is not.
