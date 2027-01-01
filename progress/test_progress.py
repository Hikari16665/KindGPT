"""Run with python -m unittest discover -s progress."""

import json
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import urlopen

from progress import MARKER, Board, sample, server


class ProgressTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "中文 任务"

    def test_resume_and_archive(self):
        b = Board.create(self.root, "运行", ["训练", "检查"], total=10)
        b.update(5, metrics={"损失": 1.23}, eta="20:50")
        b.update(5, metrics={"损失": 1.22})
        b.update(status="paused", note="等待资源")
        self.assertEqual(b.data["eta"], "")
        b = Board(self.root)
        b.update(10, metrics={"损失": 1.0})
        self.assertEqual(b.data["stages"][0]["series"]["损失"], [[5, 1.22], [10, 1.0]])
        b.update(0, stage="检查", total=1)
        self.assertTrue(b.update(status="failed").is_file())
        result = b.finish("已保存", done=1)
        text = result.read_text(encoding="utf-8")
        self.assertNotIn(MARKER, text)
        self.assertIn('"status":"done"', text)
        self.assertIn(MARKER, (self.root / "index.html").read_text(encoding="utf-8"))
        with self.assertRaises(ValueError):
            b.update(1)

    def test_unknown_total(self):
        b = Board.create(self.root, "无总数")
        b.update(metrics={"速度": 10})
        b.update(metrics={"速度": 12})
        b.update(1, metrics={"速度": 15})
        stage = Board(self.root).data["stages"][0]
        self.assertIsNone(stage["total"])
        self.assertEqual(stage["series"]["速度"], [[1, 10], [2, 12], [3, 15]])

    def test_input_safety(self):
        snippet = "</script><img src=x>"
        b = Board.create(self.root, snippet, total=10)
        b.update(4, note=snippet)
        for bad in (
            {"done": -2},
            {"done": 3},
            {"done": 15},
            {"metrics": {"a": float("nan")}},
        ):
            with self.assertRaises(ValueError):
                b.update(**bad)
        with self.assertRaises(ValueError):
            Board.create(self.root, "重建")
        self.assertEqual(Board(self.root).data["title"], snippet)
        self.assertNotIn(snippet, b.snapshot().read_text(encoding="utf-8"))

    def test_stream(self):
        Board.create(self.root, "导出")
        lines = [
            {"done": 1, "total": 2, "metrics": {"帧率": 24}},
            {"done": 2, "status": "done"},
        ]
        subprocess.run(
            [
                sys.executable,
                str(Path(__file__).with_name("progress.py")),
                "feed",
                str(self.root),
            ],
            input="".join(json.dumps(x) + "\n" for x in lines),
            capture_output=True,
            text=True,
            check=True,
        )
        self.assertEqual(Board(self.root).data["status"], "done")

    def test_only_board_assets(self):
        Board.create(self.root, "隔离")
        with server(self.root) as http:
            self.assertEqual(http.server_address[0], "127.0.0.1")
            base = f"http://127.0.0.1:{http.server_port}"
            t = threading.Thread(target=http.serve_forever, daemon=True)
            t.start()
            try:
                for route, file in (("/", "index.html"), ("/state.js?v=2", "state.js")):
                    with urlopen(base + route, timeout=3) as r:
                        self.assertEqual(r.read(), (self.root / file).read_bytes())
                with self.assertRaises(HTTPError) as exc:
                    urlopen(base + "/other.log", timeout=3)
                self.assertEqual(exc.exception.code, 404)
                exc.exception.close()
            finally:
                http.shutdown()
                t.join()

    def test_thin_old_samples(self):
        points = []
        for i in range(10000):
            sample(points, i, i)
        self.assertLessEqual(len(points), 2000)
        self.assertEqual(points[0], [0, 0])
        self.assertEqual([p[0] for p in points[-1000:]], list(range(9000, 10000)))


if __name__ == "__main__":
    unittest.main()
