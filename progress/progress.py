"""KindGPT task boards. Python 3.9+, standard library only, one writer per board."""

import argparse
import json
import math
import os
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

TEMPLATE = Path(__file__).with_name("panel.html")
PREFIX = "window.kindProgress("
MARKER = "null /* kindgpt:archive */"


def encode(obj):
    # A note may include HTML, including a literal closing script tag.
    return json.dumps(
        obj, ensure_ascii=False, allow_nan=False, separators=(",", ":")
    ).replace("<", r"\u003c")


def write(path, text):
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(text, encoding="utf-8")
    os.replace(temp, path)


def sample(points, x, y):
    if points and points[-1][0] == x:
        points[-1][1] = y
    else:
        points.append([x, y])
    if len(points) > 2000:
        # Thin older history, retaining the most recent 1,000 points at full resolution.
        points[:1000] = points[:1000:2]


class Board:
    def __init__(self, directory):
        self.root = Path(directory).resolve()
        self.path = self.root / "state.js"
        self.data = json.loads(self.path.read_text(encoding="utf-8")[len(PREFIX) : -2])

    @classmethod
    def create(
        cls, directory, title, stages=None, unit="项", total=None, note="", eta=""
    ):
        root = Path(directory).resolve()
        root.mkdir(parents=True, exist_ok=True)
        if any(root.iterdir()):
            raise ValueError("请使用空目录。更新现有面板请用 update。")
        labels = stages or ["任务进度"]
        if not all(labels) or len(set(labels)) != len(labels):
            raise ValueError("阶段名称不能重复或为空")
        if total is not None and total <= 0:
            raise ValueError("总量应大于零，未知时省略")
        now = time.time()
        steps = [
            {
                "name": s,
                "unit": unit,
                "done": None,
                "total": None,
                "series": {},
                "progress": [],
            }
            for s in labels
        ]
        steps[0].update(start=now, total=total, done=0 if total else None)
        data = {
            "title": title,
            "stages": steps,
            "current": 0,
            "status": "running",
            "eta": eta,
            "updated": now,
            "events": [],
        }
        if note:
            data["events"].append([now, 0, note, "running"])
        page = TEMPLATE.read_text(encoding="utf-8")
        write(root / "state.js", PREFIX + encode(data) + ");")
        write(root / "index.html", page)
        return cls(root)

    def update(
        self,
        done=None,
        *,
        total=None,
        unit=None,
        metrics=None,
        stage=None,
        note="",
        eta=None,
        status="running",
    ):
        if status not in ("running", "paused", "failed", "done"):
            raise ValueError("未知任务状态")
        d = self.data
        if d["status"] == "done":
            raise ValueError("任务已结束，请为新任务创建独立目录")
        now = time.time()
        i = d["current"]
        s = d["stages"][i]
        advance = stage is not None and stage != s["name"]
        if advance:
            if i + 1 >= len(d["stages"]) or stage != d["stages"][i + 1]["name"]:
                raise ValueError("请按初始化时的顺序切换阶段")
            i += 1
            s = d["stages"][i]
        if status == "done" and i != len(d["stages"]) - 1:
            raise ValueError("还有未执行的阶段")
        count = s["done"] if done is None else done
        maximum = s["total"] if total is None else total
        if maximum is not None and maximum <= 0:
            raise ValueError("总量应大于零，未知时省略")
        if count is not None and (
            not isinstance(count, int)
            or count < (s["done"] or 0)
            or (maximum and count > maximum)
        ):
            raise ValueError("进度须单调递增且不超过总量")
        if metrics and not all(
            isinstance(k, str)
            and k
            and k != "__proto__"
            and isinstance(v, (int, float))
            and math.isfinite(v)
            for k, v in metrics.items()
        ):
            raise ValueError("指标需要名称和有限数值")
        if advance:
            d["stages"][i - 1]["end"] = now
            s["start"] = now
            d["eta"] = ""
        if done is not None:
            sample(s["progress"], now - s["start"], done)
        s.update(done=count, total=maximum, unit=unit or s["unit"])
        for name, value in (metrics or {}).items():
            points = s["series"].setdefault(name, [])
            # Tasks without a counter use the sample number as the x-axis.
            if not points and done is None and (count is None or not s["progress"]):
                s.setdefault("by_sample", []).append(name)
            x = count
            if name in s.get("by_sample", []):
                x = points[-1][0] + 1 if points else 1
            sample(points, x, value)
        if note:
            d["events"].append([now, i, note, status])
            d["events"] = d["events"][-100:]
        if status != "running" or d["status"] != "running":
            d["eta"] = ""
        if eta is not None and status == "running":
            d["eta"] = eta
        if status == "done":
            s["end"] = now
        d.update(status=status, updated=now, current=i)
        write(self.path, PREFIX + encode(d) + ");")
        if status in ("done", "failed"):
            return self.snapshot()

    def finish(self, note="", **fields):
        return self.update(note=note, status="done", **fields)

    def snapshot(self, output=None):
        dest = Path(output).resolve() if output else self.root / "snapshot.html"
        if dest in (self.path, self.root / "index.html"):
            raise ValueError("请将快照另存为单独的 HTML 文件")
        page = (self.root / "index.html").read_text(encoding="utf-8")
        write(dest, page.replace(MARKER, encode(self.data), 1))
        return dest


