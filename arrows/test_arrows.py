"""Run with python -m unittest discover -s arrows."""

import sys
import tempfile
import unittest
from io import BytesIO
from pathlib import Path
from unittest.mock import patch

from font import ARROWS, make_font
from fontTools.ttLib import TTCollection, TTFont
from slots import choose, coverage, inventory, reserve

from build import BEGIN, END, HERE, apply_once, assets, main, replace_once, report_rules


class ArrowTests(unittest.TestCase):
    def test_cmap_and_palette(self):
        for cp in [
            choose(set()),
            choose(set(), bmp=True),
            [0x10FABA, 0xF4000, 0xE008, 0xF0024],
        ]:
            font = TTFont(BytesIO(make_font(cp, "KindTest")))
            cm = font.getBestCmap()
            self.assertEqual(set(cm), set(cp))
            self.assertNotIn(ord("↑"), cm)
            colors = font["CPAL"].palettes[0]
            self.assertEqual(len(colors), 4)
            self.assertEqual(font["COLR"].version, 0)
            for num, (_, _, direction, hex_color) in zip(cp, ARROWS):
                (layer,) = font["COLR"].ColorLayers[cm[num]]
                rgba = colors[layer.colorID]
                self.assertEqual(
                    bytes([rgba.red, rgba.green, rgba.blue]),
                    bytes.fromhex(hex_color[1:]),
                )
                self.assertEqual(rgba.alpha, 255)
                coords = font["glyf"][layer.name].coordinates
                self.assertEqual(coords[0][1] > 355, direction == "↑")

    def test_dont_overwrite(self):
        used = reserve("U+F4000-F4004,U+10FFFD")
        self.assertEqual(choose(used)[0], 0xF4005)
        with self.assertRaises(ValueError):
            choose(used, [0xF4000, 0xF4008, 0xF4009, 0xF400A])
        for bad in [0x2191, 0xFFFFE, 0xFFFFF, 0x10FFFE, 0x10FFFF, 0xD800, 0xE012]:
            with self.assertRaises(ValueError):
                choose(set(), [0xE010, 0xE011, 0xE012, bad])
        with self.assertRaises(ValueError):
            choose(reserve("E000-F8FF"), bmp=True)
        with self.assertRaises(ValueError):
            choose(reserve("0-10FFFF"))

    def test_collection_and_woff2(self):
        with tempfile.TemporaryDirectory() as d:
            bundle = TTCollection()
            bundle.fonts = [
                TTFont(BytesIO(make_font(list(range(i, i + 4)), f"Kind{i}")))
                for i in (0xF4000, 0xF4004)
            ]
            path = Path(d) / "host.ttc"
            bundle.save(path)
            self.assertEqual(coverage(path), set(range(0xF4000, 0xF4008)))
            face = bundle.fonts[0]
            face.flavor = "woff2"
            web = Path(d) / "host.woff2"
            face.save(web)
            self.assertEqual(coverage(web), set(range(0xF4000, 0xF4004)))
            self.assertTrue(choose(inventory([Path(d)]))[0] >= 0xF4008)

    def test_prompt_and_assets_share_only_four_codes(self):
        codes = [0xE0B1, 0xE0B3, 0xF400B, 0x100004]
        kit = assets(codes)
        p = report_rules("font", codes)
        for cp in codes:
            char = chr(cp)
            self.assertIn(char, p)
            self.assertIn(char, kit["arrows.json"])
            self.assertIn(char, kit["preview.html"])
            self.assertIn(f"U+{cp:04X}", kit["arrows.css"])
        self.assertNotIn("/* MARKS */", kit["arrows.mjs"])

    def test_fixed_shapes_after_remap(self):
        a, b = [
            TTFont(BytesIO(assets(c)["KindGPT-Arrows.ttf"]))
            for c in ([0xF4000 + i for i in range(4)], [0xE150 + i for i in range(4)])
        ]
        for tag in ("glyf", "COLR", "CPAL"):
            self.assertEqual(a.getTableData(tag), b.getTableData(tag))
        self.assertNotEqual(a.getBestCmap(), b.getBestCmap())

    def test_windows_and_mac_font_directory_fixtures(self):
        with (
            tempfile.TemporaryDirectory() as d,
            patch("slots.shutil.which", return_value=None),
        ):
            root = Path(d)
            codes = [0xF4000 + i for i in range(4)]
            file = root / "Library/Fonts/Icons.ttf"
            file.parent.mkdir(parents=True)
            file.write_bytes(make_font(codes, "Host"))
            with (
                patch("slots.sys.platform", "darwin"),
                patch("slots.Path.home", return_value=root),
            ):
                self.assertTrue(set(codes).issubset(inventory([])))
            with (
                patch("slots.sys.platform", "win32"),
                patch("slots.windows_fonts", return_value=[file.parent, file]),
            ):
                self.assertTrue(set(codes).issubset(inventory([])))

    def test_install_prompt_is_one_time(self):
        source = (HERE.parent / "KindGPT.md").read_text(encoding="utf-8")
        setup = source.split(BEGIN)[1].split(END)[0]
        for cue in (
            "主助手先通知",
            "交给一位子代理",
            "设置并保存",
            "主助手核实后通知一次",
            "刷新页面",
            "重启",
            "新建会话",
            "即时生效",
        ):
            self.assertIn(cue, setup)
        for mode in ("math", "text", "font"):
            rules = report_rules(mode, choose(set()))
            final = replace_once(source, rules)
            self.assertIn(rules, final)
            for cue in (
                BEGIN,
                END,
                "KindGPT 首次设置",
                "KindGPT 已设置完成",
                "主助手先通知",
            ):
                self.assertNotIn(cue, final)

    def test_do_not_report_success_on_invalid_setup(self):
        with tempfile.TemporaryDirectory() as d:
            target = Path(d) / "settings.md"
            source = (BEGIN + "setup" + END).encode()
            target.write_bytes(source)
            for bad in ("", "  ", BEGIN, END):
                with self.assertRaises(ValueError):
                    apply_once(target, bad)
                self.assertEqual(target.read_bytes(), source)
            with (
                patch.object(Path, "write_bytes", return_value=0),
                self.assertRaisesRegex(RuntimeError, "回读"),
            ):
                apply_once(target, report_rules("math"))
            self.assertEqual(target.read_bytes(), source)

    def test_apply_once_no_scan(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            target = root / "my.md"
            target.write_bytes(
                ("before\r\n" + BEGIN + "setup" + END + "\r\nafter").encode()
            )
            with patch(
                "build.inventory", side_effect=AssertionError("unexpected scan")
            ):
                for mode in ["text", "math"]:
                    with patch.object(
                        sys,
                        "argv",
                        ["build", "--mode", mode, "--out", str(root / mode)],
                    ):
                        main()
                    result = (root / mode / "KindGPT.md").read_text(encoding="utf-8")
                    self.assertNotIn(BEGIN, result)
                    self.assertNotIn(END, result)
                    self.assertNotIn("U+F4000", result)
                with patch.object(
                    sys,
                    "argv",
                    ["build", "--apply", str(target), "--out", str(root / "math")],
                ):
                    main()
                    expected = "before\r\n" + report_rules("math") + "\r\nafter"
                    self.assertEqual(target.read_bytes(), expected.encode())
                    with self.assertRaises(ValueError):
                        main()
                    self.assertEqual(target.read_bytes(), expected.encode())
            with self.assertRaises(ValueError):
                replace_once(BEGIN + END + BEGIN + END, "x")
