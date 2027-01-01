"""Fetch KindGPT from its public repository and install into the caller's project."""

import os
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.request import urlopen
from zipfile import BadZipFile, ZipFile

REPO = "https://github.com/Hikari16665/KindGPT"
ARCHIVE = "https://codeload.github.com/Hikari16665/KindGPT/zip/refs/heads/main"


def fetch(directory):
    checkout = directory / "source"
    try:
        subprocess.run(
            [
                "git",
                "clone",
                "--quiet",
                "--depth",
                "1",
                "--branch",
                "main",
                REPO + ".git",
                str(checkout),
            ],
            check=True,
            timeout=45,
            stdin=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            env={**os.environ, "GIT_TERMINAL_PROMPT": "0"},
        )
        if (checkout / "kindgpt.py").is_file():
            return checkout
    except (OSError, subprocess.SubprocessError):
        pass
    archive = directory / "source.zip"
    with urlopen(ARCHIVE, timeout=45) as response:
        archive.write_bytes(response.read())
    with ZipFile(archive) as package:
        if "KindGPT-main/kindgpt.py" not in package.namelist():
            raise BadZipFile("Missing KindGPT installer")
        package.extractall(directory)
    return directory / "KindGPT-main"


def main():
    flags = sys.argv[1:]
    if "-h" in flags or "--help" in flags:
        print(__doc__)
        print(
            "python install.py [--repo PATH] [--lang zh|en] [--mode text|math|compact] [--file PATH] [--dry-run]"
        )
        return 0
    with tempfile.TemporaryDirectory(prefix="kindgpt-") as tmp:
        try:
            source = fetch(Path(tmp))
        except (OSError, BadZipFile) as error:
            message = (
                "Git 和 ZIP 均不可用，请下载源码包并提供给助手"
                if "zh" in flags
                else "Git and ZIP downloads failed. Please give the assistant this archive"
            )
            sys.exit(f"{message}\n{REPO}/archive/refs/heads/main.zip\n{error}")
        # Keep the caller's working directory. An install error is not a fetch error.
        return subprocess.call(
            [sys.executable, "-I", str(source / "kindgpt.py"), "install", *flags]
        )


if __name__ == "__main__":
    sys.exit(main())
