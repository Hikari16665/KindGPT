"""One-time inventory of local font coverage. No font is installed or modified."""

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

from font import tr

# Skip popular icon blocks first. Never use Unicode noncharacters.
PUA = ((0xF4000, 0xFFFFD), (0xF0000, 0xF3FFF), (0x100000, 0x10FFFD), (0xE000, 0xF8FF))
TYPES = {".ttf", ".otf", ".ttc", ".otc", ".woff", ".woff2", ".dfont"}


def private(n):
    return any(a <= n <= b for a, b in PUA)


def point(s):
    return int(s.strip().upper().removeprefix("U+"), 16)


def reserve(spec):
    values = set()
    for s in spec.split(","):
        ends = re.split(r"[-:]", s)
        a, b = point(ends[0]), point(ends[-1])
        if len(ends) > 2 or b < a or b > 0x10FFFF or a < 0:
            raise ValueError(tr("编号区间无效", "Invalid code point range."))
        for lo, hi in PUA:
            values.update(range(max(a, lo), min(b, hi) + 1))
    return values


def choose(used, codes=None, bmp=False):
    if codes is not None:
        if (
            len(set(codes)) != 4
            or len(codes) != 4
            or not all(private(n) for n in codes)
        ):
            raise ValueError(
                tr(
                    "请指定四个互不相同的私用区编号",
                    "Choose four distinct private-use code points.",
                )
            )
        if bmp and max(codes) > 65535:
            raise ValueError(
                tr("指定的编号超出 BMP", "The selected code is outside the BMP.")
            )
        conflicts = used.intersection(codes)
        if conflicts:
            raise ValueError(
                tr("已有字形占用 ", "Code point already occupied ")
                + ", ".join(f"U+{n:04X}" for n in sorted(conflicts))
            )
        return codes
    available = []
    for lo, hi in PUA:
        if bmp and hi > 65535:
            continue
        for n in range(lo, hi + 1):
            if n not in used:
                available.append(n)
                if len(available) == 4:
                    return available
    raise ValueError(
        tr(
            "没有四个可用私用区编号。请使用 math 或 text。",
            "No four private-use code points available. Use math or text.",
        )
    )


def coverage(path):
    from fontTools.ttLib import TTCollection, TTFont

    used = set()

    def read(font):
        for table in font["cmap"].tables:
            if table.format == 14:
                for pairs in table.uvsDict.values():
                    used.update(k for k, _ in pairs if private(k))
            elif table.isUnicode() or table.platformID == 3:
                used.update(k for k in table.cmap if private(k))

    with path.open("rb") as f:
        collection = f.read(4) == b"ttcf"
    if collection:
        with TTCollection(str(path), lazy=True) as fonts:
            for font in fonts.fonts:
                read(font)
    elif path.suffix.lower() == ".dfont":
        from fontTools.misc.macRes import ResourceReader

        with path.open("rb") as f:
            count = len(ResourceReader(f).getIndices("sfnt"))
        for i in range(1, count + 1):
            with TTFont(str(path), res_name_or_index=i, lazy=True) as font:
                read(font)
    else:
        with TTFont(str(path), lazy=True) as font:
            read(font)
    return used


def windows_fonts():
    import winreg

    root = Path(os.environ["WINDIR"]) / "Fonts"
    local = Path(os.environ["LOCALAPPDATA"]) / "Microsoft/Windows/Fonts"
    yield root
    if local.is_dir():
        yield local
    for hive in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
        try:
            key = winreg.OpenKey(
                hive, r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\Fonts"
            )
        except FileNotFoundError:
            continue
        with key:
            for i in range(winreg.QueryInfoKey(key)[1]):
                _, name, _ = winreg.EnumValue(key, i)
                if isinstance(name, str):
                    path = Path(os.path.expandvars(name))
                    for folder in (root, local):
                        file = folder / path
                        if file.suffix.lower() in TYPES and file.is_file():
                            yield file
                            break


def inventory(extra):
    used = set()
    roots = []
    if sys.platform == "win32":
        roots.extend(windows_fonts())
    elif sys.platform == "darwin":
        roots.extend(
            p
            for p in (
                Path("/System/Library/Fonts"),
                Path("/Library/Fonts"),
                Path.home() / "Library/Fonts",
                Path("/Network/Library/Fonts"),
                Path("/System/Library/AssetsV2/com_apple_MobileAsset_Font7"),
            )
            if p.is_dir()
        )
    elif not shutil.which("fc-list"):
        raise RuntimeError(
            tr(
                "找不到 fc-list。请安装 Fontconfig，或选用 math / text 模式。",
                "Install Fontconfig for fc-list or choose math or text.",
            )
        )
    if shutil.which("fc-list"):
        data = subprocess.check_output(
            ["fc-list", "--format", r"%{charset}\n"], text=True
        )
        if not data.strip() and not roots:
            raise ValueError(
                tr(
                    "Fontconfig 没有返回字体清单，无法判断空位。",
                    "Fontconfig returned no font coverage.",
                )
            )
        for item in set(data.split()):
            used.update(reserve(item))
    for path in extra:
        if path.is_file() and path.suffix.lower() not in TYPES:
            raise ValueError(
                tr(
                    f"请提供已解包的字体文件或目录，无法识别 {path.name}",
                    f"Supply an unpacked font file or directory. Unknown format {path.name}",
                )
            )
        roots.append(path)
    seen = set()
    for root in roots:
        if not root.exists():
            raise ValueError(
                tr(
                    f"找不到指定的字体或目录 {root}",
                    f"Font or directory not found {root}",
                )
            )
        paths = root.rglob("*") if root.is_dir() else [root]
        for path in paths:
            if path.suffix.lower() not in TYPES or not path.is_file() or path in seen:
                continue
            seen.add(path)
            try:
                used.update(coverage(path))
            except Exception as err:
                raise ValueError(
                    tr(
                        f"无法读取字体 {path.name}，未分配编号。{err}",
                        f"Cannot read {path.name}. No code points assigned. {err}",
                    )
                ) from err
    return used
