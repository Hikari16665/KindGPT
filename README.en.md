<h1 align="center"><img src="assets/kindgpt.svg" alt="KindGPT" width="100%"></h1>

[简体中文](README.md) / English

KindGPT gives an AI assistant a consistent way to collaborate. It keeps routine progress on one page, protects the user's work environment and writes for the intended reader. English and Chinese instructions both follow the user's preferred conversation language.

## Install with one message

Send this sentence to the assistant working in your target project.

> Fetch https://github.com/Hikari16665/KindGPT and install the English version in this project now, preserve the existing instructions, verify the installation, and if Git fails, fetch the source ZIP yourself before asking me to download it as a last resort.

### Instructions for the assistant

1. Remember the original project root and identify the project instruction file your harness reads. Download into a temporary directory outside the project.
2. Fetch the [automatic installer](https://raw.githubusercontent.com/Hikari16665/KindGPT/main/install.py) and run `python install.py --lang en --repo "<target project root>"`. It tries a shallow clone of main, falls back to the [source ZIP](https://github.com/Hikari16665/KindGPT/archive/refs/heads/main.zip), installs the prompt, verifies the files and cleans up its temporary checkout. Add `--file` with a project-relative path for a specific instruction file.
3. If you already cloned or extracted the source, run `python kindgpt.py install --lang en --repo "<target project root>"` from the checkout without downloading again. If fetching the standalone script fails, still try Git and the ZIP. Give the user the ZIP link only after both retrieval methods fail. When they provide the archive, continue with installation.
4. Report the verified location and any necessary activation step. If Python is unavailable but the project instructions are writable, merge `compact/en.md` into them and read the result back. For a read-only host, return the paste-ready prompt. If the files were only downloaded, explain what prevented installation.

### Offline installation

Place the release's `KindGPT.pyz` in your project root and run this command with Python 3.10+.

```sh
python KindGPT.pyz install --lang en
```

From a source checkout, run `python kindgpt.py install --lang en --repo ../my-project` with the target project path. Run `python package.py` to create `build/KindGPT.pyz` for another computer. The offline installer needs no network access or third-party packages. On some systems use `python3` or `py -3`.

### Choose how your harness reads instructions

| What the harness supports | Command or file |
| --- | --- |
| Project instructions | `python KindGPT.pyz install --lang en` |
| A specific project file | `python KindGPT.pyz install --lang en --file GEMINI.md` |
| Confirmed inline color math | `python KindGPT.pyz install --lang en --mode math` |
| A short instruction field | `python KindGPT.pyz export --mode compact --lang en` or [copy the short prompt](compact/en.md) |
| A custom prompt box | `python KindGPT.pyz export --lang en` or copy `build/en/text/KindGPT.md` from the full package |
| Chat only | Paste the exported text at the start of the conversation. Its scope is that conversation. |

The installer recognizes `AGENTS.override.md`, `AGENTS.md`, `GEMINI.md`, `CLAUDE.md` and `.github/copilot-instructions.md`. It uses the one existing file or creates `AGENTS.md` if none exists. When multiple candidates exist, choose one with `--file`. Use a project-relative UTF-8 Markdown, MDC or text file. Existing front matter stays intact. If your host requires its own activation metadata, point to a rule it already loads. There is no shared settings API across all harnesses.

The installer appends a marked block and records its location in `.kindgpt/install.json`. Text and math modes also install the local board in `.kindgpt/progress/`. Compact mode skips the dashboard. Both installations preserve the license in `.kindgpt/LICENSE`. Keep these files together for updates. The command leaves account settings, global instructions, Git and system fonts alone.

### Verify, update or remove

```sh
python KindGPT.pyz install --lang en --dry-run
python KindGPT.pyz status
python KindGPT.pyz install --lang zh
python KindGPT.pyz remove
```

Run the installer again to update. Omitted options keep the installed language and mode. Put your own rules outside the markers. If the managed block or a bundled tool was edited, the installer stops before replacing it. Move those edits to a separate location first. Remove before switching to a different instruction file. Removal retains unrelated content.

`status` checks files on disk. Start a new session if your harness reads instructions at startup. Ask it which project rules it loaded and where the progress tools are. For a host that only accepts text, copy the output of `export` into its instruction field and save there.

## Optional first-time setup

The [editable English template](KindGPT.en.md) is for hosts that can configure their own instructions. Use it instead of the finished repository block when you want a one-time choice of rendering mode. Preserve existing project rules.

The lead assistant explains setup and timing. When delegation is available, one agent configures the display and reports back. The lead verifies the saved result, then tells the user whether it is active or needs a reload, restart or new session. The saved copy retains only the selected rules. The repository command already selects a finished mode and skips this setup.

## What changes in daily use

**Writing for a reader.** Ask in your preferred language for an update to a README written in another language. The assistant explains the change in your language and follows the existing document's language, style and interface labels. Editorial notes stay out of published copy.

**Long tasks.** Training runs, evaluations, renders and batch jobs can reuse an existing view or the [live board](progress/README.en.md). A worker sends measurements directly to the page. Switch stages, inspect a sample, replay history or download CSV. Keep the final snapshot offline. Chat carries meaningful changes, decisions, delays and notices about releasing billed resources. A text-only host can use milestone messages.

**Deadlines.** Say when you need the result. The assistant estimates what can be ready in time and updates you if the schedule changes.

| Request | Expected response |
| --- | --- |
| “Have two agents check this independently.” | Divide the work and verify the combined findings when delegation is available. |
| “Assess this in depth.” | Check evidence, alternatives and counterexamples. |
| “Make the first version quickly.” | Deliver the useful core early and parallelize independent steps. |
| “Give this a thorough final pass.” | Check real usage, details and remaining risks. |

**Shared machines.** By default the assistant leaves room for foreground apps. It can use more resources when that helps the requested outcome. Specify constraints such as “Leave me 8 GB of VRAM.” Asking for a time estimate alone does not change resource allocation. Before heavy work it describes the checks. Afterwards it reports what it checked and how it will allocate resources. It checks application-level totals only if needed, without collecting the contents of your windows.

**Color cues.** Green and blue up arrows indicate clear and slight improvement. Red and yellow down arrows indicate major and slight regressions. Labels retain their meaning without color. Choose inline math, a scoped four-glyph font of about 1 KB, or plain text. See [font setup](arrows/README.en.md) for private-use allocation, reserved ranges and local loading.

## Find a section

| Task | Sections in the English prompt |
| --- | --- |
| Answers, research and comparisons | Choose the language, Lead with what matters, Make each sentence count |
| Urgent work | Report progress |
| Training, inference, builds and rendering | Match effort to the task, Check resources transparently |
| Background work and testing | Let the user keep working, Isolate tests and screenshots, Make progress easy to check |
| Development, review and commits | Engineering and Git, Identity and attribution |
| Documentation and public copy | Choose the language, Public writing and external communication |
| Evaluation and resource reports | Data and status |

The prompt guides the assistant's behavior. Desktop isolation, background browsing, monitoring, delegation and Git operations depend on the host's tools and permissions.

## License

[MIT License](LICENSE)
