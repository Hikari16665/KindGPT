# KindGPT live progress board

Give a job one page. The worker posts its stage, measurements and milestones. Readers can return to the same link without searching chat history. The board uses Python 3.9+ and a modern browser, with no third-party runtime dependencies.

## Try it

From the full package's `progress` directory, run `python example.py demo --lang en` and open the printed `demo/index.html` path. The example estimates pi from one million random points. It waits briefly between batches so you can watch the updates. It takes about 25 seconds. Use an empty directory for each new run.

Click a stage to change the view. Select a metric, scrub through samples or replay them in order. Incoming data updates the live status while you review a historical sample. Drag to the right edge to follow new samples again. Download exports the displayed range as CSV.

## Connect an assistant or job

Reuse an existing dashboard when possible. Otherwise give each task a dedicated directory and a single writer. Check the title, stage and first real measurement before sharing the link once. Publish only the necessary summaries. Keep raw logs, secrets, private messages and external data links out of the board. Put routine updates on the page. Alert the user to risks, decisions and billable resources they can release.

### Command line

Run these examples inside the toolkit directory. A repository installation puts it in `.kindgpt/progress`. Substitute real measurements for this sample data.

```sh
python progress.py init run --lang en --title "Model evaluation" --stages Direct Group --total 80 --unit messages
python progress.py update run --done 20 --metric "Accuracy (%)=85" --eta "3:20 pm UTC"
python progress.py update run --done 80 --metric "Accuracy (%)=90" --note "Eight replies mixed up who was responsible."
python progress.py update run --stage Group --total 50 --done 0 --note "Checking when to reply."
python progress.py finish run --done 50 --metric "Accuracy (%)=94" --note "Three unnecessary replies. Results saved."
```

- `--stages` defines an ordered sequence. Advance only after finishing the previous stage. Each has independent counters. Omit it for a single stage.
- `--done` is a cumulative integer for the current stage. Omit `--total` when unknown. If all you know is the stage, pass `--note` alone. Advancing or finishing never fills in missing counts.
- Repeat `--metric` for multiple numeric series. Include units in the name. Series with counts use the count as their horizontal axis. Repeated counts update that point. Series started without counts use sample order. Counts also produce a completion chart against elapsed stage time.
- `--eta` takes a credible completion estimate. Clear it with an empty string. A new stage, pause, failure or completion clears the previous estimate. Elapsed time includes waiting.
- Use `pause` or `fail` to record interruptions. Use `update` to resume. Use `finish` to mark completion and stop polling. These commands record the state of the job. They do not control it.

### Python callbacks and streams

Add the toolkit's `progress` directory to the module search path or run next to `progress.py`. Update every few seconds or batches. Keep the original logs with the job.

```python
from progress import Board

def evaluate(cases, check):
    board = Board.create("evaluation", "Regression tests", lang="en", total=len(cases), unit="cases")
    print(board.root / "index.html", flush=True)
    hits = 0
    try:
        for i, case in enumerate(cases, 1):
            hits += int(check(case))
            if i % 25 == 0 or i == len(cases):
                board.update(i, metrics={"Pass rate (%)": 100 * hits / i})
    except Exception:
        board.update(status="failed", note="Evaluation stopped. See the job log.")
        raise
    return board.finish(f"{hits} cases passed.")
```

Resume with `board = Board("evaluation")`. Other languages can pipe newline-delimited JSON into `python progress.py feed run` after creating the board with `init`. Flush each line. Fields match `Board.update`.

```jsonl
{"done":12,"total":24,"unit":"frames","metrics":{"FPS":23.8},"note":"Half the frames are ready."}
{"done":24,"status":"done","note":"Video saved."}
```

End of input alone does not indicate success. Send a final status explicitly. Above 2,000 points per series, the board thins older samples while retaining the most recent 1,000. It keeps the latest 100 events. CSV uses the retained points.

## Viewing options

| Environment | How to view |
| --- | --- |
| Local browser | Open `index.html` next to `state.js`. The visible tab reads progress about every three seconds and refreshes when you return. |
| Embedded browser or restricted local files | Run `python progress.py serve run` in the background. Share the printed loopback URL. The server binds to `127.0.0.1` and serves only the board and its data. |
| Remote worker | Send summaries through an authorized channel to a local `feed` process on the reader's machine. A remote loopback URL only works on that remote machine. |
| Offline viewing | `finish` and `fail` write a portable `snapshot.html`. To capture an interim view, use `python progress.py snapshot run --output report.html`. |

After five minutes without an update, a running board flags stale data. A disconnected board retains its last report and retries. The open page keeps the final result. By default the server exits 120 seconds after completion or failure. Set `--grace` to change this. Stop an unneeded server after an interrupted job.

Run tests from the full toolkit directory with `python -m unittest discover -s .`.
