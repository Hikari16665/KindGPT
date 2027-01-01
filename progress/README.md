# KindGPT 实时进度面板

[English](README.en.md)

给一个任务建一张页面，让任务脚本直接上报进度。用户随时打开同一个链接，查看当前阶段、预计时间、关键事件和指标曲线。运行环境只需要 Python 3.9 或更高版本和现代浏览器。

## 先试一遍

在本目录运行 `python example.py demo`，打开输出的 `demo/index.html`。示例会用 100 万个随机点估算圆周率，每批计算后稍作停留，约 25 秒完成。再运行时请选择新的空目录。

点击阶段卡片切换曲线，用下拉菜单选择指标，拖动滑块查看历史采样点。浏览旧数据时新的记录仍会进入面板，滑到最右端即可重新跟随。回放按采样顺序进行，下载按钮导出当前所选范围的 CSV。

## 给助手的接入方式

已有面板能满足需求时直接复用。新建时让每个任务独占一个空目录，使用同一个写入进程汇总数据。第一条真实记录出现后核对标题、阶段和数值，再将入口发给用户一次。只展示必要的汇总值，避免原始日志、密钥、私人对话和外部数据链接。普通进度写进面板，关键风险、需要决策和可以释放计费资源时及时发消息。

### 命令行

在本目录运行。以下是一组示例数据，接入真实任务时替换为实际测量结果。

```sh
python progress.py init run --title "模型评测" --stages 单聊 群聊 --total 80 --unit 条
python progress.py update run --done 20 --metric "正确率（%）=85" --eta "北京时间 15:20"
python progress.py update run --done 80 --metric "正确率（%）=90" --note "单聊中有 8 条回答混淆了人物分工。"
python progress.py update run --stage 群聊 --total 50 --done 0 --note "开始核对群聊中的接话时机。"
python progress.py finish run --done 50 --metric "正确率（%）=94" --note "群聊中有 3 条误接话，结果已保存。"
```

- `--stages` 指定顺序执行的阶段。只在上一个阶段确实结束时切换到下一阶段。省略时只有一个阶段。阶段分别计数，互不累加。
- `--done` 是当前阶段已完成的累计整数，`--total` 为已知总量，未知就省略。只知道阶段时传 `--note` 即可。完成和换阶段不会补造缺失的计数。
- `--metric` 可以重复。名称中带单位，值为数字。首次采样有计数时横轴使用累计数，同一计数的值会被更新。没有计数的指标按采样顺序排列。有计数时还能切换到按阶段用时绘制的累计进度。
- `--eta` 填有依据的预计完成时间，更新时可用空字符串清除。新阶段、暂停、失败和完成会清除旧预计。卡片用时为该阶段经过的时间，含等待时间。
- `pause` 和 `fail` 记录暂停和失败，用 `update` 继续原目录。`finish` 标记任务完成并停止页面轮询。命令只记录状态，不会控制被跟踪的进程。

### 让脚本自动上报

将工具包的 `progress/` 目录加入 Python 模块路径，或在同目录使用以下写法。每隔几秒或若干批更新一次即可。原脚本保留完整日志，面板只接收摘要。

```python
from progress import Board

def evaluate(cases, check):
    board = Board.create("evaluation", "回归测试", total=len(cases), unit="条")
    print(board.root / "index.html", flush=True)
    hits = 0
    try:
        for i, case in enumerate(cases, 1):
            hits += int(check(case))
            if i % 25 == 0 or i == len(cases):
                board.update(i, metrics={"通过率（%）": 100 * hits / i})
    except Exception:
        board.update(status="failed", note="评测中断，请查看任务日志。")
        raise
    return board.finish(f"共通过 {hits} 条。")
```

恢复任务可用 `board = Board("evaluation")` 读取原状态。其他语言可将每行一个 JSON 对象的输出接到 `python progress.py feed run`。先用 `init` 创建目录，生产端每行及时刷新，字段与 `Board.update` 一致。

```jsonl
{"done":12,"total":24,"unit":"帧","metrics":{"帧率":23.8},"note":"已完成前半段渲染。"}
{"done":24,"status":"done","note":"视频已保存。"}
```

数据流结束不会自动判定任务成功。终态由任务写入。每条曲线超过 2,000 个采样点时抽稀较早记录，完整保留最近 1,000 个点。关键事件保留最近 100 条，下载的 CSV 使用面板保留的点。

## 选择查看方式

| 场景 | 入口 |
| --- | --- |
| 本地浏览器 | 打开任务目录中的 `index.html`，与 `state.js` 放在一起。可见时约每 3 秒读取一次，切回页面立即刷新。 |
| 内置浏览器或限制本地文件的宿主 | 在后台运行 `python progress.py serve run`，将打印的本机地址发给用户。只监听 `127.0.0.1`，只读面板和状态文件。 |
| 远程计算 | 通过已有授权通道将汇总数据送到用户本机的 `feed`，在本机生成页面。远程节点自己的回环地址只对该节点有效。 |
| 离线查看、任务结束 | `finish` 和 `fail` 生成单文件 `snapshot.html`，可单独复制。中途用 `python progress.py snapshot run --output report.html` 保存当前记录。 |

运行状态超过 5 分钟没有上报时，页面标明最后记录的时间。显示连接中断时保留旧数据并自动重试。记录完成后，已打开的页面保留最终结果。本机服务默认在完成或失败后再保留 120 秒，可用 `--grace` 调整。暂停或异常退出后若不再需要服务，结束对应的服务进程。

测试命令为 `python -m unittest discover -s .`。
