"""End-to-end tests for the source command and portable installer."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from package import build

ROOT = Path(__file__).resolve().parent


class InstallTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        cls.bundle = build(Path(cls.temp.name))

    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="kind project ")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.dest = self.root / "AGENTS.md"

    def cli(self, *args, ok=True, source=False):
        cli = ROOT / "kindgpt.py" if source else self.bundle
        result = subprocess.run(
            [sys.executable, "-S", str(cli), *args],
            cwd=self.root,
            capture_output=True,
            check=False,
        )
        self.assertEqual(result.returncode == 0, ok, result.stderr)
        return result.stdout

    def test_install_roundtrip(self):
        for content in (
            b"",
            b"# existing",
            b"# local\n",
            b"\xef\xbb\xbf# existing\r\n\r\ntext\r\n",
        ):
            self.dest.write_bytes(content)
            self.cli("install", "--lang", "zh")
            saved = self.dest.read_bytes()
            self.assertTrue(saved.startswith(content))
            self.cli("install", source=True)
            self.assertEqual(saved, self.dest.read_bytes())
            self.cli("install", "--lang", "en", "--mode", "math")
            self.assertIn(b".kindgpt/progress/README.md", self.dest.read_bytes())
            self.assertIn(b"en / math", self.cli("status"))
            self.cli("remove")
            self.assertEqual(self.dest.read_bytes(), content)
            self.assertFalse((self.root / ".kindgpt").exists())

    def test_mode_switch(self):
        self.cli("install", "--dry-run")
        self.assertFalse(any(self.root.iterdir()))
        self.cli("install")
        app = self.root / ".kindgpt/progress/progress.py"
        subprocess.run(
            [sys.executable, "-S", str(app), "init", "run", "--title", "Evaluation"],
            cwd=self.root,
            capture_output=True,
            check=True,
        )
        html = (self.root / "run/index.html").read_text(encoding="utf-8")
        self.assertIn('lang="en-US"', html)
        self.assertNotRegex(html, r"[\u4e00-\u9fff]|@@\w+@@")
        self.cli("install", "--mode", "compact")
        self.assertFalse(app.exists())
        self.cli("remove")
        self.assertFalse(self.dest.exists())

    def test_local_edits(self):
        self.cli("install")
        with self.dest.open("ab") as f:
            f.write(b"Follow the local naming convention.\n")
        self.cli("install", "--lang", "zh")
        self.cli("remove")
        self.assertEqual(
            self.dest.read_bytes(), b"Follow the local naming convention.\n"
        )
        self.cli("install")
        edited = self.dest.read_bytes().replace(b"# KindGPT", b"# edited")
        self.dest.write_bytes(edited)
        self.cli("install", ok=False)
        self.cli("remove", ok=False)
        self.assertEqual(edited, self.dest.read_bytes())

    def test_select_file(self):
        one = self.root / "GEMINI.md"
        one.write_bytes(b"one")
        self.cli("install")
        self.assertIn(b"kindgpt:begin", one.read_bytes())
        self.cli("remove")
        self.dest.write_bytes(b"two")
        self.cli("install", ok=False)
        self.cli("install", "--file", "GEMINI.md")
        self.assertEqual(self.dest.read_bytes(), b"two")
        self.cli("remove")
        self.assertEqual(one.read_bytes(), b"one")

    def test_scope(self):
        self.cli("install", "--file", "../outside.md", ok=False)
        self.cli("install", "--file", ".git/info/hidden.md", ok=False)
        self.assertFalse(any(self.root.iterdir()))
        custom = self.root / ".cursor/rules/style.mdc"
        custom.parent.mkdir(parents=True)
        front = b"---\nalwaysApply: true\n---\n"
        custom.write_bytes(front)
        self.cli("install", "--file", ".cursor/rules/style.mdc")
        self.assertTrue(custom.read_bytes().startswith(front))
        self.cli("remove")
        self.assertEqual(custom.read_bytes(), front)

    def test_all_prompts(self):
        for lang in ("en", "zh"):
            for mode in ("text", "math", "compact"):
                args = ("export", "--mode", mode, "--lang", lang)
                result = self.cli(*args)
                self.assertEqual(self.cli(*args, source=True), result)
                text = result.decode("utf-8")
                self.assertNotIn("kindgpt:setup", text)
                self.assertNotRegex(text, r"[\x00-\x09\x0b\x0c]")
                if lang == "en":
                    self.assertNotRegex(text, r"[\u4e00-\u9fff]")
                if mode == "math":
                    self.assertGreaterEqual(text.count(r"\footnotesize\textcolor"), 5)
        self.assertFalse(any(self.root.iterdir()))
