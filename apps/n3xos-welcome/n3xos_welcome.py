#!/usr/bin/env python3
"""N3xOS Welcome & Setup Center (PyQt6)."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import threading
from pathlib import Path

from PyQt6.QtCore import QObject, QProcess, Qt, QThread, pyqtSignal
from PyQt6.QtGui import QIcon, QPixmap
from PyQt6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

APP_TITLE = "N3xOS Welcome"

CURATED_APPS = [
    {
        "id": "com.usebottles.bottles",
        "name": "Bottles",
        "category": "Windows Apps",
        "summary": "Easily run Windows .exe installers and games in isolated sandboxes.",
    },
    {
        "id": "org.onlyoffice.desktopeditors",
        "name": "ONLYOFFICE Desktop",
        "category": "Productivity",
        "summary": "High-compatibility alternative to Microsoft Word, Excel, and PowerPoint.",
    },
    {
        "id": "com.brave.Browser",
        "name": "Brave Browser",
        "category": "Internet",
        "summary": "Fast, privacy-focused Chromium web browser with built-in ad blocking.",
    },
    {
        "id": "com.discordapp.Discord",
        "name": "Discord",
        "category": "Communication",
        "summary": "Voice, video, and text chat for communities and gaming.",
    },
    {
        "id": "com.spotify.Client",
        "name": "Spotify",
        "category": "Media",
        "summary": "Stream music and podcasts directly from your desktop.",
    },
    {
        "id": "com.obsproject.Studio",
        "name": "OBS Studio",
        "category": "Creation",
        "summary": "Screen recording and live streaming studio.",
    },
    {
        "id": "org.gimp.GIMP",
        "name": "GIMP",
        "category": "Creation",
        "summary": "Powerful image editing and retouching suite.",
    },
    {
        "id": "com.visualstudio.code",
        "name": "Visual Studio Code",
        "category": "Development",
        "summary": "Popular code editor with extensions and debugging support.",
    },
]

ACCENT_COLORS = [
    ("Fluent Blue", "#0078D4"),
    ("Horizon Cyan", "#0EA5E9"),
    ("Indigo", "#6366F1"),
    ("Emerald", "#10B981"),
    ("Rose", "#EC4899"),
]

WINDOWS_MAPPING = [
    ("File Explorer", "Dolphin File Manager", "Double-click navigation, previews, tabs"),
    ("Start Menu & Search", "N3xOS Start / KRunner", "Press Win key or Win+R to search"),
    ("Microsoft Store", "Discover App Center", "One-click Flathub & system apps"),
    ("Settings", "System Settings", "Display, Wi-Fi, Bluetooth, printers (Win+I)"),
    ("Task Manager", "System Monitor", "Press Ctrl+Shift+Esc anytime"),
    ("Snipping Tool", "Spectacle", "Press Win+Shift+S for region capture"),
    ("Microsoft Office", "LibreOffice / ONLYOFFICE", "Opens .docx, .xlsx, .pptx files"),
    ("Windows .exe Apps", "Bottles & Wine", "Run compatible Windows apps & installers"),
]

SHORTCUTS = [
    ("Win", "Open Start Menu"),
    ("Win + E", "Open File Manager (Dolphin)"),
    ("Win + L", "Lock Screen"),
    ("Win + D", "Show / Peek Desktop"),
    ("Win + R", "Run / Quick Search (KRunner)"),
    ("Win + I", "Open System Settings"),
    ("Win + V", "Clipboard History"),
    ("Win + Shift + S", "Capture Screen Region"),
    ("Ctrl + Shift + Esc", "Open System Monitor (Task Manager)"),
    ("Win + Tab", "Window & Desktop Overview"),
]


def get_config_dir() -> Path:
    override = os.environ.get("N3XOS_CONFIG_DIR")
    if override:
        return Path(override)
    return Path.home() / ".config" / "n3xos"


def get_welcome_config_path() -> Path:
    return get_config_dir() / "welcome.json"


def load_welcome_config() -> dict[str, bool]:
    cfg = {"show_on_startup": True}
    path = get_welcome_config_path()
    if path.exists():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data, dict) and isinstance(data.get("show_on_startup"), bool):
                cfg["show_on_startup"] = data["show_on_startup"]
        except Exception:
            pass
    return cfg


def save_welcome_config(cfg: dict[str, bool]) -> None:
    path = get_welcome_config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")


def is_live_session() -> bool:
    if os.environ.get("N3XOS_FORCE_LIVE") == "1":
        return True
    if os.environ.get("N3XOS_FORCE_LIVE") == "0":
        return False
    return (
        Path("/cdrom/casper").exists()
        or Path("/run/casper").exists()
        or Path("/rofs").exists()
    )


def find_logo_path() -> Path | None:
    candidates = [
        Path("/usr/share/pixmaps/n3xos-logo-128.png"),
        Path("/usr/share/pixmaps/n3xos-logo.svg"),
        Path(__file__).resolve().parent.parent.parent / "assets" / "generated" / "n3xos-logo-128.png",
    ]
    for path in candidates:
        if path.exists():
            return path
    return None


def find_layout_switcher() -> str:
    system_path = Path("/usr/local/bin/n3xos-layout-switcher")
    if system_path.exists():
        return str(system_path)
    repo_path = (
        Path(__file__).resolve().parent.parent.parent
        / "config"
        / "plasma"
        / "scripts"
        / "n3xos-layout-switcher"
    )
    if repo_path.exists():
        return str(repo_path)
    return shutil.which("n3xos-layout-switcher") or "n3xos-layout-switcher"


def read_system_info() -> dict[str, str]:
    info = {
        "os": "N3xOS 1.0 (Horizon)",
        "cpu": "x86_64 Processor",
        "ram": "Unknown",
        "gpu": "Integrated / Standard Graphics",
        "session": os.environ.get("XDG_SESSION_TYPE", "wayland").capitalize(),
    }

    os_release = Path("/etc/os-release")
    if os_release.exists():
        for line in os_release.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.startswith("PRETTY_NAME="):
                info["os"] = line.split("=", 1)[1].strip().strip('"')
                break

    cpuinfo = Path("/proc/cpuinfo")
    if cpuinfo.exists():
        for line in cpuinfo.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.startswith("model name"):
                info["cpu"] = line.split(":", 1)[1].strip()
                break

    meminfo = Path("/proc/meminfo")
    if meminfo.exists():
        for line in meminfo.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.startswith("MemTotal:"):
                kb = int(line.split()[1])
                gb = kb / (1024 * 1024)
                info["ram"] = f"{gb:.1f} GB"
                break

    lspci = shutil.which("lspci")
    if lspci:
        try:
            proc = subprocess.run([lspci], capture_output=True, text=True, timeout=3)
            gpus = []
            for line in proc.stdout.splitlines():
                if any(k in line for k in ("VGA compatible controller", "3D controller", "Display controller")):
                    gpus.append(line.split(": ", 1)[-1].strip())
            if gpus:
                info["gpu"] = " / ".join(gpus)
        except Exception:
            pass

    return info


def get_installed_flatpaks() -> set[str]:
    flatpak = shutil.which("flatpak")
    if not flatpak:
        return set()
    try:
        proc = subprocess.run(
            [flatpak, "list", "--app", "--columns=application"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        if proc.returncode == 0:
            return {line.strip() for line in proc.stdout.splitlines() if line.strip()}
    except Exception:
        pass
    return set()


def get_firewall_summary() -> str:
    systemctl = shutil.which("systemctl")
    if systemctl:
        try:
            proc = subprocess.run(
                [systemctl, "is-enabled", "ufw"],
                capture_output=True,
                text=True,
                timeout=3,
            )
            state = proc.stdout.strip()
            if state == "enabled":
                return "UFW Firewall service is enabled (safe incoming-deny profile)."
            if state:
                return f"UFW Firewall service status: {state}"
        except Exception:
            pass
    return "UFW Firewall can be configured graphically in System Settings."


def detect_dark_scheme() -> bool:
    for candidate in (
        Path.home() / ".config" / "kdeglobals",
        Path("/etc/xdg/kdeglobals"),
    ):
        try:
            for line in candidate.read_text(encoding="utf-8", errors="replace").splitlines():
                if line.startswith("ColorScheme="):
                    return "dark" in line.split("=", 1)[1].strip().lower()
        except OSError:
            continue
    return False


# --- Windows migration helpers (pure / testable, no Qt, no real NTFS) ---

MIGRATION_FOLDERS = ["Documents", "Pictures", "Desktop", "Music", "Videos"]
_WINDOWS_SYSTEM_USERS = {"default", "default user", "public", "all users", "defaultuser0"}


def parse_lsblk_windows_partitions(json_text: str) -> list[dict]:
    """Extract NTFS partitions from `lsblk -J` output (nested children ok)."""
    try:
        data = json.loads(json_text)
    except (ValueError, TypeError):
        return []
    found: list[dict] = []

    def walk(devices) -> None:
        for dev in devices or []:
            if not isinstance(dev, dict):
                continue
            fstype = str(dev.get("fstype") or "").lower()
            if fstype in ("ntfs", "ntfs3"):
                mount = dev.get("mountpoint")
                if not mount:
                    mounts = dev.get("mountpoints") or []
                    mount = next((m for m in mounts if m), None)
                found.append({
                    "name": dev.get("name") or "",
                    "path": dev.get("path") or (f"/dev/{dev.get('name')}" if dev.get("name") else ""),
                    "size": dev.get("size") or "",
                    "label": dev.get("label") or "",
                    "fstype": fstype,
                    "mountpoint": mount,
                })
            walk(dev.get("children"))

    walk(data.get("blockdevices") if isinstance(data, dict) else [])
    return found


def find_windows_user_dirs(mount_root: Path) -> list[Path]:
    """User profile dirs under <mount>/Users, excluding system profiles."""
    users_root = None
    for name in ("Users", "users"):
        candidate = Path(mount_root) / name
        if candidate.is_dir():
            users_root = candidate
            break
    if users_root is None:
        return []
    result = []
    for entry in sorted(users_root.iterdir(), key=lambda e: e.name.lower()):
        if not entry.is_dir() or entry.is_symlink():
            continue
        if entry.name.lower() in _WINDOWS_SYSTEM_USERS:
            continue
        result.append(entry)
    return result


def unique_destination(dest: Path, planned: set[Path] | None = None) -> Path:
    """Never-overwrite destination: suffix ' (from Windows)', then numbered."""
    planned = planned if planned is not None else set()
    if not dest.exists() and dest not in planned:
        return dest
    candidate = dest.with_name(f"{dest.stem} (from Windows){dest.suffix}")
    counter = 2
    while candidate.exists() or candidate in planned:
        candidate = dest.with_name(f"{dest.stem} (from Windows {counter}){dest.suffix}")
        counter += 1
    return candidate


def plan_migration_copies(
    user_dir: Path,
    dest_home: Path,
    folders: list[str] | None = None,
) -> list[tuple[Path, Path]]:
    """Plan (src, dst) file copies; conflicts get a suffix, nothing overwritten."""
    plan: list[tuple[Path, Path]] = []
    planned: set[Path] = set()
    for folder in folders or MIGRATION_FOLDERS:
        src_root = Path(user_dir) / folder
        if not src_root.is_dir():
            continue
        for src in sorted(src_root.rglob("*")):
            if src.is_symlink() or not src.is_file():
                continue
            rel = src.relative_to(src_root)
            dst = unique_destination(Path(dest_home) / folder / rel, planned)
            planned.add(dst)
            plan.append((src, dst))
    return plan


def find_bookmark_files(user_dir: Path) -> list[tuple[str, Path]]:
    """(browser, path) for Chrome/Edge Bookmarks and Firefox places/bookmarks."""
    user_dir = Path(user_dir)
    found: list[tuple[str, Path]] = []
    chromium = [
        ("Chrome", user_dir / "AppData/Local/Google/Chrome/User Data"),
        ("Edge", user_dir / "AppData/Local/Microsoft/Edge/User Data"),
    ]
    for browser, root in chromium:
        if not root.is_dir():
            continue
        for profile in sorted(root.iterdir(), key=lambda e: e.name.lower()):
            bookmarks = profile / "Bookmarks"
            if profile.is_dir() and bookmarks.is_file():
                found.append((f"{browser}-{profile.name}", bookmarks))
    profiles = user_dir / "AppData/Roaming/Mozilla/Firefox/Profiles"
    if profiles.is_dir():
        for profile in sorted(profiles.iterdir(), key=lambda e: e.name.lower()):
            if not profile.is_dir():
                continue
            for name in ("places.sqlite", "bookmarks.html"):
                candidate = profile / name
                if candidate.is_file():
                    found.append((f"Firefox-{profile.name}", candidate))
    return found


def plan_bookmark_copies(user_dir: Path, dest_home: Path) -> list[tuple[Path, Path]]:
    """Bookmarks land in ~/Documents/N3xOS-Imported-Bookmarks (profiles untouched)."""
    dest_dir = Path(dest_home) / "Documents" / "N3xOS-Imported-Bookmarks"
    plan: list[tuple[Path, Path]] = []
    planned: set[Path] = set()
    for browser, src in find_bookmark_files(user_dir):
        safe = "".join(c if c.isalnum() or c in "-_" else "-" for c in browser)
        dst = unique_destination(dest_dir / f"{safe}-{src.name}", planned)
        planned.add(dst)
        plan.append((src, dst))
    return plan


def execute_copy_plan(plan, cancel_event=None, progress=None) -> dict:
    """Copy a plan, checking cancel between files; never overwrites."""
    copied = 0
    errors: list[str] = []
    total = len(plan)
    for index, (src, dst) in enumerate(plan):
        if cancel_event is not None and cancel_event.is_set():
            return {"copied": copied, "total": total, "errors": errors, "cancelled": True}
        try:
            final_dst = unique_destination(dst) if dst.exists() else dst
            final_dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, final_dst)
            copied += 1
        except OSError as exc:
            errors.append(f"{src}: {exc}")
        if progress is not None:
            progress(index + 1, total, str(src))
    return {"copied": copied, "total": total, "errors": errors, "cancelled": False}


class MigrationWorker(QObject):
    """Runs execute_copy_plan off the UI thread; cancel via shared Event."""

    log = pyqtSignal(str)
    progress = pyqtSignal(int, int)
    finished = pyqtSignal(object)

    def __init__(self, plan, cancel_event) -> None:
        super().__init__()
        self._plan = plan
        self._cancel = cancel_event

    def run(self) -> None:
        def _progress(done, total, src):
            self.progress.emit(done, total)
            if done == total or done % 25 == 0:
                self.log.emit(f"Copied {done}/{total} files...")

        result = execute_copy_plan(self._plan, self._cancel, _progress)
        self.finished.emit(result)


class FlatpakStatusWorker(QObject):
    """Runs `flatpak list` off the UI thread; result arrives via signal."""

    finished = pyqtSignal(object)

    def run(self) -> None:
        self.finished.emit(get_installed_flatpaks())


def build_stylesheet(dark: bool | None = None) -> str:
    if dark is None:
        dark = detect_dark_scheme()
    sheet = """
    QMainWindow {
        background-color: #F3F6FA;
    }
    QWidget#Sidebar {
        background-color: #0F172A;
        border-right: 1px solid #1E293B;
    }
    QLabel#SidebarTitle {
        color: #FFFFFF;
        font-size: 18px;
        font-weight: 700;
    }
    QLabel#SidebarSub {
        color: #94A3B8;
        font-size: 12px;
    }
    QPushButton#NavBtn {
        background-color: transparent;
        color: #CBD5E1;
        border: none;
        border-radius: 8px;
        padding: 11px 14px;
        text-align: left;
        font-size: 14px;
        font-weight: 500;
    }
    QPushButton#NavBtn:hover {
        background-color: #1E293B;
        color: #FFFFFF;
    }
    QPushButton#NavBtn:checked {
        background-color: #0078D4;
        color: #FFFFFF;
        font-weight: 600;
    }
    QFrame#Card {
        background-color: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 12px;
    }
    QFrame#HeroCard {
        background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #0078D4, stop:1 #4F46E5);
        border-radius: 14px;
        border: none;
    }
    QFrame#InstallCard {
        background-color: #EFF6FF;
        border: 1px solid #93C5FD;
        border-radius: 12px;
    }
    QLabel#PageTitle {
        color: #0F172A;
        font-size: 22px;
        font-weight: 700;
    }
    QLabel#PageLead {
        color: #475569;
        font-size: 13px;
    }
    QLabel#CardTitle {
        color: #0F172A;
        font-size: 15px;
        font-weight: 700;
    }
    QLabel#CardBody {
        color: #475569;
        font-size: 13px;
    }
    QPushButton#PrimaryBtn {
        background-color: #0078D4;
        color: #FFFFFF;
        border: none;
        border-radius: 8px;
        padding: 8px 16px;
        font-size: 13px;
        font-weight: 600;
    }
    QPushButton#PrimaryBtn:hover {
        background-color: #106EBE;
    }
    QPushButton#PrimaryBtn:disabled {
        background-color: #94A3B8;
    }
    QPushButton#SecondaryBtn {
        background-color: #F1F5F9;
        color: #0F172A;
        border: 1px solid #CBD5E1;
        border-radius: 8px;
        padding: 8px 14px;
        font-size: 13px;
        font-weight: 600;
    }
    QPushButton#SecondaryBtn:hover {
        background-color: #E2E8F0;
    }
    QWidget#FooterBar {
        background-color: #FFFFFF;
        border-top: 1px solid #E2E8F0;
    }
    QPlainTextEdit#LogBox {
        background-color: #0F172A;
        color: #E2E8F0;
        border-radius: 8px;
        padding: 8px;
        font-family: monospace;
        font-size: 12px;
    }
    """
    if not dark:
        return sheet
    # Dark variant: override the light surfaces/text, keep sidebar/accents.
    return sheet + """
    QMainWindow { background-color: #0B1220; }
    QFrame#Card { background-color: #16213A; border-color: #334155; }
    QFrame#InstallCard { background-color: #172554; border-color: #1D4ED8; }
    QLabel#PageTitle, QLabel#CardTitle { color: #F1F5F9; }
    QLabel#PageLead, QLabel#CardBody { color: #CBD5E1; }
    QPushButton#SecondaryBtn {
        background-color: #1E293B; color: #F1F5F9; border-color: #475569;
    }
    QPushButton#SecondaryBtn:hover { background-color: #334155; }
    QWidget#FooterBar { background-color: #16213A; border-top-color: #334155; }
    QCheckBox { color: #E2E8F0; }
    QTableWidget { background-color: #16213A; color: #E2E8F0; }
    """


class N3xOSWelcomeWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle(APP_TITLE)
        self.setMinimumSize(860, 560)
        self.resize(1060, 700)

        logo_path = find_logo_path()
        if logo_path:
            self.setWindowIcon(QIcon(str(logo_path)))

        self.sys_info = read_system_info()
        self.layout_switcher = find_layout_switcher()
        self.flatpak_proc: QProcess | None = None
        self.active_install_id: str | None = None
        self.app_buttons: dict[str, QPushButton] = {}
        self.installed_flatpaks: set[str] = set()
        self._flatpak_thread: QThread | None = None
        self._flatpak_worker: FlatpakStatusWorker | None = None
        self._migration_partitions: list[dict] = []
        self._migration_users: list[Path] = []
        self._migration_thread: QThread | None = None
        self._migration_worker: MigrationWorker | None = None
        self._migration_cancel = threading.Event()

        self.setStyleSheet(build_stylesheet())
        self._build_ui(logo_path)
        self._refresh_flatpak_buttons()

    def _build_ui(self, logo_path: Path | None) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        root_layout = QVBoxLayout(central)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        body_layout = QHBoxLayout()
        body_layout.setContentsMargins(0, 0, 0, 0)
        body_layout.setSpacing(0)

        # Sidebar
        sidebar = QWidget()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(230)
        side_layout = QVBoxLayout(sidebar)
        side_layout.setContentsMargins(16, 20, 16, 20)
        side_layout.setSpacing(8)

        brand_row = QHBoxLayout()
        brand_row.setSpacing(10)
        logo_lbl = QLabel()
        if logo_path:
            pix = QPixmap(str(logo_path)).scaled(42, 42, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            logo_lbl.setPixmap(pix)
        brand_row.addWidget(logo_lbl)

        title_col = QVBoxLayout()
        title_col.setSpacing(1)
        t_lbl = QLabel("N3xOS")
        t_lbl.setObjectName("SidebarTitle")
        s_lbl = QLabel("1.0 Horizon")
        s_lbl.setObjectName("SidebarSub")
        title_col.addWidget(t_lbl)
        title_col.addWidget(s_lbl)
        brand_row.addLayout(title_col)
        brand_row.addStretch()
        side_layout.addLayout(brand_row)
        side_layout.addSpacing(14)

        self.nav_group = QButtonGroup(self)
        self.nav_group.setExclusive(True)
        nav_items = [
            "Welcome",
            "Look & Feel",
            "App Center",
            "Drivers & Gaming",
            "Backups & Safety",
            "Move from Windows",
            "Windows Guide",
        ]
        self.nav_buttons: list[QPushButton] = []
        for idx, label in enumerate(nav_items):
            btn = QPushButton(label)
            btn.setObjectName("NavBtn")
            btn.setCheckable(True)
            btn.clicked.connect(lambda _checked, i=idx: self.stack.setCurrentIndex(i))
            self.nav_group.addButton(btn, idx)
            side_layout.addWidget(btn)
            self.nav_buttons.append(btn)

        side_layout.addStretch()
        base_note = QLabel("Ubuntu 26.04 LTS Base\nSupported until 2031")
        base_note.setObjectName("SidebarSub")
        side_layout.addWidget(base_note)

        body_layout.addWidget(sidebar)

        # Pages
        self.stack = QStackedWidget()
        self.stack.addWidget(self._wrap_scroll(self._build_welcome_page()))
        self.stack.addWidget(self._wrap_scroll(self._build_look_feel_page()))
        self.stack.addWidget(self._wrap_scroll(self._build_app_center_page()))
        self.stack.addWidget(self._wrap_scroll(self._build_gaming_page()))
        self.stack.addWidget(self._wrap_scroll(self._build_safety_page()))
        self.stack.addWidget(self._wrap_scroll(self._build_migration_page()))
        self.stack.addWidget(self._wrap_scroll(self._build_guide_page()))
        body_layout.addWidget(self.stack, 1)

        root_layout.addLayout(body_layout, 1)

        # Footer
        footer = QWidget()
        footer.setObjectName("FooterBar")
        footer_layout = QHBoxLayout(footer)
        footer_layout.setContentsMargins(20, 10, 20, 10)

        cfg = load_welcome_config()
        self.startup_chk = QCheckBox("Show N3xOS Welcome on startup")
        self.startup_chk.setChecked(cfg["show_on_startup"])
        self.startup_chk.toggled.connect(self._on_startup_toggled)
        footer_layout.addWidget(self.startup_chk)
        footer_layout.addStretch()

        close_btn = QPushButton("Close")
        close_btn.setObjectName("SecondaryBtn")
        close_btn.clicked.connect(self.close)
        footer_layout.addWidget(close_btn)

        root_layout.addWidget(footer)
        self.nav_buttons[0].setChecked(True)
        self.stack.setCurrentIndex(0)

    def _wrap_scroll(self, content: QWidget) -> QScrollArea:
        area = QScrollArea()
        area.setWidgetResizable(True)
        area.setFrameShape(QFrame.Shape.NoFrame)
        area.setWidget(content)
        return area

    def _make_card(self, title: str, body: str) -> tuple[QFrame, QVBoxLayout]:
        card = QFrame()
        card.setObjectName("Card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(8)
        t = QLabel(title)
        t.setObjectName("CardTitle")
        b = QLabel(body)
        b.setObjectName("CardBody")
        b.setWordWrap(True)
        layout.addWidget(t)
        layout.addWidget(b)
        return card, layout

    def _page_container(self, title: str, lead: str) -> tuple[QWidget, QVBoxLayout]:
        w = QWidget()
        layout = QVBoxLayout(w)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(16)
        t = QLabel(title)
        t.setObjectName("PageTitle")
        l = QLabel(lead)
        l.setObjectName("PageLead")
        l.setWordWrap(True)
        layout.addWidget(t)
        layout.addWidget(l)
        return w, layout

    def _build_welcome_page(self) -> QWidget:
        page, layout = self._page_container(
            "Welcome to N3xOS 1.0 (Horizon)",
            "Familiar like Windows. Fast, private, and reliable like Ubuntu LTS — with zero terminal required.",
        )

        hero = QFrame()
        hero.setObjectName("HeroCard")
        h_layout = QVBoxLayout(hero)
        h_layout.setContentsMargins(24, 22, 24, 22)
        h_layout.setSpacing(8)
        ht = QLabel("Your New PC Experience Is Ready")
        ht.setStyleSheet("color: #FFFFFF; font-size: 20px; font-weight: 700;")
        hb = QLabel(
            "Centered taskbar, double-click folders, Aero Snap tiling, Discover App Store, "
            "and Windows app & gaming compatibility are configured out of the box."
        )
        hb.setStyleSheet("color: #E0F2FE; font-size: 13px;")
        hb.setWordWrap(True)
        h_layout.addWidget(ht)
        h_layout.addWidget(hb)
        layout.addWidget(hero)

        if is_live_session():
            inst_card = QFrame()
            inst_card.setObjectName("InstallCard")
            ic_layout = QHBoxLayout(inst_card)
            ic_layout.setContentsMargins(18, 16, 18, 16)
            txt_col = QVBoxLayout()
            it = QLabel("Running in Live Try-Out Mode")
            it.setObjectName("CardTitle")
            ib = QLabel("Ready to keep N3xOS? Install it permanently or dual-boot alongside Windows.")
            ib.setObjectName("CardBody")
            ib.setWordWrap(True)
            txt_col.addWidget(it)
            txt_col.addWidget(ib)
            ic_layout.addLayout(txt_col, 1)
            inst_btn = QPushButton("Install N3xOS Now")
            inst_btn.setObjectName("PrimaryBtn")
            inst_btn.clicked.connect(lambda: self._launch_detached(["pkexec", "/usr/bin/calamares"], "Calamares Installer"))
            ic_layout.addWidget(inst_btn)
            layout.addWidget(inst_card)

        grid = QGridLayout()
        grid.setSpacing(12)

        c1, l1 = self._make_card("Customize Desktop", "Switch between Windows 11 centered or Windows 10 classic taskbar and Light/Dark themes.")
        b1 = QPushButton("Open Look & Feel")
        b1.setObjectName("SecondaryBtn")
        b1.clicked.connect(lambda: self._switch_page(1))
        l1.addWidget(b1)
        grid.addWidget(c1, 0, 0)

        c2, l2 = self._make_card("Install Popular Apps", "Add ONLYOFFICE, Bottles, Discord, Brave, Spotify, or VS Code in one click.")
        b2 = QPushButton("Open App Center")
        b2.setObjectName("SecondaryBtn")
        b2.clicked.connect(lambda: self._switch_page(2))
        l2.addWidget(b2)
        grid.addWidget(c2, 0, 1)

        c3, l3 = self._make_card("Windows Shortcuts & Tips", "See familiar keyboard shortcuts and where your favorite Windows tools live.")
        b3 = QPushButton("View Windows Guide")
        b3.setObjectName("SecondaryBtn")
        b3.clicked.connect(lambda: self._switch_page(6))
        l3.addWidget(b3)
        grid.addWidget(c3, 0, 2)

        layout.addLayout(grid)

        sys_card, sys_layout = self._make_card(
            "System Overview",
            (
                f"Operating System: {self.sys_info['os']}\n"
                f"Processor: {self.sys_info['cpu']}\n"
                f"Memory: {self.sys_info['ram']}   |   Display Session: {self.sys_info['session']}\n"
                f"Graphics: {self.sys_info['gpu']}"
            ),
        )
        layout.addWidget(sys_card)
        layout.addStretch()
        return page

    def _build_look_feel_page(self) -> QWidget:
        page, layout = self._page_container(
            "Look & Feel",
            "Personalize your taskbar, light/dark mode, accent color, and file-opening behavior live.",
        )

        self.look_status = QLabel("Ready — choose any option below to apply it immediately.")
        self.look_status.setObjectName("CardBody")

        c1, l1 = self._make_card("Taskbar Alignment", "Choose modern centered icons (Windows 11) or left-aligned Start button (Windows 10).")
        row1 = QHBoxLayout()
        b_center = QPushButton("Windows 11 Centered")
        b_center.setObjectName("PrimaryBtn")
        b_center.clicked.connect(lambda: self._run_switcher(["--taskbar", "centered"], "Switched to Windows 11 centered taskbar"))
        b_left = QPushButton("Windows 10 Classic Left")
        b_left.setObjectName("SecondaryBtn")
        b_left.clicked.connect(lambda: self._run_switcher(["--taskbar", "left"], "Switched to Windows 10 classic left taskbar"))
        row1.addWidget(b_center)
        row1.addWidget(b_left)
        row1.addStretch()
        l1.addLayout(row1)
        layout.addWidget(c1)

        c2, l2 = self._make_card("Theme & Wallpaper Mode", "N3xOS Horizon wallpaper automatically adapts between bright glass and midnight dark.")
        row2 = QHBoxLayout()
        b_light = QPushButton("Light Mode (Horizon Glass)")
        b_light.setObjectName("SecondaryBtn")
        b_light.clicked.connect(lambda: self._run_switcher(["--theme", "light"], "Applied Horizon Light color scheme"))
        b_dark = QPushButton("Dark Mode (Midnight Slate)")
        b_dark.setObjectName("SecondaryBtn")
        b_dark.clicked.connect(lambda: self._run_switcher(["--theme", "dark"], "Applied Horizon Dark color scheme"))
        row2.addWidget(b_light)
        row2.addWidget(b_dark)
        row2.addStretch()
        l2.addLayout(row2)
        layout.addWidget(c2)

        c3, l3 = self._make_card("Accent Color", "Highlight active buttons, borders, and selections with your preferred color.")
        row3 = QHBoxLayout()
        for cname, hex_code in ACCENT_COLORS:
            btn = QPushButton(cname)
            btn.setStyleSheet(
                f"background-color: {hex_code}; color: #FFFFFF; border: none; "
                "border-radius: 8px; padding: 8px 12px; font-weight: 600;"
            )
            btn.clicked.connect(lambda _chk, hx=hex_code, nm=cname: self._run_switcher(["--accent", hx], f"Applied {nm} accent color"))
            row3.addWidget(btn)
        row3.addStretch()
        l3.addLayout(row3)
        layout.addWidget(c3)

        c4, l4 = self._make_card("File Explorer Click Behavior", "By default N3xOS uses double-click to open files and folders, just like Windows.")
        row4 = QHBoxLayout()
        b_dbl = QPushButton("Double-click (Windows Default)")
        b_dbl.setObjectName("SecondaryBtn")
        b_dbl.clicked.connect(lambda: self._run_switcher(["--click", "double"], "Set double-click to open files"))
        b_sgl = QPushButton("Single-click")
        b_sgl.setObjectName("SecondaryBtn")
        b_sgl.clicked.connect(lambda: self._run_switcher(["--click", "single"], "Set single-click to open files"))
        row4.addWidget(b_dbl)
        row4.addWidget(b_sgl)
        row4.addStretch()
        l4.addLayout(row4)
        layout.addWidget(c4)

        layout.addWidget(self.look_status)
        layout.addStretch()
        return page

    def _build_app_center_page(self) -> QWidget:
        page, layout = self._page_container(
            "App Center (Flathub & Discover)",
            "Install popular desktop apps cleanly via Flathub with zero Snap containers and zero terminal commands.",
        )

        top_row = QHBoxLayout()
        disc_btn = QPushButton("Open Full Discover App Store")
        disc_btn.setObjectName("PrimaryBtn")
        disc_btn.clicked.connect(lambda: self._launch_detached(["plasma-discover"], "Discover App Store"))
        ref_btn = QPushButton("Refresh Installed Status")
        ref_btn.setObjectName("SecondaryBtn")
        ref_btn.clicked.connect(self._refresh_flatpak_buttons)
        top_row.addWidget(disc_btn)
        top_row.addWidget(ref_btn)
        top_row.addStretch()
        layout.addLayout(top_row)

        grid = QGridLayout()
        grid.setSpacing(12)
        installed = self.installed_flatpaks
        self.app_buttons.clear()

        for idx, app in enumerate(CURATED_APPS):
            card, c_layout = self._make_card(f"{app['name']}  ({app['category']})", app["summary"])
            btn = QPushButton()
            app_id = app["id"]
            if app_id in installed:
                btn.setText("Launch")
                btn.setObjectName("SecondaryBtn")
            else:
                btn.setText("Install via Flathub")
                btn.setObjectName("PrimaryBtn")
            btn.clicked.connect(lambda _chk, aid=app_id, aname=app["name"]: self._on_app_button(aid, aname))
            c_layout.addWidget(btn)
            self.app_buttons[app_id] = btn
            grid.addWidget(card, idx // 2, idx % 2)

        layout.addLayout(grid)

        self.app_log = QPlainTextEdit()
        self.app_log.setObjectName("LogBox")
        self.app_log.setReadOnly(True)
        self.app_log.setMaximumHeight(130)
        self.app_log.setPlaceholderText("Installer progress will appear here when installing an app...")
        layout.addWidget(self.app_log)
        return page

    def _build_gaming_page(self) -> QWidget:
        page, layout = self._page_container(
            "Drivers, Windows Apps & Gaming",
            "Run Windows software, install proprietary NVIDIA/Wi-Fi drivers, and launch PC games smoothly.",
        )

        gpu_card, _ = self._make_card("Detected Graphics Hardware", self.sys_info["gpu"])
        layout.addWidget(gpu_card)

        grid = QGridLayout()
        grid.setSpacing(12)

        actions = [
            ("Hardware & NVIDIA Drivers", "Check for proprietary GPU, Wi-Fi, and fingerprint drivers graphically.", "Open Additional Drivers", ["software-properties-qt"]),
            ("Steam", "Play thousands of PC and Steam Deck verified games with Proton.", "Launch Steam", ["steam"]),
            ("Lutris", "Manage GOG, Epic Games, Humble, and classic Windows games.", "Launch Lutris", ["lutris"]),
            ("Wine Configuration", "Configure Windows compatibility version, audio, and drives for .exe apps.", "Open Wine Settings", ["winecfg"]),
        ]
        for idx, (title, desc, btn_text, cmd) in enumerate(actions):
            card, c_layout = self._make_card(title, desc)
            btn = QPushButton(btn_text)
            btn.setObjectName("PrimaryBtn")
            btn.clicked.connect(lambda _chk, c=cmd, t=title: self._launch_detached(c, t))
            c_layout.addWidget(btn)
            grid.addWidget(card, idx // 2, idx % 2)

        layout.addLayout(grid)

        b_card, b_layout = self._make_card(
            "Bottles (Recommended for Windows .exe Installers)",
            "Bottles creates clean Windows environments for apps like Notepad++, Rufus, or custom .exe utilities.",
        )
        b_btn = QPushButton("Install or Open Bottles in App Center")
        b_btn.setObjectName("SecondaryBtn")
        b_btn.clicked.connect(lambda: self._switch_page(2))
        b_layout.addWidget(b_btn)
        layout.addWidget(b_card)

        tips_card, _ = self._make_card(
            "Pre-Configured Gaming Optimizations",
            "N3xOS pre-installs 32-bit/64-bit Vulkan Mesa drivers, Feral GameMode, PipeWire low-latency audio, and high vm.max_map_count for modern titles.",
        )
        layout.addWidget(tips_card)
        layout.addStretch()
        return page

    def _build_safety_page(self) -> QWidget:
        page, layout = self._page_container(
            "Backups, Updates & Security",
            "Protect your system with Windows-Style System Restore points, automatic updates, and firewall protection.",
        )

        c1, l1 = self._make_card(
            "Timeshift System Restore",
            "Create snapshots before major changes so you can roll back your OS cleanly anytime.",
        )
        b1 = QPushButton("Open Timeshift Backups")
        b1.setObjectName("PrimaryBtn")
        b1.clicked.connect(lambda: self._launch_detached(["pkexec", "timeshift-gtk"], "Timeshift"))
        l1.addWidget(b1)
        layout.addWidget(c1)

        c2, l2 = self._make_card("Firewall Protection", get_firewall_summary())
        b2 = QPushButton("Open Firewall Settings")
        b2.setObjectName("SecondaryBtn")
        b2.clicked.connect(lambda: self._launch_detached(["systemsettings", "kcm_firewall"], "Firewall Settings"))
        l2.addWidget(b2)
        layout.addWidget(c2)

        c3, l3 = self._make_card(
            "System & App Updates",
            "Update Linux kernel security patches, drivers, and Flathub apps from one screen.",
        )
        b3 = QPushButton("Check for Updates")
        b3.setObjectName("SecondaryBtn")
        b3.clicked.connect(lambda: self._launch_detached(["plasma-discover", "--mode", "update"], "Discover Updates"))
        l3.addWidget(b3)
        layout.addWidget(c3)
        layout.addStretch()
        return page

    def _build_migration_page(self) -> QWidget:
        page, layout = self._page_container(
            "Move from Windows",
            "Copy your files and browser bookmarks from a Windows drive. "
            "N3xOS only reads the Windows drive (read-only) — it never writes to or deletes anything on it, "
            "and existing files here are never overwritten.",
        )

        detect_card, detect_layout = self._make_card(
            "1. Find your Windows drive",
            "Detect NTFS (Windows) partitions, then mount one read-only when you are ready. "
            "Nothing is mounted automatically.",
        )
        self.migration_partition_combo = QComboBox()
        detect_layout.addWidget(self.migration_partition_combo)
        detect_row = QHBoxLayout()
        detect_btn = QPushButton("Detect Windows Partitions")
        detect_btn.setObjectName("PrimaryBtn")
        detect_btn.clicked.connect(self._detect_windows_partitions)
        mount_btn = QPushButton("Mount Selected (Read-Only)")
        mount_btn.setObjectName("SecondaryBtn")
        mount_btn.clicked.connect(self._mount_selected_partition)
        folder_btn = QPushButton("Use a Folder Instead...")
        folder_btn.setObjectName("SecondaryBtn")
        folder_btn.clicked.connect(self._choose_migration_folder)
        detect_row.addWidget(detect_btn)
        detect_row.addWidget(mount_btn)
        detect_row.addWidget(folder_btn)
        detect_row.addStretch()
        detect_layout.addLayout(detect_row)
        layout.addWidget(detect_card)

        copy_card, copy_layout = self._make_card(
            "2. Choose what to copy",
            "Documents, Pictures, Desktop, Music and Videos go to the same folders in your home. "
            "Bookmarks are copied to Documents/N3xOS-Imported-Bookmarks for you to import — browser profiles are not touched.",
        )
        self.migration_user_combo = QComboBox()
        copy_layout.addWidget(self.migration_user_combo)
        self.migration_folder_checks: dict[str, QCheckBox] = {}
        check_row = QHBoxLayout()
        for folder in MIGRATION_FOLDERS:
            chk = QCheckBox(folder)
            chk.setChecked(True)
            self.migration_folder_checks[folder] = chk
            check_row.addWidget(chk)
        self.migration_bookmarks_chk = QCheckBox("Browser bookmarks")
        self.migration_bookmarks_chk.setChecked(True)
        check_row.addWidget(self.migration_bookmarks_chk)
        check_row.addStretch()
        copy_layout.addLayout(check_row)
        copy_row = QHBoxLayout()
        self.migration_copy_btn = QPushButton("Copy My Files")
        self.migration_copy_btn.setObjectName("PrimaryBtn")
        self.migration_copy_btn.clicked.connect(self._start_migration)
        self.migration_cancel_btn = QPushButton("Cancel")
        self.migration_cancel_btn.setObjectName("SecondaryBtn")
        self.migration_cancel_btn.setEnabled(False)
        self.migration_cancel_btn.clicked.connect(lambda: self._migration_cancel.set())
        copy_row.addWidget(self.migration_copy_btn)
        copy_row.addWidget(self.migration_cancel_btn)
        copy_row.addStretch()
        copy_layout.addLayout(copy_row)
        self.migration_progress = QProgressBar()
        self.migration_progress.setValue(0)
        copy_layout.addWidget(self.migration_progress)
        self.migration_log = QPlainTextEdit()
        self.migration_log.setObjectName("LogBox")
        self.migration_log.setReadOnly(True)
        self.migration_log.setMaximumHeight(140)
        self.migration_log.setPlaceholderText("Migration progress will appear here...")
        copy_layout.addWidget(self.migration_log)
        layout.addWidget(copy_card)

        cloud_card, cloud_layout = self._make_card(
            "Your cloud files",
            "Google Drive opens in Dolphin (add your Google account first in System Settings > Online Accounts; "
            "if Google refuses the sign-in, use Drive on the web). OneDrive has no official Linux app, so it opens on the web.",
        )
        cloud_row = QHBoxLayout()
        drive_btn = QPushButton("Google Drive in Dolphin")
        drive_btn.setObjectName("PrimaryBtn")
        drive_btn.clicked.connect(lambda: self._launch_detached(["dolphin", "gdrive:/"], "Google Drive"))
        drive_web_btn = QPushButton("Google Drive (web)")
        drive_web_btn.setObjectName("SecondaryBtn")
        drive_web_btn.clicked.connect(lambda: self._launch_detached(["xdg-open", "https://drive.google.com/"], "Google Drive (web)"))
        onedrive_btn = QPushButton("OneDrive (web)")
        onedrive_btn.setObjectName("SecondaryBtn")
        onedrive_btn.clicked.connect(lambda: self._launch_detached(["xdg-open", "https://onedrive.live.com/"], "OneDrive (web)"))
        cloud_row.addWidget(drive_btn)
        cloud_row.addWidget(drive_web_btn)
        cloud_row.addWidget(onedrive_btn)
        cloud_row.addStretch()
        cloud_layout.addLayout(cloud_row)
        layout.addWidget(cloud_card)
        layout.addStretch()
        return page

    def _migration_log(self, message: str) -> None:
        self.migration_log.appendPlainText(message)

    def _detect_windows_partitions(self) -> None:
        lsblk = shutil.which("lsblk")
        if not lsblk:
            self._migration_log("lsblk is not available in this environment.")
            return
        try:
            proc = subprocess.run(
                [lsblk, "-J", "-o", "NAME,PATH,SIZE,LABEL,FSTYPE,MOUNTPOINT,TYPE"],
                capture_output=True, text=True, timeout=10,
            )
            self._migration_partitions = parse_lsblk_windows_partitions(proc.stdout)
        except Exception as exc:
            self._migration_log(f"Detection failed: {exc}")
            return
        self.migration_partition_combo.clear()
        for part in self._migration_partitions:
            label = part["label"] or "Windows"
            mounted = f" — mounted at {part['mountpoint']}" if part["mountpoint"] else ""
            self.migration_partition_combo.addItem(
                f"{label} ({part['path']}, {part['size']}){mounted}"
            )
        if self._migration_partitions:
            self._migration_log(f"Found {len(self._migration_partitions)} Windows (NTFS) partition(s).")
            first_mounted = next((p for p in self._migration_partitions if p["mountpoint"]), None)
            if first_mounted:
                self._populate_migration_users(Path(first_mounted["mountpoint"]))
        else:
            self._migration_log("No Windows (NTFS) partitions found. Dual-boot or plug in the Windows drive, then detect again.")

    def _mount_selected_partition(self) -> None:
        idx = self.migration_partition_combo.currentIndex()
        if idx < 0 or idx >= len(self._migration_partitions):
            self._migration_log("Detect and select a Windows partition first.")
            return
        part = self._migration_partitions[idx]
        if part["mountpoint"]:
            self._populate_migration_users(Path(part["mountpoint"]))
            return
        udisksctl = shutil.which("udisksctl")
        if not udisksctl:
            self._migration_log("udisksctl is not available; mount the drive in Dolphin, then detect again.")
            return
        try:
            proc = subprocess.run(
                [udisksctl, "mount", "-b", part["path"], "--options", "ro"],
                capture_output=True, text=True, timeout=60,
            )
        except Exception as exc:
            self._migration_log(f"Mount failed: {exc}")
            return
        output = (proc.stdout + proc.stderr).strip()
        self._migration_log(output or "Mount finished.")
        mountpoint = None
        for line in output.splitlines():
            if " at " in line:
                mountpoint = line.rsplit(" at ", 1)[1].strip().rstrip(".")
        if proc.returncode == 0 and mountpoint:
            part["mountpoint"] = mountpoint
            self._populate_migration_users(Path(mountpoint))
        elif proc.returncode != 0:
            self._migration_log("Could not mount read-only. If Windows Fast Startup/hibernation is on, shut Windows down fully (not Restart) and try again.")

    def _choose_migration_folder(self) -> None:
        chosen = QFileDialog.getExistingDirectory(self, "Select the mounted Windows drive")
        if chosen:
            self._populate_migration_users(Path(chosen))

    def _populate_migration_users(self, mount_root: Path) -> None:
        self._migration_users = find_windows_user_dirs(mount_root)
        self.migration_user_combo.clear()
        for user_dir in self._migration_users:
            self.migration_user_combo.addItem(user_dir.name)
        if self._migration_users:
            self._migration_log(f"Found Windows user(s): {', '.join(u.name for u in self._migration_users)}")
        else:
            self._migration_log(f"No Windows user folders found under {mount_root}/Users.")

    def _start_migration(self) -> None:
        if self._migration_thread is not None and self._migration_thread.isRunning():
            return
        idx = self.migration_user_combo.currentIndex()
        if idx < 0 or idx >= len(self._migration_users):
            self._migration_log("Select a Windows user first (detect + mount, or use a folder).")
            return
        user_dir = self._migration_users[idx]
        folders = [name for name, chk in self.migration_folder_checks.items() if chk.isChecked()]
        plan = plan_migration_copies(user_dir, Path.home(), folders)
        if self.migration_bookmarks_chk.isChecked():
            plan += plan_bookmark_copies(user_dir, Path.home())
        if not plan:
            self._migration_log("Nothing to copy for the selected folders.")
            return
        self._migration_cancel = threading.Event()
        self.migration_progress.setMaximum(len(plan))
        self.migration_progress.setValue(0)
        self.migration_copy_btn.setEnabled(False)
        self.migration_cancel_btn.setEnabled(True)
        self._migration_log(f"Copying {len(plan)} file(s) from {user_dir} (read-only source, nothing overwritten)...")
        thread = QThread(self)
        worker = MigrationWorker(plan, self._migration_cancel)
        worker.moveToThread(thread)
        thread.started.connect(worker.run)
        worker.log.connect(self._migration_log)
        worker.progress.connect(lambda done, total: self.migration_progress.setValue(done))
        worker.finished.connect(self._on_migration_finished)
        worker.finished.connect(thread.quit)
        thread.finished.connect(worker.deleteLater)
        thread.finished.connect(thread.deleteLater)
        thread.finished.connect(self._clear_migration_thread)
        self._migration_thread = thread
        self._migration_worker = worker
        thread.start()

    def _clear_migration_thread(self) -> None:
        self._migration_thread = None
        self._migration_worker = None

    def _on_migration_finished(self, result: object) -> None:
        self.migration_copy_btn.setEnabled(True)
        self.migration_cancel_btn.setEnabled(False)
        if isinstance(result, dict):
            state = "cancelled" if result.get("cancelled") else "finished"
            self._migration_log(f"Migration {state}: copied {result.get('copied')}/{result.get('total')} file(s).")
            for error in result.get("errors", [])[:10]:
                self._migration_log(f"Skipped: {error}")


    def _build_guide_page(self) -> QWidget:
        page, layout = self._page_container(
            "Coming from Windows? Quick Reference",
            "Almost everything works the way you already expect. Here is a quick cheat sheet.",
        )

        map_card, map_layout = self._make_card("Windows to N3xOS App Map", "Familiar programs and their built-in counterparts:")
        tbl = QTableWidget(len(WINDOWS_MAPPING), 3)
        tbl.setHorizontalHeaderLabels(["In Windows", "In N3xOS", "Notes"])
        tbl.verticalHeader().setVisible(False)
        tbl.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        tbl.setSelectionMode(QTableWidget.SelectionMode.NoSelection)
        tbl.setMinimumHeight(250)
        for row, (win_app, n3x_app, note) in enumerate(WINDOWS_MAPPING):
            tbl.setItem(row, 0, QTableWidgetItem(win_app))
            tbl.setItem(row, 1, QTableWidgetItem(n3x_app))
            tbl.setItem(row, 2, QTableWidgetItem(note))
        tbl.horizontalHeader().setStretchLastSection(True)
        tbl.resizeColumnsToContents()
        map_layout.addWidget(tbl)
        layout.addWidget(map_card)

        sc_card, sc_layout = self._make_card("Pre-Configured Keyboard Shortcuts", "Use your muscle memory right away:")
        sc_tbl = QTableWidget(len(SHORTCUTS), 2)
        sc_tbl.setHorizontalHeaderLabels(["Shortcut", "Action"])
        sc_tbl.verticalHeader().setVisible(False)
        sc_tbl.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        sc_tbl.setSelectionMode(QTableWidget.SelectionMode.NoSelection)
        sc_tbl.setMinimumHeight(280)
        for row, (keys, act) in enumerate(SHORTCUTS):
            sc_tbl.setItem(row, 0, QTableWidgetItem(keys))
            sc_tbl.setItem(row, 1, QTableWidgetItem(act))
        sc_tbl.horizontalHeader().setStretchLastSection(True)
        sc_tbl.resizeColumnsToContents()
        sc_layout.addWidget(sc_tbl)
        layout.addWidget(sc_card)
        layout.addStretch()
        return page

    def _switch_page(self, idx: int) -> None:
        self.nav_buttons[idx].setChecked(True)
        self.stack.setCurrentIndex(idx)

    def _on_startup_toggled(self, checked: bool) -> None:
        save_welcome_config({"show_on_startup": checked})

    def _run_switcher(self, extra_args: list[str], success_msg: str) -> None:
        try:
            proc = subprocess.run(
                [self.layout_switcher, *extra_args],
                capture_output=True,
                text=True,
                timeout=10,
            )
            if proc.returncode == 0:
                self.look_status.setText(f"Done: {success_msg}.")
            else:
                self.look_status.setText(f"Notice: {proc.stderr.strip() or proc.stdout.strip()}")
        except Exception as exc:
            self.look_status.setText(f"Could not apply setting: {exc}")

    def _launch_detached(self, cmd: list[str], label: str) -> None:
        exe = shutil.which(cmd[0]) if not Path(cmd[0]).is_absolute() else cmd[0]
        if not exe or not Path(exe).exists():
            QMessageBox.information(
                self,
                APP_TITLE,
                f"{label} ({cmd[0]}) is not available in this environment.",
            )
            return
        args = list(cmd[1:])
        if cmd[0] == "pkexec":
            # pkexec strips the environment; pass the display variables the
            # GUI needs (and only those) through `env` so Calamares and
            # Timeshift can open on Wayland/X11.
            assignments = [
                f"{name}={os.environ[name]}"
                for name in ("DISPLAY", "WAYLAND_DISPLAY", "XAUTHORITY")
                if os.environ.get(name)
            ]
            if assignments:
                args = ["env", *assignments, *args]
        started = QProcess.startDetached(exe, args)
        if not started:
            QMessageBox.warning(self, APP_TITLE, f"Failed to launch {label}.")

    def _refresh_flatpak_buttons(self) -> None:
        # Never block the UI on `flatpak list`; refresh in a worker thread
        # and update the buttons when the result signal arrives.
        if self._flatpak_thread is not None and self._flatpak_thread.isRunning():
            return
        thread = QThread(self)
        worker = FlatpakStatusWorker()
        worker.moveToThread(thread)
        thread.started.connect(worker.run)
        worker.finished.connect(self._on_flatpak_status)
        worker.finished.connect(thread.quit)
        thread.finished.connect(worker.deleteLater)
        thread.finished.connect(thread.deleteLater)
        thread.finished.connect(self._clear_flatpak_thread)
        self._flatpak_thread = thread
        self._flatpak_worker = worker
        thread.start()

    def _clear_flatpak_thread(self) -> None:
        self._flatpak_thread = None
        self._flatpak_worker = None

    def _on_flatpak_status(self, installed: object) -> None:
        self.installed_flatpaks = set(installed) if isinstance(installed, (set, list, tuple)) else set()
        self._apply_flatpak_buttons()

    def _apply_flatpak_buttons(self) -> None:
        installed = self.installed_flatpaks
        for app_id, btn in self.app_buttons.items():
            if app_id in installed:
                btn.setText("Launch")
                btn.setObjectName("SecondaryBtn")
            else:
                btn.setText("Install via Flathub")
                btn.setObjectName("PrimaryBtn")
            btn.style().unpolish(btn)
            btn.style().polish(btn)

    def _on_app_button(self, app_id: str, app_name: str) -> None:
        if app_id in self.installed_flatpaks:
            self._launch_detached(["flatpak", "run", app_id], app_name)
            return

        if self.flatpak_proc is not None and self.flatpak_proc.state() != QProcess.ProcessState.NotRunning:
            QMessageBox.information(self, APP_TITLE, "Another app installation is already in progress.")
            return

        flatpak_bin = shutil.which("flatpak")
        if not flatpak_bin:
            QMessageBox.warning(self, APP_TITLE, "Flatpak is not installed in this environment.")
            return

        self.active_install_id = app_id
        btn = self.app_buttons.get(app_id)
        if btn:
            btn.setEnabled(False)
            btn.setText("Installing...")

        self.app_log.appendPlainText(f"==> Installing {app_name} ({app_id}) from Flathub...")
        proc = QProcess(self)
        proc.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        proc.readyReadStandardOutput.connect(self._on_flatpak_output)
        proc.finished.connect(self._on_flatpak_finished)
        self.flatpak_proc = proc
        proc.start(flatpak_bin, ["install", "--system", "-y", "--noninteractive", "flathub", app_id])

    def _on_flatpak_output(self) -> None:
        if not self.flatpak_proc:
            return
        data = bytes(self.flatpak_proc.readAllStandardOutput()).decode("utf-8", errors="replace").strip()
        if data:
            self.app_log.appendPlainText(data)

    def _on_flatpak_finished(self, exit_code: int, _status: QProcess.ExitStatus) -> None:
        app_id = self.active_install_id
        self.active_install_id = None
        if app_id and app_id in self.app_buttons:
            self.app_buttons[app_id].setEnabled(True)
        if exit_code == 0:
            self.app_log.appendPlainText("==> Installation finished successfully.")
            if app_id:
                self.installed_flatpaks.add(app_id)
                self._apply_flatpak_buttons()
        else:
            self.app_log.appendPlainText(f"==> Installation exited with code {exit_code} (check internet connection or Discover).")
        self._refresh_flatpak_buttons()

    def closeEvent(self, event) -> None:  # noqa: N802 - Qt naming
        self._migration_cancel.set()
        mig_thread = self._migration_thread
        if mig_thread is not None and mig_thread.isRunning():
            mig_thread.quit()
            mig_thread.wait(6000)
        thread = self._flatpak_thread
        if thread is not None and thread.isRunning():
            thread.quit()
            thread.wait(6000)
        super().closeEvent(event)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="N3xOS Welcome & Setup Center")
    parser.add_argument("--autostart", action="store_true", help="Exit immediately if user disabled startup welcome")
    args, qt_args = parser.parse_known_args(argv)

    if args.autostart and not load_welcome_config().get("show_on_startup", True):
        return 0

    app = QApplication([sys.argv[0], *qt_args])
    app.setApplicationName(APP_TITLE)
    win = N3xOSWelcomeWindow()
    win.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
