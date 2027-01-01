"""Exercise the public installer offline, including both retrieval paths."""

import contextlib
import io
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

import install


class FetchTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_checkout_installs_without_requesting_zip(self):
        def checkout(args, **kwargs):
            dest = Path(args[-1])
            dest.mkdir()
            (dest / "kindgpt.py").touch()

        with (
            patch.object(install.subprocess, "run", side_effect=checkout),
            patch.object(install, "urlopen") as get,
            patch.object(install.subprocess, "call", return_value=0) as execute,
            patch.object(
                sys, "argv", ["install.py", "--repo", str(self.root), "--lang", "zh"]
            ),
        ):
            self.assertEqual(install.main(), 0)
            get.assert_not_called()
            command = execute.call_args.args[0]
            self.assertEqual(
                command[3:], ["install", "--repo", str(self.root), "--lang", "zh"]
            )
            self.assertFalse(Path(command[2]).exists())

    def test_zip_fallback(self):
        buf = io.BytesIO()
        with ZipFile(buf, "w") as archive:
            archive.writestr("KindGPT-main/kindgpt.py", "installer")
        buf.seek(0)
        with (
            patch.object(install.subprocess, "run", side_effect=FileNotFoundError),
            patch.object(install, "urlopen", return_value=buf),
        ):
            self.assertEqual(
                (install.fetch(self.root) / "kindgpt.py").read_text(), "installer"
            )

    def test_unreachable_sources(self):
        with (
            patch.object(
                install.subprocess,
                "run",
                side_effect=subprocess.TimeoutExpired("git", 45),
            ),
            patch.object(install, "urlopen", side_effect=OSError("offline")),
            patch.object(sys, "argv", ["install.py", "--lang", "zh"]),
            self.assertRaisesRegex(
                SystemExit,
                "https://github.com/Hikari16665/KindGPT/archive/refs/heads/main.zip",
            ),
        ):
            install.main()

    def test_local_error_does_not_request_download(self):
        with (
            patch.object(install, "fetch", return_value=self.root),
            patch.object(install.subprocess, "call", return_value=1),
            patch.object(sys, "argv", ["install.py"]),
            contextlib.redirect_stderr(io.StringIO()) as errors,
        ):
            self.assertEqual(install.main(), 1)
            self.assertNotIn("download", errors.getvalue())
