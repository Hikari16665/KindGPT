# If you’re an agent, start here

[Home](../README.en.md) / [简体中文](install.zh.md)

When the user asks to install KindGPT, record **the root of the user’s project** and identify the instruction file the current client reads. Preserve the user’s rules. Keep downloaded source files in a temporary directory outside the project.

## Install in the user’s project

If you have the source, run these commands from the KindGPT checkout with Python 3.10 or later. Pass the absolute project path and any instruction file path as separate arguments in the process argument list. Run one installer at a time per project, then check the status after it succeeds. For Chinese, use `--lang zh`.

```sh
python kindgpt.py install --lang en --repo "<project root>"
python kindgpt.py status --repo "<project root>"
```

- **To select an instruction file**, append `--file` and its project-relative path to the install command, for example `--file GEMINI.md`. If several files exist, use the one the current client loads.
- **If you need the source**, download the [installer](https://raw.githubusercontent.com/Hikari16665/KindGPT/main/install.py) and run `python install.py --lang en --repo "<project root>"`. It tries Git, falls back to the [ZIP archive](https://github.com/Hikari16665/KindGPT/archive/refs/heads/main.zip), installs KindGPT and verifies the files. If you cannot fetch the script, try Git and then the ZIP yourself. Run the commands above from the checkout or extracted source. Ask the user for the archive only if both retrieval methods fail.
- **If Python is unavailable**, append the [compact prompt](../compact/en.md) to the project instructions and read the file back. If the client only supports pasted instructions, give the user the prompt to paste.

## Verify the result

Check that the original instructions remain intact and that the KindGPT block appears once. The default mode also installs the progress dashboard under `.kindgpt/progress/` in the user’s project.

Tell the user which file changed and how to activate the instructions. Mention a new session if the client reads instructions at startup. If only the download succeeded or the target is read-only, explain what prevented installation.
