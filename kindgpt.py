"""Install KindGPT in one project. Works from a checkout or the standalone pyz."""

import argparse
import hashlib
import json
import os
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BUNDLE = (
    Path(sys.argv[0]).resolve()
    if __name__ == "__main__" and hasattr(__loader__, "archive")
    else None
)
STORE = ".kindgpt/install.json"
FILES = (
    "AGENTS.override.md",
    "AGENTS.md",
    "GEMINI.md",
    "CLAUDE.md",
    ".github/copilot-instructions.md",
)
BEGIN = b"<!-- kindgpt:begin -->"
END = b"<!-- kindgpt:end -->"
LANG = "en"


def tr(en, zh):
    return zh if LANG == "zh" else en


def prompt(lang, mode):
    if BUNDLE:
        with zipfile.ZipFile(BUNDLE) as z:
            return z.read(f"prompts/{lang}/{mode}.md").decode("utf-8")
    if mode == "compact":
        return (ROOT / f"compact/{lang}.md").read_text(encoding="utf-8")
    if str(ROOT / "arrows") not in sys.path:
        sys.path.insert(0, str(ROOT / "arrows"))
    from build import compile_prompt

    return compile_prompt(lang, mode)


def asset(name):
    if BUNDLE:
        with zipfile.ZipFile(BUNDLE) as z:
            return z.read("progress/" + name)
    return (ROOT / "progress" / name).read_bytes()


def local(root, name):
    path = Path(name)
    if not path.parts or path.anchor or ".." in path.parts or ".git" in path.parts:
        raise ValueError(tr("Use a path inside the project", "请选择项目内的路径"))
    p = root
    for part in path.parts:
        p = p / part
        if p.is_symlink() or p.resolve() != p:
            raise ValueError(tr("Linked path", "路径是链接") + f" {p}")
    return p


def identify(root, explicit):
    if explicit:
        path = local(root, explicit)
        if path.relative_to(root).parts[0] == ".kindgpt" or (
            path.name not in (".cursorrules", ".windsurfrules")
            and path.suffix.lower()
            not in (
                ".md",
                ".mdc",
                ".txt",
            )
        ):
            raise ValueError(
                tr(
                    "Choose a Markdown or text instruction file",
                    "请指定 Markdown 或纯文本指令文件",
                )
            )
        return path
    found = [name for name in FILES if (root / name).is_file()]
    if len(found) > 1:
        raise ValueError(
            tr(
                "Several project files. Choose one with --file",
                "有多个指令文件，请用 --file 指定一个",
            )
            + "\n"
            + "\n".join(found)
        )
    return local(root, found[0] if found else "AGENTS.md")


def fingerprint(content):
    # Only compare managed content. Project instructions outside the block are editable.
    return hashlib.blake2s(content).hexdigest()


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        tmp.write(data)
    file = Path(tmp.name)
    try:
        if path.exists():
            file.chmod(path.stat().st_mode & 0o777)
        os.replace(file, path)
    finally:
        file.unlink(missing_ok=True)


