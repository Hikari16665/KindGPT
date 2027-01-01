"""Build the offline installer and ready-to-paste prompts from a local checkout."""

import argparse
import sys
import zipfile
from pathlib import Path

from kindgpt import ROOT, prompt


def build(out, fonts=False):
    sys.path.insert(0, str(ROOT / "arrows"))
    from build import assets, compile_prompt, report_rules

    out.mkdir(parents=True, exist_ok=True)
    installer = out / "KindGPT.pyz"
    with zipfile.ZipFile(installer, "w", compression=zipfile.ZIP_DEFLATED) as z:
        z.write(ROOT / "kindgpt.py", "__main__.py")
        z.write(ROOT / "LICENSE", "LICENSE")
        for name in ("progress.py", "panel.html", "README.md", "README.en.md"):
            z.write(ROOT / "progress" / name, f"progress/{name}")
        for lang in ("zh", "en"):
            for mode in ("compact", "text", "math"):
                text = prompt(lang, mode)
                z.writestr(f"prompts/{lang}/{mode}.md", text)
                base = out / "en" if lang == "en" else out
                dest = base / mode
                dest.mkdir(parents=True, exist_ok=True)
                (dest / "KindGPT.md").write_text(text, encoding="utf-8")
                if mode != "compact":
                    (dest / "rules.md").write_text(
                        report_rules(mode, lang=lang) + "\n", encoding="utf-8"
                    )
    if fonts:
        from slots import choose, inventory

        codes = choose(inventory([]))
        for lang, base in (("zh", out), ("en", out / "en")):
            folder = base / "font"
            folder.mkdir(parents=True, exist_ok=True)
            files = assets(codes, lang)
            files["KindGPT.md"] = compile_prompt(lang, "font", codes)
            files["rules.md"] = report_rules("font", codes, lang) + "\n"
            for name, content in files.items():
                (folder / name).write_bytes(
                    content if isinstance(content, bytes) else content.encode("utf-8")
                )
    return installer


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "build")
    parser.add_argument(
        "--fonts",
        action="store_true",
        help="also generate font samples on this machine",
    )
    opts = parser.parse_args()
    print(build(opts.out, opts.fonts))
