"""Compile one KindGPT prompt, with an optional 4-character color font."""

import argparse
import base64
import json
import sys
import zlib
from pathlib import Path

from font import ARROWS, make_font
from slots import choose, inventory, point, reserve

HERE = Path(__file__).resolve().parent
BEGIN = "<!-- kindgpt:setup -->"
END = "<!-- /kindgpt:setup -->"


def replace_once(text, rules):
    if (
        text.count(BEGIN) != 1
        or text.count(END) != 1
        or text.index(BEGIN) >= text.index(END)
    ):
        raise ValueError("没有唯一的待配置段落，文件可能已定稿。")
    return text.split(BEGIN)[0] + rules + text.split(END)[1]


def apply_once(dest, rules):
    """Write the chosen rules once, then verify the saved prompt before reporting."""
    if not rules.strip() or BEGIN in rules or END in rules:
        raise ValueError("定稿规则为空或仍含安装标记。")
    original = dest.read_bytes()
    new = replace_once(original.decode("utf-8"), rules.strip()).encode("utf-8")
    if dest.read_bytes() != original:
        raise RuntimeError("配置在设置期间发生变化，请重新读取目标。")
    dest.write_bytes(new)
    if dest.read_bytes() != new:
        raise RuntimeError("回读与定稿不一致，未能确认设置完成。")


def report_rules(mode, codes=None):
    if mode == "text":
        return "报告使用普通字符 ↑ 和 ↓，配合「轻微改善」「明显改善」「轻微退步」「严重退步」等文字说明幅度。"
    items = []
    for i, (_, label, direction, color) in enumerate(ARROWS):
        if mode == "math":
            symbol = r"\uparrow" if direction == "↑" else r"\downarrow"
            token = r"$\footnotesize\textcolor{" + color + "}{" + symbol + "}$"
        else:
            token = chr(codes[i])
        items.append(label + "用 `" + token + "`")
    prefix = (
        "报告直接使用下列行内公式"
        if mode == "math"
        else "报告直接复制以下单个字符（括号内是编号，仅供辨认）"
    )
    if mode == "font":
        items = [s + f"（U+{cp:04X}）" for s, cp in zip(items, codes)]
    tail = "。实际回复省略反引号和编号。"
    if mode == "math":
        tail += (
            r"余量充足时可用 `$\footnotesize\textcolor{#B7F7BF}{\text{余量充足}}$`。"
        )
    return prefix + "，" + "，".join(items) + tail


def assets(codes):
    ident = zlib.crc32(",".join(map(str, codes)).encode())
    family = f"KindArrows{ident:08X}"
    data = make_font(codes, family)
    entries = [
        {
            "key": k,
            "label": label,
            "direction": d,
            "color": c,
            "code": f"U+{cp:04X}",
            "char": chr(cp),
        }
        for (k, label, d, c), cp in zip(ARROWS, codes)
    ]
    manifest = {"family": family, "file": "KindGPT-Arrows.ttf", "arrows": entries}
    css = (
        "@font-face {\n  font-family: '"
        + family
        + "';\n  src: url('KindGPT-Arrows.ttf') format('truetype');\n"
        "  unicode-range: " + ", ".join(x["code"] for x in entries) + ";\n}\n"
        ".kindgpt-arrow { font-family: '"
        + family
        + "'; font-style: normal; font-weight: 400; "
        "font-size: 1em; line-height: inherit; }\n"
    )
    # The offline proof embeds exactly the bytes delivered to the host.
    inline = css.replace(
        "url('KindGPT-Arrows.ttf')",
        "url('data:font/ttf;base64," + base64.b64encode(data).decode() + "')",
    )
    html = (
        (HERE / "specimen.html")
        .read_text(encoding="utf-8")
        .replace("/* FONT */", inline)
    )
    for e in entries:
        html = html.replace("@" + e["key"] + "@", e["char"]).replace(
            "%" + e["key"] + "%", e["code"]
        )
    html = html.replace("@SIZE@", str(len(data))).replace("@FAMILY@", family)
    marks = [[e["char"], e["label"]] for e in entries]
    js = (
        (HERE / "decorate.mjs")
        .read_text(encoding="utf-8")
        .replace("[/* MARKS */]", json.dumps(marks, ensure_ascii=True))
    )
    return {
        "KindGPT-Arrows.ttf": data,
        "arrows.mjs": js,
        "arrows.json": json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        "arrows.css": css,
        "preview.html": html,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--mode", choices=["font", "math", "text"])
    group.add_argument(
        "--apply",
        type=Path,
        metavar="PROMPT",
        help="用输出目录中已定稿的规则替换目标提示词的待配置段",
    )
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument(
        "--font",
        type=Path,
        action="append",
        default=[],
        help="额外的宿主字体文件或目录，可重复",
    )
    parser.add_argument(
        "--reserve",
        action="append",
        default=[],
        help="保留编号或区间，如 U+F4000-F40FF",
    )
    parser.add_argument(
        "--codes",
        nargs=4,
        type=point,
        metavar="HEX",
        help="依次指定绿、蓝、红、黄四个编号",
    )
    parser.add_argument("--bmp", action="store_true", help="仅使用 U+E000 至 U+F8FF")
    args = parser.parse_args()
    out = args.out
    source = HERE.parent / "KindGPT.md"
    if args.apply:
        dest = args.apply
        if dest.samefile(source):
            raise ValueError("通用源模板保持不变。请选择目标系统提示词的副本。")
        apply_once(dest, (out / "rules.md").read_text(encoding="utf-8"))
        print(f"配置已写入并回读核对，首次设置段已移除。目标文件 {dest}")
        return
    files = {}
    codes = None
    if args.mode == "font":
        used = inventory(args.font)
        for r in args.reserve:
            used.update(reserve(r))
        codes = choose(used, args.codes, args.bmp)
        files = assets(codes)
    rules = report_rules(args.mode, codes)
    files["KindGPT.md"] = replace_once(source.read_text(encoding="utf-8"), rules)
    files["rules.md"] = rules + "\n"
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()):
        raise ValueError("请指定空输出目录，避免混用不同版本的字体和提示词。")
    for name, content in files.items():
        (out / name).write_bytes(
            content if isinstance(content, bytes) else content.encode("utf-8")
        )
    if codes:
        print(
            " ".join(f"U+{cp:04X}" for cp in codes),
            len(files["KindGPT-Arrows.ttf"]),
            "bytes",
        )
    print(out / "KindGPT.md")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError, ImportError) as error:
        sys.exit(str(error))
