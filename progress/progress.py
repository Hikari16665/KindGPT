"""KindGPT task boards. Python 3.9+, standard library only, one writer per board."""

import argparse
import json
import math
import os
import re
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

DEFAULT_LANG = "zh"
LABELS = {
    "locale": ["zh-CN", "en-US"],
    "title": ["任务进度", "Task progress"],
    "theme": ["切换明暗主题", "Toggle color theme"],
    "loading": ["正在读取进度", "Loading progress"],
    "stage": ["选择阶段", "Choose a stage"],
    "trend": ["变化趋势", "Trend"],
    "choose": ["选择指标", "Select a metric"],
    "latest": ["最近 50 点", "Last 50"],
    "csv": ["导出当前曲线 CSV", "Download this series as CSV"],
    "chart": ["指标曲线", "Metric history"],
    "scrub": ["回看采样点", "Review samples"],
    "events": ["关键进展", "Milestones"],
    "done": ["已完成", "Complete"],
    "running": ["进行中", "Running"],
    "paused": ["已暂停", "Paused"],
    "failed": ["出错", "Failed"],
    "waiting": ["待开始", "Pending"],
    "hour": [" 小时 ", " h "],
    "minutes": [" 分 ", " min "],
    "minute": [" 分", " min"],
    "seconds": [" 秒", " s"],
    "wait": ["等待前一阶段完成", "Waiting for the previous stage"],
    "duration": ["用时 ", "Elapsed "],
    "started": ["开始于 ", "Started "],
    "empty": ["还没有阶段记录", "No milestones yet"],
    "less": ["收起记录", "Show fewer"],
    "more": ["查看全部记录", "Show all"],
    "eta": ["预计 ", "ETA "],
    "updated": ["更新于 ", "Updated "],
    "snapshot": ["历史快照", "Snapshot"],
    "stopped": ["更新结束", "Final"],
    "refresh": ["自动更新", "Live"],
    "archive": [
        "独立快照，回放按采样顺序进行",
        "Offline snapshot, replay follows sample order",
    ],
    "local": [
        "本地只读面板，最近更新来自任务本身",
        "Local read-only view of reported progress",
    ],
    "zone": ["时区 ", "Time zone "],
    "total": ["累计完成", "Completed"],
    "none": ["本阶段没有数值记录。", "No measurements in this stage."],
    "first": [
        "等待任务上报第一组数值，关键进展会单独记录。",
        "Waiting for the first measurement. Milestones appear separately.",
    ],
    "elapsed": ["阶段用时（秒）", "Stage time (s)"],
    "sample": ["采样序号", "Sample number"],
    "play": ["回放", "Replay"],
    "pause": ["暂停", "Pause"],
    "horizontal": ["，横轴为", ", horizontal axis "],
    "count": ["，共 ", ", "],
    "samples": [" 个采样点", " samples"],
    "number": ["第 ", "Sample "],
    "suffix": [" 次采样", ""],
    "time": ["阶段用时 ", "Elapsed "],
    "stale": ["已有 ", "No new data for "],
    "quiet": [
        " 分钟没有新记录，以下为最近上报的进度。",
        " minutes. Showing the last report.",
    ],
    "disconnect": [
        "连接已中断，保留上次记录。恢复连接后会自动更新。",
        "Connection lost. Keeping the last report and retrying.",
    ],
    "missing": [
        "暂时无法读取进度。请检查面板目录中的 state.js，或使用本机只读地址。",
        "Unable to load progress. Keep state.js next to this page or use the local server.",
    ],
    "comma": ["，", ", "],
}


