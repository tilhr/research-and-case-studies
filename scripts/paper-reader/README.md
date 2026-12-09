# Provenloom Reader
The Markdown files remain the source of truth. A Pages build renders the five approved papers from the exact Git checkout and points “Original Markdown” back to that commit. The overview launches the rendered view by default; the inspected-revision links remain separate.

Run `/usr/bin/python3 scripts/paper-reader/test_reader.py` and then `/usr/bin/python3 scripts/stage_simulations.py stage` from the repository root. The build needs Git, Node, Pandoc and Python 3 with lxml. It makes no network requests after those tools are installed. No JavaScript is needed to read a paper or use its outline; optional preferences are stored only in that browser.

The renderer, link rules and templates are separate from the publication workflow. Extending the reader to arbitrary documents would need a source policy, tests for more Markdown features and explicit asset support. This integration only accepts the five named papers and the reviewed chart. Adding a paper requires updating the landing page, render allowlist and deployed-route verification together.

The **Provenloom Reader** menu beside **Text size** offers **Original** and **Reader v2**. Both render the same source and link to the same revision. Existing reader URLs remain the default from the overview, while the menu keeps the current section when switching. Reader v2 also offers Guided reader and Document under **Format**. The alternate routes use the original paper URL as their canonical link.