def manage(args):
    global LANG
    root = args.repo.resolve(strict=True)
    meta = local(root, STORE)
    prior = json.loads(meta.read_text(encoding="utf-8")) if meta.is_file() else {}
    LANG = args.lang or prior.get("lang", "en")
    mode = args.mode or prior.get("mode", "text")
    if not prior and args.action != "install":
        print(tr("KindGPT is not installed here.", "此目录尚未安装 KindGPT。"))
        return
    if prior and args.file and Path(args.file) != Path(prior["file"]):
        raise ValueError(
            tr(
                "Remove the old installation before changing the target.",
                "切换指令文件前请先卸载原安装。",
            )
        )
    dest = identify(root, prior.get("file", args.file))
    name = dest.relative_to(root).as_posix()
    exists = dest.is_file()
    original = dest.read_bytes() if exists else b""
    original.decode("utf-8")
    newline = b"\r\n" if b"\r\n" in original else b"\n"
    start = len(original)
    stop = start
    owned = set()
    if prior:
        if original.count(BEGIN) != 1 or original.count(END) != 1:
            raise ValueError(
                tr(
                    "Missing or duplicate KindGPT markers in ",
                    "缺少或重复的 KindGPT 标记 ",
                )
                + name
            )
        start = original.index(BEGIN)
        stop = original.index(END) + len(END)
        body = original[start:stop].replace(b"\r\n", b"\n")
        if fingerprint(body) != prior["block"]:
            raise ValueError(
                tr(
                    "The managed block has local edits. Move them outside the markers first.",
                    "托管段已被修改，请先把自定义内容移到标记之外。",
                )
            )
        if "license" in prior:
            license_path = local(root, ".kindgpt/LICENSE")
            if license_path.exists():
                if (
                    fingerprint(license_path.read_bytes().replace(b"\r\n", b"\n"))
                    != prior["license"]
                ):
                    raise ValueError(
                        tr("Locally edited file", "文件有本地修改") + f" {license_path}"
                    )
                owned.add(license_path)
            elif args.action == "status":
                raise ValueError(tr("Missing file", "文件缺失") + f" {license_path}")
        for key, expected in prior["assets"].items():
            path = local(root, ".kindgpt/progress/" + key)
            if path.exists():
                if fingerprint(path.read_bytes().replace(b"\r\n", b"\n")) != expected:
                    raise ValueError(
                        tr("Locally edited file", "文件有本地修改") + f" {path}"
                    )
                owned.add(path)
            elif args.action == "status":
                raise ValueError(tr("Missing file", "文件缺失") + f" {path}")
    elif BEGIN in original or END in original or b"<!-- kindgpt:setup -->" in original:
        raise ValueError(
            tr(
                "Existing KindGPT instructions found. Check the file first.",
                "文件里已有 KindGPT 指令，请先核对。",
            )
        )
    if args.action == "status":
        print(f"KindGPT  {dest}  {prior['lang']} / {prior['mode']}")
        return
    writes = {}
    deletes = set()
    if args.action == "remove":
        before, after = original[:start], original[stop:]
        sep = newline * prior["separator"]
        if sep and before.endswith(sep):
            before = before[: -len(sep)]
        after = after.removeprefix(newline)
        if before and after and not before.endswith(b"\n"):
            before += newline
        if not prior["created"] or before or after:
            writes[dest] = before + after
        else:
            deletes.add(dest)
        deletes.update(owned)
        deletes.add(meta)
    else:
        text = prompt(LANG, mode).strip()
        tools = mode != "compact"
        assets = {}
        license_path = local(root, ".kindgpt/LICENSE")
        if license_path.exists() and license_path not in owned:
            raise ValueError(
                tr("File already exists", "文件已存在") + f" {license_path}"
            )
        if BUNDLE:
            with zipfile.ZipFile(BUNDLE) as z:
                license_text = z.read("LICENSE")
        else:
            license_text = (ROOT / "LICENSE").read_bytes()
        writes[license_path] = license_text
        if tools:
            text = text.replace(
                "`progress/progress.py`", "`.kindgpt/progress/progress.py`"
            ).replace("`progress/panel.html`", "`.kindgpt/progress/panel.html`")
            text = text.replace(
                "`progress/README.en.md` or the installed copy of that guide",
                "`.kindgpt/progress/README.md` at the project root",
            ).replace("`progress/README.md`", "`.kindgpt/progress/README.md`")
            for key in ("progress.py", "panel.html", "README.md"):
                target = local(root, ".kindgpt/progress/" + key)
                if target.exists() and target not in owned:
                    raise ValueError(
                        tr("File already exists", "文件已存在") + f" {target}"
                    )
                content = asset(
                    "README.en.md" if LANG == "en" and key == "README.md" else key
                )
                if key == "README.md":
                    heading = (
                        "## Connect an assistant or job"
                        if LANG == "en"
                        else "## 给助手的接入方式"
                    )
                    guide = content.decode("utf-8").replace("\r\n", "\n")
                    content = (
                        guide.splitlines()[0]
                        + "\n\n"
                        + guide[guide.index(heading) :].rsplit("\n\n", 1)[0]
                        + "\n"
                    ).encode("utf-8")
                if key == "progress.py" and LANG == "en":
                    content = content.replace(
                        b'DEFAULT_LANG = "zh"', b'DEFAULT_LANG = "en"'
                    )
                assets[key] = fingerprint(content.replace(b"\r\n", b"\n"))
                writes[target] = content
        deletes.update(set(owned) - set(writes))
        block = BEGIN + b"\n" + text.replace("\r\n", "\n").encode("utf-8") + b"\n" + END
        separator = prior.get(
            "separator", 0 if not original else 1 if original.endswith(b"\n") else 2
        )
        info = {
            "file": name,
            "created": prior.get("created", not exists),
            "separator": separator,
            "lang": LANG,
            "mode": mode,
            "license": fingerprint(license_text.replace(b"\r\n", b"\n")),
            "block": fingerprint(block),
            "assets": assets,
        }
        prefix = original[:start] if prior else original + newline * separator
        suffix = original[stop:] if prior else newline
        writes[dest] = prefix + block.replace(b"\n", newline) + suffix
        writes[meta] = (json.dumps(info, indent=2, ensure_ascii=False) + "\n").encode(
            "utf-8"
        )
    writes = {p: b for p, b in writes.items() if not p.exists() or p.read_bytes() != b}
    if not writes and not deletes:
        print(tr("Already up to date.", "已是最新版本。"), dest)
        return
    if args.dry_run:
        for path in writes:
            print("+", path)
        for path in sorted(deletes):
            print("-", path)
        return
    for path, data in writes.items():
        save(path, data)
    for path in deletes:
        path.unlink()
    for folder in (meta.parent / "progress", meta.parent):
        if folder.is_dir() and not any(folder.iterdir()):
            folder.rmdir()
    for path, expected in writes.items():
        if path.read_bytes() != expected:
            raise ValueError(tr("Could not verify", "回读不一致") + f" {path}")
    if args.action == "remove":
        print(tr("Removed KindGPT from", "已卸载 KindGPT"), dest)
    else:
        print(
            tr("Installed and verified KindGPT in", "已安装并验证 KindGPT"),
            dest,
            LANG,
            mode,
        )
        print(
            tr(
                "Start a new session if your harness loads instructions at startup.",
                "如果客户端在启动时读取指令，请新建会话。",
            )
        )


def main():
    global LANG
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("action", choices=["install", "status", "remove", "export"])
    ap.add_argument(
        "--repo",
        type=Path,
        default=Path.cwd(),
        help="project root (default: current directory)",
    )
    ap.add_argument("--file", help="instruction file relative to the project root")
    ap.add_argument("--lang", choices=["en", "zh"], help="instruction language")
    ap.add_argument("--mode", choices=["text", "math", "compact"], help="default: text")
    ap.add_argument("--dry-run", action="store_true", help="list proposed changes")
    args = ap.parse_args()
    LANG = args.lang or "en"
    if args.action == "export":
        sys.stdout.buffer.write(prompt(LANG, args.mode or "text").encode("utf-8"))
    else:
        manage(args)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, RuntimeError) as error:
        sys.exit(str(error))