def template(lang):
    if lang not in ("zh", "en"):
        raise ValueError("Expected zh or en")
    return re.sub(
        r"@@(\w+)@@",
        lambda m: LABELS[m[1]][lang == "en"],
        TEMPLATE.read_text(encoding="utf-8"),
    )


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
        cls,
        directory,
        title,
        stages=None,
        unit=None,
        total=None,
        note="",
        eta="",
        lang=DEFAULT_LANG,
    ):
        unit = unit or ("items" if lang == "en" else "项")
        root = Path(directory).resolve()
        root.mkdir(parents=True, exist_ok=True)
        if any(root.iterdir()):
            raise ValueError(
                "Use an empty directory or use update to resume an existing board."
                if lang == "en"
                else "请使用空目录。更新现有面板请用 update。"
            )
        labels = stages or ["Progress" if lang == "en" else "任务进度"]
        if not all(labels) or len(set(labels)) != len(labels):
            raise ValueError(
                "Stage names must be unique and nonempty."
                if lang == "en"
                else "阶段名称不能重复或为空"
            )
        if total is not None and total <= 0:
            raise ValueError(
                "Use a positive total or omit it."
                if lang == "en"
                else "总量应大于零，未知时省略"
            )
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
            "lang": lang,
            "stages": steps,
            "current": 0,
            "status": "running",
            "eta": eta,
            "updated": now,
            "events": [],
        }
        if note:
            data["events"].append([now, 0, note, "running"])
        page = template(lang)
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
            raise ValueError(
                "Unknown task state."
                if self.data.get("lang", DEFAULT_LANG) == "en"
                else "未知任务状态"
            )
        d = self.data
        if d["status"] == "done":
            raise ValueError(
                "This run is complete. Use a new directory for a new run."
                if self.data.get("lang", DEFAULT_LANG) == "en"
                else "任务已结束，请为新任务创建独立目录"
            )
        now = time.time()
        i = d["current"]
        s = d["stages"][i]
        advance = stage is not None and stage != s["name"]
        if advance:
            if i + 1 >= len(d["stages"]) or stage != d["stages"][i + 1]["name"]:
                raise ValueError(
                    "Advance to the next planned stage."
                    if self.data.get("lang", DEFAULT_LANG) == "en"
                    else "请按初始化时的顺序切换阶段"
                )
            i += 1
            s = d["stages"][i]
        if status == "done" and i != len(d["stages"]) - 1:
            raise ValueError(
                "There are pending stages."
                if self.data.get("lang", DEFAULT_LANG) == "en"
                else "还有未执行的阶段"
            )
        count = s["done"] if done is None else done
        maximum = s["total"] if total is None else total
        if maximum is not None and maximum <= 0:
            raise ValueError(
                "Use a positive total or omit it."
                if self.data.get("lang", DEFAULT_LANG) == "en"
                else "总量应大于零，未知时省略"
            )
        if count is not None and (
            not isinstance(count, int)
            or count < (s["done"] or 0)
            or (maximum and count > maximum)
        ):
            raise ValueError(
                "Counts must be nondecreasing and within the total."
                if self.data.get("lang", DEFAULT_LANG) == "en"
                else "进度须单调递增且不超过总量"
            )
        if metrics and not all(
            isinstance(k, str)
            and k
            and k != "__proto__"
            and isinstance(v, (int, float))
            and math.isfinite(v)
            for k, v in metrics.items()
        ):
            raise ValueError(
                "Each metric needs a name and a finite value."
                if self.data.get("lang", DEFAULT_LANG) == "en"
                else "指标需要名称和有限数值"
            )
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
            raise ValueError(
                "Use a separate HTML file for the snapshot."
                if self.data.get("lang", DEFAULT_LANG) == "en"
                else "请将快照另存为单独的 HTML 文件"
            )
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
    en = (
        sys.argv[sys.argv.index("--lang") + 1] == "en"
        if "--lang" in sys.argv[:-1]
        else DEFAULT_LANG == "en"
    )
    ap = argparse.ArgumentParser(
        description=("KindGPT live task board" if en else "KindGPT 实时任务面板")
    )
    commands = ap.add_subparsers(dest="cmd", required=True)
    for cmd, help_text in [
        ("init", ("create a board" if en else "新建面板")),
        ("update", ("update or resume" if en else "更新或继续")),
        ("pause", ("record a pause" if en else "标记暂停")),
        ("fail", ("record a failure" if en else "记录失败")),
        ("finish", ("finish and archive" if en else "完成并归档")),
        ("snapshot", ("save an offline snapshot" if en else "另存单文件快照")),
        ("serve", ("serve on loopback only" if en else "只在本机提供只读页面")),
        (
            "feed",
            (
                "read one JSON update per line from stdin"
                if en
                else "从标准输入逐行读取 JSON 更新"
            ),
        ),
    ]:
        p = commands.add_parser(cmd, help=help_text)
        p.add_argument(
            "directory",
            type=Path,
            help=("dedicated run directory" if en else "任务专用目录"),
        )
        if cmd == "init":
            p.add_argument("--lang", choices=["zh", "en"], default=DEFAULT_LANG)
            p.add_argument("--title", required=True)
            p.add_argument("--stages", nargs="+")
        if cmd in ("init", "update", "pause", "fail", "finish"):
            p.add_argument("--unit", default=None)
            p.add_argument("--total", type=int)
            p.add_argument("--note", default="")
            p.add_argument("--eta", default="" if cmd == "init" else None)
            if cmd != "init":
                p.add_argument("--stage")
                p.add_argument("--done", type=int)
                p.add_argument(
                    "--metric",
                    action="append",
                    default=[],
                    metavar=("NAME=VALUE" if en else "名称=值"),
                )
        if cmd == "snapshot":
            p.add_argument("--output", type=Path)
        if cmd == "serve":
            p.add_argument("--port", type=int, default=0)
            p.add_argument(
                "--grace",
                type=int,
                default=120,
                help=(
                    "seconds to keep serving after completion"
                    if en
                    else "完成后服务保留秒数"
                ),
            )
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
