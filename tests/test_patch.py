"""Exercise the public commands against a temporary, synthetic IDE installation."""
import gzip
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
HEADER = 'shouldDrawMenu(key){if(!mac&&!this.showNativeMenu)return!1;switch(key){'
COUNT = 'this.windowsMainService.getWindowCount()'
SPECIAL = (f'if(mac)return {COUNT}===0&&this.closedLastWindow||'
           f'{COUNT}>0&&this.noActiveMainWindow||!!this.menubarMenus')
PRESENT = '&&!!this.menubarMenus[key]'
CASES = f'case"File":case"Help":{SPECIAL}{PRESENT};case"Window":{SPECIAL};'
WORKSPACE = f'case"Workspace":return this.productService.isGoogleInternal&&!!this.menubarMenus{PRESENT};'
DEFAULT = f'default:return {COUNT}>0&&!!this.menubarMenus{PRESENT}' + '}}'
ORIGINAL = (HEADER + CASES + WORKSPACE + DEFAULT).encode()
FIXED = (HEADER + WORKSPACE + CASES + DEFAULT).encode()


class MenuPatchTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.state = self.home / "state"
        self.env = dict(os.environ, HOME=str(self.home), XDG_STATE_HOME=str(self.state))
        self.install = self.home / ".local/opt/antigravity"
        app = self.install / "resources/app"
        self.bundle = app / "out/main.js"
        self.bundle.parent.mkdir(parents=True)
        self.bundle.write_bytes(ORIGINAL)
        self.product = app / "product.json"
        self.product.write_text(json.dumps({"applicationName": "antigravity-ide"}))

    def command(self, name, *args, fails=False):
        result = subprocess.run([ROOT / name, *args], cwd=self.home, env=self.env,
                                capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 1 if fails else 0, result.stdout + result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        return result.stdout + result.stderr

    def test_check_is_read_only(self):
        self.assertIn("Ready to patch", self.command("patch", "--check"))
        self.assertFalse(self.state.exists())
        self.assertEqual(self.bundle.read_bytes(), ORIGINAL)

    def test_order_repeated_runs_and_exact_restore(self):
        self.bundle.chmod(0o640)
        self.command("patch")
        patched = self.bundle.read_bytes()
        self.assertEqual(patched.replace(b"/*antigravity-menu-patch:v1*/", b""), FIXED)
        self.assertEqual(self.bundle.stat().st_mode & 0o777, 0o640)
        self.command("patch")
        self.command("update")
        self.command("unpatch", "--check")
        self.assertEqual(self.bundle.read_bytes(), patched)
        self.command("unpatch")
        self.command("unpatch")
        self.assertEqual(self.bundle.read_bytes(), ORIGINAL)

    def test_update_restores_only_new_build(self):
        self.command("patch")
        updated = b"// new build\n" + ORIGINAL.replace(b"key", b"$a").replace(b"mac", b"M2")
        self.bundle.write_bytes(updated)
        self.command("update")
        self.assertIn(b"/*antigravity-menu-patch:v1*/", self.bundle.read_bytes())
        self.assertEqual(len(list(self.state.rglob("*.js.gz"))), 2)
        self.command("unpatch")
        self.assertEqual(self.bundle.read_bytes(), updated)

    def test_upstream_fix_is_left_alone(self):
        self.bundle.write_bytes(FIXED)
        self.assertIn("No patch needed", self.command("update"))
        self.assertEqual(self.bundle.read_bytes(), FIXED)
        self.assertFalse(list(self.state.rglob("*.js.gz")))

    def test_refuse_unknown_or_duplicate_logic(self):
        for data in (b"unknown", ORIGINAL * 2, ORIGINAL.replace(b"Workspace", b"Other")):
            with self.subTest(size=len(data)):
                self.bundle.write_bytes(data)
                self.command("patch", fails=True)
                self.assertEqual(self.bundle.read_bytes(), data)

    def test_refuse_wrong_product_and_integrity_checked_build(self):
        for product in ({"applicationName": "code"},
                        {"applicationName": "antigravity-ide", "checksums": {"main.js": "abc"}}):
            self.product.write_text(json.dumps(product))
            self.command("patch", fails=True)
            self.assertEqual(self.bundle.read_bytes(), ORIGINAL)

    def test_refuse_modified_installation(self):
        self.command("patch")
        changed = self.bundle.read_bytes() + b"// local change"
        self.bundle.write_bytes(changed)
        self.command("unpatch", fails=True)
        self.assertEqual(self.bundle.read_bytes(), changed)

    def test_refuse_corrupt_mismatched_or_missing_backup(self):
        self.command("patch")
        patched = self.bundle.read_bytes()
        backup, = self.state.rglob("*.js.gz")
        for data in (b"invalid", gzip.compress(ORIGINAL + b"// different version")):
            backup.write_bytes(data)
            self.command("unpatch", fails=True)
            self.assertEqual(self.bundle.read_bytes(), patched)
        backup.unlink()
        self.command("unpatch", fails=True)
        self.assertEqual(self.bundle.read_bytes(), patched)

    def test_custom_install_path_with_spaces(self):
        custom = self.home / "Test IDE"
        self.install.rename(custom)
        for name in ("patch", "update", "unpatch"):
            self.command(name, "--install-dir", custom)
        self.assertEqual((custom / "resources/app/out/main.js").read_bytes(), ORIGINAL)

    def test_refuse_symlink(self):
        other = self.home / "other.js"
        self.bundle.rename(other)
        self.bundle.symlink_to(other)
        self.command("patch", fails=True)
        self.assertEqual(other.read_bytes(), ORIGINAL)


if __name__ == "__main__":
    unittest.main()
