"""Fast static validation of N3xOSDesk configs (no Docker/ISO needed).

Guards the invariants the audit fixed, so a future edit cannot silently
regress them: installer cancel lock, minimums, weak passwords, GRUB boot
entries, Secure Boot assembler paths, firstboot stamp semantics, desktop
file Exec targets, and identity links/codename.
Run: python3 -m unittest discover -s tests -v   (needs PyYAML)
"""
import configparser
import pathlib
import re
import subprocess
import unittest

import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def load_yaml(rel):
    return yaml.safe_load(read(rel))


class CalamaresConfigTest(unittest.TestCase):
    def test_all_calamares_yaml_parses(self):
        files = sorted((ROOT / "config/calamares").rglob("*.conf"))
        self.assertGreaterEqual(len(files), 10)
        for f in files:
            with self.subTest(file=str(f.relative_to(ROOT))):
                self.assertIsInstance(yaml.safe_load(f.read_text()), dict)

    def test_cancel_locked_during_exec(self):
        s = load_yaml("config/calamares/settings.conf")
        self.assertIs(s["disable-cancel-during-exec"], True)
        self.assertIs(s["hide-back-and-next-during-exec"], True)

    def test_installer_minimums(self):
        req = load_yaml("config/calamares/modules/welcome.conf")["requirements"]
        self.assertGreaterEqual(req["requiredStorage"], 35)
        self.assertGreaterEqual(req["requiredRam"], 4.0)

    def test_weak_passwords_off_and_hostname(self):
        u = load_yaml("config/calamares/modules/users.conf")
        self.assertIs(u["allowWeakPasswords"], False)
        self.assertEqual(u["hostname"]["template"], "n3xos-pc")

    def test_partitioning_not_preselected(self):
        # Erasing a disk must be an explicit choice, never a default.
        p = load_yaml("config/calamares/modules/partition.conf")
        self.assertEqual(p["initialPartitioningChoice"], "none")
        self.assertIs(p["enableLuksAutomatedPartitioning"], True)

    def test_luks_crypttab_has_no_discard(self):
        f = load_yaml("config/calamares/modules/fstab.conf")
        self.assertNotIn("discard", str(f["crypttabOptions"]))


class GrubConfigTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.grub = read("config/grub/grub.cfg")

    def test_boot_entries_present(self):
        for needle in ("Try or Install N3xOS", "Safe Graphics",
                       "Load to RAM", "toram",
                       "Check disc for defects", "integrity-check"):
            self.assertIn(needle, self.grub)

    def test_no_serial_terminal_on_real_hardware(self):
        # Kernel serial console (console=ttyS0) is kept for QEMU proof;
        # a GRUB serial terminal would slow real-hardware boot.
        self.assertNotIn("terminal_output serial", self.grub)
        self.assertNotIn("terminal_input serial", self.grub)
        self.assertNotRegex(self.grub, r"(?m)^\s*serial\s")


class DesktopFileTest(unittest.TestCase):
    # Exec first-token -> repo file that provides it (None = external pkg).
    KNOWN_EXEC = {
        "/usr/local/bin/n3xos-welcome": "apps/n3xos-welcome/n3xos_welcome.py",
        "/usr/local/bin/n3xos-exe-handler": "config/plasma/scripts/n3xos-exe-handler",
        "pkexec": None,  # /usr/bin/calamares comes from the calamares package
    }

    def test_desktop_files_parse_and_exec_targets_exist(self):
        files = sorted(ROOT.rglob("*.desktop"))
        files = [f for f in files if f.is_file() and ".git" not in f.parts]
        self.assertGreaterEqual(len(files), 5)
        for f in files:
            with self.subTest(file=str(f.relative_to(ROOT))):
                cp = configparser.ConfigParser(interpolation=None)
                cp.optionxform = str
                cp.read(f, encoding="utf-8")
                entry = cp["Desktop Entry"]
                self.assertTrue(entry.get("Name"))
                self.assertTrue(entry.get("Type"))
                if entry["Type"] == "Application":
                    exe = entry["Exec"].split()[0]
                    self.assertIn(exe, self.KNOWN_EXEC,
                                  f"unknown Exec target {exe}")
                    provider = self.KNOWN_EXEC[exe]
                    if provider:
                        self.assertTrue((ROOT / provider).exists(), provider)


class FirstbootTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.script = read("config/system/n3xos-firstboot.sh")

    def test_stamp_written_only_after_verification(self):
        # Failure exit must come before the stamp, and both Flathub and
        # UFW must be verified, not assumed.
        self.assertLess(self.script.index("exit 1"),
                        self.script.index('touch "$STAMP"'))
        self.assertIn("flathub", self.script)
        self.assertIn("Status: active", self.script)

    def test_shell_scripts_parse(self):
        for rel in ("config/system/n3xos-firstboot.sh",
                    "scripts/build-iso.sh", "scripts/assemble-iso.sh",
                    "scripts/test-iso-qemu.sh", "scripts/test-install-qemu.sh",
                    "config/plasma/scripts/n3xos-exe-handler"):
            with self.subTest(file=rel):
                subprocess.run(["bash", "-n", str(ROOT / rel)], check=True)


class AssemblerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.asm = read("scripts/assemble-iso.sh")

    def test_signed_shim_chain_referenced(self):
        self.assertIn("shimx64.efi.signed", self.asm)
        self.assertIn("gcdx64.efi.signed", self.asm)
        self.assertIn("EFI/BOOT/grubx64.efi", self.asm)

    def test_fails_loudly_without_signed_binaries(self):
        self.assertIn("ERROR: Signed shim/GRUB not found", self.asm)
        self.assertRegex(self.asm, r"Signed shim/GRUB not found[\s\S]{0,300}exit 1")

    def test_no_unsigned_standalone_bootloader(self):
        self.assertNotIn("grub-mkstandalone", self.asm)


class IdentityTest(unittest.TestCase):
    def test_codename_is_real_ubuntu_suite(self):
        self.assertIn("VERSION_CODENAME=resolute", read("config/system/os-release"))
        self.assertIn("DISTRIB_CODENAME=resolute", read("config/system/lsb-release"))

    def test_no_dead_identity_links(self):
        for f in ROOT.rglob("*"):
            if f.is_file() and ".git" not in f.parts and f.suffix in {
                    ".conf", ".desc", ".md", ".py", ".sh", ".yml", ""}:
                if "tests" in f.parts:
                    continue
                self.assertNotIn("github.com/n3xos/n3xos",
                                 f.read_text(encoding="utf-8", errors="ignore"),
                                 str(f.relative_to(ROOT)))


class AptHardeningTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.df = read("docker/Dockerfile.rootfs")

    def test_acquire_retries_configured(self):
        self.assertIn("80n3xos-retries", self.df)
        self.assertIn('Acquire::Retries "5"', self.df)

    def test_installs_go_through_retry_wrapper(self):
        # Every package install must use the wrapper (index refresh between
        # attempts); a bare apt-get install would regress the archive-race fix.
        self.assertNotRegex(self.df, r"(?m)^\s+apt-get update && apt-get install")
        self.assertGreaterEqual(self.df.count("n3xos-apt-install"), 5)
        # Wrapper must still fail the build after exhausting retries.
        self.assertIn("failed after 5 attempts", self.df)


class MakefileTest(unittest.TestCase):
    def test_rootfs_target_has_rule_and_test_welcome_depends_on_it(self):
        mk = read("Makefile")
        self.assertRegex(mk, r"(?m)^rootfs: assets$")
        self.assertRegex(mk, r"(?m)^test-welcome: rootfs$")


if __name__ == "__main__":
    unittest.main()
