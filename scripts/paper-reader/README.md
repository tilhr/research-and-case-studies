# Provenloom Reader
The Markdown files remain the source of truth. A Pages build renders the five approved papers from the exact Git checkout and points “Original Markdown” back to that commit. The overview launches the rendered view by default; the inspected-revision links remain separate.

Run `/usr/bin/python3 scripts/paper-reader/test_reader.py` and then `/usr/bin/python3 scripts/stage_simulations.py stage` from the repository root. The build needs Git, Node, Pandoc and Python 3 with lxml. It makes no network requests after those tools are installed. No JavaScript is needed to read a paper or use its outline; optional preferences are stored only in that browser.

The renderer, link rules and templates are separate from the publication workflow. Extending the reader to arbitrary documents would need a source policy, tests for more Markdown features and explicit asset support. This integration only accepts the five named papers and the reviewed chart. Adding a paper requires updating the landing page, render allowlist and deployed-route verification together.

The **Provenloom Reader** menu beside **Text size** offers **Original** and **Reader v2**. Both render the same source and link to the same revision. Existing reader URLs remain the default from the overview, while the menu keeps the current section when switching. Reader v2 also offers Guided reader and Document under **Format**. The alternate routes use the original paper URL as their canonical link.

## Tables

All three readers retain native table structure, numbers and column order. Label and prose columns get room to wrap; if needed, a table scrolls horizontally without taking the page with it. Each table region is keyboard-focusable. Print layouts ignore screen-only width constraints.

## Code viewer

Fenced code keeps its whitespace and remains selectable without JavaScript. The build uses the explicit language tag for offline syntax highlighting and verifies that tokenization reconstructs the original snippet. The language/alias inventory and limits live in `code_viewer.py`: unknown tags fall back to plain text, and large blocks keep their content while skipping costly decoration. Numbered lines have local anchors; the keyboard-accessible toolbar offers Wrap lines and Copy code. Copy uses the browser clipboard after a click, or selects the unchanged code if clipboard access is unavailable. No code is executed and no network highlighter is used.

The build also requires Pygments. Run `/usr/bin/python3 scripts/paper-reader/test_code_viewer.py` for the 25-language fixture matrix and fallback tests. The tests treat code samples as inert text, not programs.

## Operating checklist

- **Preflight:** Run both reader suites and the Pages staging check from an exact, clean source checkout. A failed render or incomplete write must not leave a deployable `_pages` directory.
- **Ship:** Keep the existing release gate and verify every served route against the staged hash. Paper text, outlines, and source links must work without JavaScript; wrapping, copying, and preferences are enhancements.
- **Degraded input:** A lexer timeout, bad result, or unsupported tag falls back to the exact uncolored snippet. Source checksum or Markdown policy failures must stop publication rather than dropping content. On failure, do not report the release as verified.
- **Recover:** If verification fails after deployment, distinguish a transient fetch failure from a confirmed wrong artifact. Keep the source and receipts, then restore the last verified behavior with a narrow revert PR through the same gates. Verify the resulting overview, both readers for every paper, and the existing labs. Do not replace a working artifact solely because one probe timed out.
- **Deep links:** Code-line anchors are positional within a paper. Link to the Git revision when a citation must survive later edits to the snippet order.
- **Broader use:** The syntax worker has a timeout, not a security sandbox. Keep the reviewed-source allowlist; accepting arbitrary third-party uploads is a separate design and threat-model decision.

### Field Edition

The third Reader option uses the same sanitized, commit-pinned paper as Original and Reader v2. It adds section focus and a native Reading Tools dialog; dark and warm light use the same preference keys as the existing readers. Close the dialog to keep listening; open it to pause. Audio is loaded only when Reading Tools is opened and does not autoplay. Playback starts at normal speed (1×); the rate can be changed in the player. The circular transport keeps a fixed hit target, shows a distinct loading state, and retains keyboard focus while buffering. Status messages share the narration-note space instead of moving the dialog. On narrow screens the sticky controls fade during downward reading and return on a tap, a quick upward scroll, or keyboard focus. The desktop controls stay visible and reduced-motion users get an immediate transition.

The Pages staging job uses [Kokoro 82M](https://huggingface.co/hexgrad/Kokoro-82M), British English voice `bm_george` at 0.94×, and FFmpeg. The renderer keeps short lists together but gives longer clauses, sentence endings, questions and paragraphs different amounts of breathing room. Pauses are set before the player applies its speed; no wording or punctuation changes in the displayed papers. The renderer uses local model inputs and excludes bibliographic metadata, tables, code blocks and figures. Public pages serve pre-rendered, revision-keyed MP3s from the same origin; there is no live speech service, text upload, analytics, or player dependency. The Pages workflow checks all five MP3s against the published artifact alongside the HTML and assets.

To reproduce on Linux x86-64 with Python 3.12, add `python3-venv` and FFmpeg with `libmp3lame` to the requirements above. Run:

```bash
narrator="$PWD/.narrator-local"
bash scripts/paper-reader/prepare_narrator.sh "$narrator"
PROVENLOOM_NARRATOR_PYTHON="$narrator/venv/bin/python" \
PROVENLOOM_NARRATOR_MODEL="$narrator/models" \
/usr/bin/python3 scripts/stage_simulations.py stage
```

Set `PROVENLOOM_BUILD_PYTHON` to the path to Python 3.12 if it is not the system default. Only the setup step fetches model data and packages. Model and wheel checksums are required. A missing or invalid narrator stops the stage; it never silently falls back to a different voice. Use a fresh output directory and do not commit the local narrator directory or generated Pages files.

#### Verified audio reuse

A successful Pages release retains an audio-only GitHub Actions bundle for 30 days. Future builds restore only from this repository's completed main deployment, and only after its public asset verification step passed. Each track must match its normalized spoken text and the pinned renderer, model, dependency, platform and encoder profile. The build checks the recorded SHA-256 and decodes the MP3 before reuse. A missing, expired, changed or corrupt track is rendered by the same pinned narrator; no replacement voice is used. A UI-only change does not change the fingerprint. The first release with this workflow seeds the bundle; a cold or partial build still takes synthesis time. Pages staging and public hash verification still run on every release.
