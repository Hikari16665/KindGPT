# Four colored arrows for KindGPT

The TrueType font has four accessible characters, built with COLR v0 and CPAL. The outlines, colors and order are fixed. Each build assigns private-use code points and a family name. Ordinary ↑ and ↓ and the body font stay unchanged.

## First-time setup

For the editable installation template, the lead assistant explains the setup and expected duration, then delegates the work to one agent if supported. Pass the host, settings location and known capabilities. The agent reports only to the lead. Without delegation the lead handles setup. The repository installer already supplies a finished prompt.

1. Choose once. Use `math` for confirmed inline color formulas, `font` for scoped fonts with COLR v0 and `text` for other hosts.
2. Build the font on the display device. Include bundled icon and theme fonts and reserved ranges. Isolate styling to the four characters when coverage is incomplete. If isolation is unavailable, choose math or text.
3. Check a line in the target host for colors, direction, existing icons and body text. Use `KindGPT.md` from that same output directory. Replace only the setup block of an existing customized template.
4. Read back the authorized destination. Report the path, selected mode, whether the font loaded, whether setup instructions were removed and how to activate the change. Generating a sample proves only that the sample can render.
5. The lead checks the result and sends a single completion message. Mention a font only if it actually loaded and say where it applies. Let the user decide when to reload or restart.

| Confirmed activation | Example |
| --- | --- |
| Immediate | KindGPT is ready and active. |
| Web reload | KindGPT is ready. Refresh this page to see the changes. |
| New session | KindGPT is ready. Start a new Codex session to see the changes. |
| Restart | KindGPT is ready. Restart the app to see the changes. Use its real name. |

If saving is unconfirmed, state what succeeded and what remains. Finished prompts contain no startup hook or setup block. Keep the template for migrations. Rebuild once if the host changes fonts or a conflict appears.

## Build from the full checkout

Run from the package root with Python 3.10+. Windows may use `py -3`. On Linux and macOS, `python3` often selects the right interpreter. Use a new output directory each time.

| Host | Command |
| --- | --- |
| Inline color math | `python arrows/build.py --lang en --mode math --out local/math` |
| Scoped color font | `python arrows/build.py --lang en --mode font --out local/font` |
| Unknown or plain text | `python arrows/build.py --lang en --mode text --out local/text` |

Math and text use the standard library and skip font discovery. For font mode, install the dependencies in the current Python environment. Linux also requires Fontconfig's `fc-list`.

```sh
python -m pip install -r arrows/requirements.txt
```

### Choose four code points

The allocator prefers supplementary private-use areas before the Basic Multilingual Plane. It reads font directories and registry entries on Windows, common font directories on macOS and Fontconfig character sets on Linux. Add local files or folders with `--font`. Reserve additional ranges with `--reserve`. The builder uses local resources and leaves system font registration and defaults unchanged.

```sh
python arrows/build.py --lang en --mode font --out local/custom --font ./host-fonts --reserve U+F4000-F40FF
```

Replace `./host-fonts` with the application's font directory. Supported files include TTF, OTF, TTC, OTC, WOFF and WOFF2. Collections are scanned face by face. Supply files or reserved ranges for fonts downloaded at runtime, embedded in a bundle or held only in memory. The inventory covers readable resources only.

To assign four hexadecimal codes explicitly, use `--codes F4000 F4001 F4002 F4003` in green up, blue up, red down, yellow down order. These codes are examples. The builder rejects duplicates, collisions, non-private codes and noncharacters. Use `--bmp` for 16-bit hosts to limit allocation to U+E000 through U+F8FF.

### Load the font

Open the generated `preview.html` to see a standalone sample with the matching font embedded.

- Native apps should load `KindGPT-Arrows.ttf` with their own font API and apply the family and four characters listed in `arrows.json`. Keep the default font and avoid global fallback.
- In web and Electron apps, keep `arrows.css`, `arrows.mjs` and the font together. Include the stylesheet. After rendering a Markdown reply, pass just that reply node to the function below. It wraps only the four characters, skips code and editable content and registers no observers.
- For paste-only clients, prefer `math` or `text`. Pair a font only with the prompt from its build. Use ordinary arrows and words in public or cross-device content.

```js
import { decorateArrows } from "./arrows.mjs"
decorateArrows(reportElement)
```

### Preserve custom instructions

Use the generated `KindGPT.md` directly or run the following on a customized UTF-8 copy of the setup template. The command replaces only the single region between `<!-- kindgpt:setup -->` and `<!-- /kindgpt:setup -->`, removing both markers. It stops on a missing or duplicate marker and protects both source templates.

```sh
python arrows/build.py --lang en --out local/font --apply my-system-prompt.md
```

If file writes are unavailable, replace the setup section manually with the contents of `rules.md`. Everyday replies do not require Python. Run the tests with `python -m unittest discover -s arrows`.
