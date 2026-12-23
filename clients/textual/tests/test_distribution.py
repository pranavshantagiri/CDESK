import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from cdesk.persistent import daemon_path
from scripts.update_manifest import DEST, manifest


class DistributionTests(TestCase):
    def setUp(self):
        self.asset = {"name": "CDESK-windows-x64.zip", "digest": "sha256:" + "a"*64}
        self.release = {"tag_name": "v1.2.3", "prerelease": False, "draft": False, "assets": [self.asset]}

    def test_stable_only_and_no_downgrade(self):
        data = manifest(self.release, "0.3.0-alpha.2")
        self.assertEqual(data["version"], "1.2.3")
        self.assertEqual(data["bin"], [["cdesk-ui.exe", "cdesk"]])
        self.assertEqual(data["architecture"]["64bit"]["hash"], "a"*64)
        for bad in ({"prerelease": True}, {"draft": True}, {"tag_name": "main"}, {"assets": []}):
            with self.assertRaises(ValueError):
                manifest(self.release | bad)
        with self.assertRaises(ValueError):
            manifest(self.release, "2.0.0")
        self.asset["digest"] = None
        with self.assertRaises(ValueError):
            manifest(self.release)

    def test_explicit_preview_upgrade(self):
        preview = self.release | {"tag_name": "v0.3.0-alpha.3", "prerelease": True}
        self.assertEqual(manifest(preview, "0.3.0-alpha.2", preview=True)["version"], "0.3.0-alpha.3")
        for current in ("0.3.0", "0.3.0-alpha.10", "1.0.0"):
            with self.assertRaises(ValueError):
                manifest(preview, current, preview=True)
        with self.assertRaises(ValueError):
            manifest(preview)
        with self.assertRaises(ValueError):
            manifest(preview | {"prerelease": False}, preview=True)

    def test_published_manifest(self):
        data = json.loads(DEST.read_text())
        arch = data["architecture"]["64bit"]
        self.assertTrue(arch["url"].startswith("https://github.com/pranavshantagiri/CDESK/releases/download/v"
                                              + data["version"] + "/"))
        self.assertRegex(arch["hash"], "^[a-f0-9]{64}$")

    def test_stop_cannot_mask_resize_error_or_succeed_silently(self):
        from unittest.mock import Mock
        from scripts.verify_portable import check_shell
        run = Mock(side_effect=[b"running", OSError("resize"), OSError("missing")])
        with self.assertRaisesRegex(OSError, "resize") as caught:
            check_shell(run, "exe", "1")
        self.assertIn("missing", caught.exception.__notes__[0])
        self.assertEqual(run.call_count, 3)
        run = Mock(side_effect=[b"running", b"", b"", OSError("missing")])
        with self.assertRaisesRegex(OSError, "missing"):
            check_shell(run, "exe", "1")
        self.assertEqual(run.call_count, 4)

    def test_stop_allowance_is_specific_to_stop(self):
        from cdesk.terminals import daemon
        with patch("cdesk.terminals.subprocess.run") as run:
            daemon("exe", "stop", "5")
            self.assertEqual(run.call_args.kwargs["timeout"], 15)
            daemon("exe", "list")
            self.assertEqual(run.call_args.kwargs["timeout"], 5)

    def test_short_executable_lock_after_shutdown(self):
        from scripts.verify_portable import cleanup_extraction
        from unittest.mock import Mock
        cleanup = Mock()
        cleanup.side_effect = [PermissionError(), None]
        with patch("scripts.verify_portable.sleep") as delay:
            cleanup_extraction(cleanup)
            delay.assert_called_once()
        cleanup.side_effect = PermissionError()
        with patch("scripts.verify_portable.monotonic", side_effect=[0, 16]):
            with self.assertRaises(PermissionError):
                cleanup_extraction(cleanup)

    def test_installed_tool_finds_sibling_daemon(self):
        with TemporaryDirectory() as home:
            daemon = Path(home) / "cdeskd.exe"
            daemon.touch()
            with patch("cdesk.persistent.__file__", str(daemon.with_name("persistent.py"))):
                self.assertEqual(daemon_path(), daemon)
