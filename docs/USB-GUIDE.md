# Put N3xOS on a USB Drive — Beginner Guide

This guide takes you from downloading N3xOS to booting it on your computer.
No experience needed. Take it one step at a time.

**You need:**

- A USB drive of **8 GB or bigger**. Everything on it will be erased, so copy
  anything you want to keep somewhere else first.
- About 4 GB of free space on your computer for the download.
- **Secure Boot can stay ON.** N3xOS boots through the Microsoft-signed shim,
  so you do not need to change that setting. Leave it alone.

> **Trying is safe.** Booting the USB starts a "live" desktop that runs from
> the USB and does not touch your hard drive. Nothing is installed unless you
> open the installer and tell it to install.

## Step 1 — Download the parts

The N3xOS ISO file is about 3.7 GB — too big for one GitHub download — so it
comes in parts.

1. Open the project's **Releases** page on GitHub and pick the newest release.
2. Download **all** of these into the same folder (your Downloads folder is fine):
   - `n3xos-1.0-amd64.iso.part-aa`
   - `n3xos-1.0-amd64.iso.part-ab` (and any more parts, if listed)
   - `SHA256SUMS`

Wait for every part to finish downloading before continuing. A half-finished
part is the most common cause of a broken USB.

## Step 2 — Join the parts into one ISO

### On Windows

1. Open the folder with the parts.
2. Click in the folder's address bar, type `cmd`, and press Enter. A black
   Command Prompt window opens in that folder.
3. Type this exactly, then press Enter (if there are more parts, add each one
   in order, joined with `+`):

   ```bat
   copy /b n3xos-1.0-amd64.iso.part-aa+n3xos-1.0-amd64.iso.part-ab n3xos-1.0-amd64.iso
   ```

4. When it finishes, you will have a new file: `n3xos-1.0-amd64.iso`.

### On Linux or macOS

Open a terminal in the download folder and run:

```bash
cat n3xos-1.0-amd64.iso.part-* > n3xos-1.0-amd64.iso
```

## Step 3 — Check the download is not damaged

This takes a minute and saves hours. Do not skip it.

- **Windows:** in the same Command Prompt, run
  `certutil -hashfile n3xos-1.0-amd64.iso SHA256`.
  Open `SHA256SUMS` in Notepad and compare: the long code from the command
  must match the code on the `n3xos-1.0-amd64.iso` line exactly.
- **Linux:** run `sha256sum -c SHA256SUMS`. Every line must say `OK`.
- **macOS:** run `shasum -a 256 -c SHA256SUMS`. Every line must say `OK`.

If anything does not match, delete that part, download it again, and repeat
Steps 2–3. Do not put a mismatched ISO on a USB — it will fail in confusing ways.

## Step 4 — Write the ISO to the USB

Pick **one** of these three tools. Rufus is the usual choice on Windows.

### Option A — Rufus (Windows)

1. Download Rufus from [rufus.ie](https://rufus.ie) and open it. It does not
   need installing.
2. Plug in your USB drive. In Rufus, check **Device** shows your USB drive —
   not some other drive. Everything on the selected drive will be erased.
3. Click **SELECT** and choose `n3xos-1.0-amd64.iso`.
4. Leave the other settings as they are.
5. Click **START**. If Rufus asks which mode to write in, choose
   **DD Image mode** — this copies N3xOS exactly as built.
6. Confirm the erase warning and wait for the green **READY** bar. This can
   take several minutes.
7. Close Rufus and eject the USB drive safely.

### Option B — Ventoy (Windows or Linux)

Ventoy turns the USB into a boot menu you can copy ISO files onto. Handy if
you want to keep several systems on one drive.

1. Download Ventoy from [ventoy.net](https://www.ventoy.net) and open it.
2. Select your USB drive and click **Install**. Everything on it is erased.
   Leave the Secure Boot support option **checked** if it is shown.
3. When it finishes, the USB appears as a normal drive. Copy
   `n3xos-1.0-amd64.iso` onto it like any other file.
4. Eject the USB drive safely.

### Option C — balenaEtcher (Windows, macOS, or Linux)

1. Download balenaEtcher from [etcher.balena.io](https://etcher.balena.io)
   and open it.
2. Click **Flash from file** and choose `n3xos-1.0-amd64.iso`.
3. Click **Select target** and choose your USB drive. Everything on it will
   be erased.
4. Click **Flash!** and wait until it says the flash is complete. Etcher
   verifies the write for you.
5. Eject the USB drive safely.

## Step 5 — Boot from the USB

1. Plug the USB into the computer you want to try N3xOS on. Plug in the
   charger too.
2. Turn the computer on and immediately tap the **boot menu key** over and
   over until a menu appears. The key depends on the brand:
   - **HP:** `Esc`, then `F9` (or tap `F9` directly)
   - **Many others:** `F12`, `F8`, `F11`, or `Esc`
   - If none work, check the manual or the maker's support page for
     "boot menu key" plus your model name.
3. In the menu, choose your USB drive. If it is listed twice, pick the entry
   that starts with **UEFI**.
4. With Ventoy, you get one more menu: pick `n3xos-1.0-amd64.iso`.
5. Choose **Try N3xOS** (the live session) and give it a minute to load.

You should land on the N3xOS desktop. Look around, connect to Wi-Fi, open a
few apps. Nothing on your hard drive has changed.

## Step 6 — Install (only when you are ready)

1. Back up anything important on the computer first. Installing can erase a
   disk, and backups are the only undo.
2. From the live desktop, open the **Install N3xOS** installer (Calamares).
3. Follow the screens: language, keyboard, Wi-Fi, then the disk choice.
   - **Erase disk** replaces everything with N3xOS. Only pick this if you are
     sure — for example on a spare laptop.
   - **Install alongside** keeps Windows and adds N3xOS next to it
     (dual-boot). The installer detects Windows automatically.
4. Set your name, username, and password. Remember the password — you will
   need it to log in and to approve system changes.
5. Let it finish, restart when asked, and remove the USB when told to.
6. On first login, the **N3xOS Welcome** app opens and walks you through
   drivers, apps, and backups.

## If something goes wrong

- **The USB does not appear in the boot menu.** Try a different USB port
  (a direct port, not a hub), rewrite the USB, or try a different USB drive.
  Old or bargain drives fail often.
- **"Secure Boot violation" or the USB is refused.** Re-download and verify
  the checksum (Step 3), then rewrite the USB. Do not turn Secure Boot off
  as a first resort — N3xOS is built to boot with it on. If you used Ventoy,
  make sure its Secure Boot support was enabled when you installed Ventoy.
- **Black screen after choosing the USB.** Wait two full minutes first — the
  first boot is slow. If it stays black, rewrite the USB (Rufus DD mode or
  Etcher) and try again.
- **Wi-Fi is missing in the live session.** Plug in an Ethernet cable if you
  can, finish the install, and open N3xOS Welcome — it offers driver installs.
  Note your laptop model and Wi-Fi card if you report the problem.
- **Windows disappeared from the boot menu after a dual-boot install.** Do
  not reinstall anything. Boot N3xOS, open a terminal only if you are
  comfortable, or report it — Windows is almost certainly still on the disk,
  just missing from the menu.
