#!/usr/bin/env python3
"""Automated tests for N3xOS Welcome & Setup Center and layout switcher."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

APP_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(APP_DIR))

from PyQt6.QtWidgets import QApplication  # noqa: E402
import n3xos_welcome as nw  # noqa: E402


class TestN3xOSWelcome(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.old_cfg = os.environ.get("N3XOS_CONFIG_DIR")
        self.old_live = os.environ.get("N3XOS_FORCE_LIVE")
        os.environ["N3XOS_CONFIG_DIR"] = self.tmp.name

    def tearDown(self) -> None:
        if self.old_cfg is None:
            os.environ.pop("N3XOS_CONFIG_DIR", None)
        else:
            os.environ["N3XOS_CONFIG_DIR"] = self.old_cfg
        if self.old_live is None:
            os.environ.pop("N3XOS_FORCE_LIVE", None)
        else:
            os.environ["N3XOS_FORCE_LIVE"] = self.old_live
        self.tmp.cleanup()

    def test_config_persistence_and_autostart(self) -> None:
        self.assertTrue(nw.load_welcome_config()["show_on_startup"])
        nw.save_welcome_config({"show_on_startup": False})
        self.assertFalse(nw.load_welcome_config()["show_on_startup"])

        proc = subprocess.run(
            [sys.executable, str(APP_DIR / "n3xos_welcome.py"), "--autostart"],
            env={**os.environ, "N3XOS_CONFIG_DIR": self.tmp.name, "QT_QPA_PLATFORM": "offscreen"},
            capture_output=True,
            text=True,
            timeout=10,
        )
        self.assertEqual(proc.returncode, 0)

    def test_window_pages_and_live_mode(self) -> None:
        os.environ["N3XOS_FORCE_LIVE"] = "1"
        win = nw.N3xOSWelcomeWindow()
        self.assertEqual(win.stack.count(), 7)
        for idx in range(win.stack.count()):
            win._switch_page(idx)
            self.assertEqual(win.stack.currentIndex(), idx)
            self.assertTrue(win.nav_buttons[idx].isChecked())
        win.startup_chk.setChecked(False)
        self.assertFalse(nw.load_welcome_config()["show_on_startup"])
        win.close()


    def test_language_persistence_and_translation(self) -> None:
        # Backward compatible: an old config with only show_on_startup loads.
        cfg_path = Path(self.tmp.name) / "welcome.json"
        cfg_path.write_text(json.dumps({"show_on_startup": False}))
        cfg = nw.load_welcome_config()
        self.assertFalse(cfg["show_on_startup"])
        self.assertIn(cfg["language"], ("en", "es"))
        # Saving one preference must not wipe the others.
        nw.save_welcome_config({"language": "es"})
        cfg = nw.load_welcome_config()
        self.assertEqual(cfg["language"], "es")
        self.assertFalse(cfg["show_on_startup"])
        nw.save_welcome_config({"show_on_startup": True})
        self.assertEqual(nw.load_welcome_config()["language"], "es")
        # Invalid language falls back to a supported one.
        cfg_path.write_text(json.dumps({"language": "fr"}))
        self.assertIn(nw.load_welcome_config()["language"], ("en", "es"))
        # Locale detection + string lookup.
        self.assertEqual(nw.detect_default_language({"LANG": "es_ES.UTF-8"}), "es")
        self.assertEqual(nw.detect_default_language({"LC_ALL": "en_US.UTF-8", "LANG": "es_ES.UTF-8"}), "en")
        self.assertEqual(nw.detect_default_language({}), "en")
        self.assertEqual(nw.translate_text("Look & Feel", "es"), "Apariencia")
        self.assertEqual(nw.translate_text("Look & Feel", "en"), "Look & Feel")
        self.assertEqual(nw.translate_text("Bottles  (Gaming)", "es"), "Bottles  (Juegos)")
        self.assertEqual(nw.translate_text("unlisted string", "es"), "unlisted string")

    def test_spanish_window_toggle_preserves_startup(self) -> None:
        nw.save_welcome_config({"show_on_startup": False, "language": "es"})
        win = nw.N3xOSWelcomeWindow()
        self.assertEqual(win.stack.count(), 7)
        self.assertEqual(win.nav_buttons[1].text(), "Apariencia")
        self.assertFalse(win.startup_chk.isChecked())
        win.language_combo.setCurrentIndex(win.language_combo.findData("en"))
        self.assertEqual(win.nav_buttons[1].text(), "Look & Feel")
        self.assertFalse(win.startup_chk.isChecked())
        self.assertFalse(nw.load_welcome_config()["show_on_startup"])
        self.assertEqual(nw.load_welcome_config()["language"], "en")
        win.close()

    def test_accessibility_and_safe_update_helpers(self) -> None:
        commands = nw.font_preset_commands("large")
        self.assertTrue(all(cmd[0] == "kwriteconfig6" for cmd in commands))
        font_cmd = next(cmd for cmd in commands if cmd[-2] == "font")
        self.assertIn(",12,", font_cmd[-1])
        normal = nw.font_preset_commands("normal")
        self.assertIn(",10,", next(cmd for cmd in normal if cmd[-2] == "font")[-1])
        self.assertTrue(nw.parse_systemctl_is_enabled("enabled\n"))
        self.assertFalse(nw.parse_systemctl_is_enabled("disabled\n"))
        self.assertIsNone(nw.parse_systemctl_is_enabled(""))
        self.assertEqual(
            nw.auto_updates_pkexec_args(True),
            ["pkexec", "systemctl", "enable", "--now", "apt-daily.timer", "apt-daily-upgrade.timer"],
        )
        self.assertIn("disable", nw.auto_updates_pkexec_args(False))
        app_ids = [app["id"] for app in nw.CURATED_APPS]
        self.assertIn("net.davidotek.pupgui2", app_ids)

    def test_parse_lsblk_windows_partitions(self) -> None:
        payload = json.dumps({"blockdevices": [
            {"name": "sda", "path": "/dev/sda", "fstype": None, "children": [
                {"name": "sda1", "path": "/dev/sda1", "size": "512M", "label": "EFI", "fstype": "vfat", "mountpoint": "/boot/efi"},
                {"name": "sda2", "path": "/dev/sda2", "size": "200G", "label": "Windows", "fstype": "ntfs", "mountpoint": None},
                {"name": "sda3", "path": "/dev/sda3", "size": "100G", "label": None, "fstype": "ext4", "mountpoint": "/"},
            ]},
            {"name": "sdb1", "path": "/dev/sdb1", "size": "50G", "label": "Data", "fstype": "ntfs3", "mountpoints": ["/media/user/Data", None]},
        ]})
        parts = nw.parse_lsblk_windows_partitions(payload)
        self.assertEqual([p["path"] for p in parts], ["/dev/sda2", "/dev/sdb1"])
        self.assertEqual(parts[0]["label"], "Windows")
        self.assertIsNone(parts[0]["mountpoint"])
        self.assertEqual(parts[1]["mountpoint"], "/media/user/Data")
        self.assertEqual(nw.parse_lsblk_windows_partitions("not json"), [])

    def _fake_windows_tree(self, root: Path) -> Path:
        user = root / "Users" / "Juan"
        (user / "Documents" / "sub").mkdir(parents=True)
        (user / "Documents" / "report.docx").write_text("win report")
        (user / "Documents" / "sub" / "notes.txt").write_text("notes")
        (user / "Pictures").mkdir(parents=True)
        (user / "Pictures" / "photo.jpg").write_bytes(b"jpg")
        for system_user in ("Public", "Default", "Default User"):
            (root / "Users" / system_user / "Documents").mkdir(parents=True)
        chrome = user / "AppData/Local/Google/Chrome/User Data/Default"
        chrome.mkdir(parents=True)
        (chrome / "Bookmarks").write_text("{}")
        edge = user / "AppData/Local/Microsoft/Edge/User Data/Profile 1"
        edge.mkdir(parents=True)
        (edge / "Bookmarks").write_text("{}")
        firefox = user / "AppData/Roaming/Mozilla/Firefox/Profiles/abc.default"
        firefox.mkdir(parents=True)
        (firefox / "places.sqlite").write_bytes(b"sqlite")
        (firefox / "bookmarks.html").write_text("<html></html>")
        return user

    def test_migration_helpers_and_copy(self) -> None:
        import threading

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "win"
            home = Path(tmp) / "home"
            user = self._fake_windows_tree(root)
            (home / "Documents").mkdir(parents=True)
            (home / "Documents" / "report.docx").write_text("existing")

            users = nw.find_windows_user_dirs(root)
            self.assertEqual([u.name for u in users], ["Juan"])

            plan = nw.plan_migration_copies(user, home)
            dsts = {str(dst.relative_to(home)) for _src, dst in plan}
            self.assertIn("Documents/report (from Windows).docx", dsts)
            self.assertIn("Documents/sub/notes.txt", dsts)
            self.assertIn("Pictures/photo.jpg", dsts)

            bookmarks = nw.find_bookmark_files(user)
            self.assertEqual(len(bookmarks), 4)
            bookmark_plan = nw.plan_bookmark_copies(user, home)
            for _src, dst in bookmark_plan:
                self.assertEqual(dst.parent, home / "Documents" / "N3xOS-Imported-Bookmarks")

            result = nw.execute_copy_plan(plan + bookmark_plan, threading.Event())
            self.assertFalse(result["cancelled"])
            self.assertEqual(result["copied"], len(plan) + len(bookmark_plan))
            self.assertEqual((home / "Documents" / "report.docx").read_text(), "existing")
            self.assertEqual(
                (home / "Documents" / "report (from Windows).docx").read_text(), "win report"
            )

            cancel = threading.Event()
            cancel.set()
            cancelled = nw.execute_copy_plan(plan, cancel)
            self.assertTrue(cancelled["cancelled"])
            self.assertEqual(cancelled["copied"], 0)

    def test_layout_switcher_status_and_state(self) -> None:
        switcher = Path("/usr/local/bin/n3xos-layout-switcher")
        if not switcher.exists():
            switcher = APP_DIR.parent.parent / "config" / "plasma" / "scripts" / "n3xos-layout-switcher"
        with tempfile.TemporaryDirectory() as home_tmp:
            env = {
                **os.environ,
                "HOME": home_tmp,
                "DISPLAY": "",
                "WAYLAND_DISPLAY": "",
            }
            p1 = subprocess.run([sys.executable, str(switcher), "--taskbar", "left", "--theme", "dark", "--accent", "#0EA5E9"], env=env, capture_output=True, text=True, timeout=10)
            self.assertEqual(p1.returncode, 0, p1.stderr)
            p2 = subprocess.run([sys.executable, str(switcher), "--status"], env=env, capture_output=True, text=True, timeout=10)
            self.assertEqual(p2.returncode, 0, p2.stderr)
            state = json.loads(p2.stdout)
            self.assertEqual(state["taskbar"], "left")
            self.assertEqual(state["theme"], "dark")
            self.assertEqual(state["accent"], "#0EA5E9")


if __name__ == "__main__":
    unittest.main(verbosity=2)
