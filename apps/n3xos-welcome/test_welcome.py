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
        self.assertEqual(win.stack.count(), 6)
        for idx in range(win.stack.count()):
            win._switch_page(idx)
            self.assertEqual(win.stack.currentIndex(), idx)
            self.assertTrue(win.nav_buttons[idx].isChecked())
        win.startup_chk.setChecked(False)
        self.assertFalse(nw.load_welcome_config()["show_on_startup"])
        win.close()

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