def server(root, port=0):
    class Reader(BaseHTTPRequestHandler):
        def do_GET(self):
            path = self.path.split("?")[0]
            name = {
                "/": "index.html",
                "/index.html": "index.html",
                "/state.js": "state.js",
            }.get(path)
            if (
                not name
                or self.headers.get("Host") != f"127.0.0.1:{self.server.server_port}"
            ):
                return self.send_error(404)
            content = (root / name).read_bytes()
            self.send_response(200)
            self.send_header(
                "Content-Type",
                ("text/html" if name.endswith("html") else "text/javascript")
                + "; charset=utf-8",
            )
            self.send_header("Cache-Control", "no-store")
            self.send_header("Cross-Origin-Resource-Policy", "same-origin")
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)

        def log_message(self, *args):
            pass

    return ThreadingHTTPServer(("127.0.0.1", port), Reader)


def main():
    ap = argparse.ArgumentParser(description="KindGPT 实时任务面板")
    commands = ap.add_subparsers(dest="cmd", required=True)
    for cmd, help_text in [
        ("init", "新建面板"),
        ("update", "更新或继续"),
        ("pause", "标记暂停"),
        ("fail", "记录失败"),
        ("finish", "完成并归档"),
        ("snapshot", "另存单文件快照"),
        ("serve", "只在本机提供只读页面"),
        ("feed", "从标准输入逐行读取 JSON 更新"),
    ]:
        p = commands.add_parser(cmd, help=help_text)
        p.add_argument("directory", type=Path, help="任务专用目录")
        if cmd == "init":
            p.add_argument("--title", required=True)
            p.add_argument("--stages", nargs="+")
        if cmd in ("init", "update", "pause", "fail", "finish"):
            p.add_argument("--unit", default="项" if cmd == "init" else None)
            p.add_argument("--total", type=int)
            p.add_argument("--note", default="")
            p.add_argument("--eta", default="" if cmd == "init" else None)
            if cmd != "init":
                p.add_argument("--stage")
                p.add_argument("--done", type=int)
                p.add_argument(
                    "--metric", action="append", default=[], metavar="名称=值"
                )
        if cmd == "snapshot":
            p.add_argument("--output", type=Path)
        if cmd == "serve":
            p.add_argument("--port", type=int, default=0)
            p.add_argument("--grace", type=int, default=120, help="完成后服务保留秒数")
    args = vars(ap.parse_args())
    cmd = args.pop("cmd")
    directory = args.pop("directory")
    if cmd == "init":
        board = Board.create(directory, **args)
        print(board.root / "index.html")
        return
    board = Board(directory)
    if cmd == "serve":
        with server(board.root, args["port"]) as http:
            print(f"http://127.0.0.1:{http.server_port}/", flush=True)
            http.timeout = 1
            deadline = None
            while deadline is None or time.monotonic() < deadline:
                http.handle_request()
                if Board(directory).data["status"] in ("done", "failed"):
                    if deadline is None:
                        deadline = time.monotonic() + args["grace"]
                else:
                    deadline = None
    elif cmd == "snapshot":
        print(board.snapshot(**args))
    elif cmd == "feed":
        for line in sys.stdin:
            if line.strip():
                result = board.update(**json.loads(line))
                if result:
                    print(result, flush=True)
    else:
        args["status"] = {
            "update": "running",
            "pause": "paused",
            "fail": "failed",
            "finish": "done",
        }[cmd]
        args["metrics"] = {
            key: float(value)
            for key, value in (raw.rsplit("=", 1) for raw in args.pop("metric"))
        }
        result = board.update(**args)
        if result:
            print(result)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, TypeError) as error:
        sys.exit(str(error))
