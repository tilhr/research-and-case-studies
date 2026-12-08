from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from scripts.check_publication import inspect, printable_path


INDEX = "## Published research\n\n- [Paper](paper.md) · Working draft 0.1.\n"
PAPER = "# Paper\n\n**tilhr · Working draft 0.1**\n\n**Evidence status:** synthetic, tested\n"


class PublicationTests(unittest.TestCase):
    def run_fixture(self, readme=INDEX, paper=PAPER, others=None):
        files = {"README.md": readme, "paper.md": paper, **(others or {})}
        with TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            for name, text in files.items():
                target = root / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(text, encoding="utf-8")
            return inspect(root, files)

    def test_clean(self):
        self.assertEqual(self.run_fixture(), [])

    def test_plain_text_byline(self):
        self.assertEqual(self.run_fixture(paper=PAPER.replace("**tilhr · Working draft 0.1**",
                                                              "tilhr · Working draft 0.1")), [])

    def test_missing_repository_example(self):
        issues = self.run_fixture(paper=PAPER + "[Example](examples/absent.py)\n")
        self.assertEqual([(i.level, i.rule) for i in issues],
                         [("error", "missing repository-relative link target")])

    def test_reference_link_is_checked(self):
        issues = self.run_fixture(paper=PAPER + "[example]: not-here.md\n")
        self.assertTrue(any(i.rule == "missing repository-relative link target" for i in issues))

    def test_external_url_and_anchor_are_offline(self):
        self.assertEqual(self.run_fixture(paper=PAPER + "[Site](https://example.com/) [Section](#x)\n"), [])

    def test_checked_link_with_anchor_and_spaces(self):
        extra = {"examples/a demo.py": ""}
        self.assertEqual(
            self.run_fixture(paper=PAPER + "[Demo](<examples/a demo.py#part>)\n", others=extra),
            [],
        )

    def test_fenced_markdown_not_parsed_as_links(self):
        self.assertEqual(self.run_fixture(paper=PAPER + "```text\n[fake](example.md)\n```\n"), [])

    def test_index_version_drift(self):
        self.assertTrue(any(i.rule.endswith("paper byline")
                            for i in self.run_fixture(readme=INDEX.replace("0.1", "0.2"))))

    def test_invalid_evidence_status(self):
        self.assertTrue(any(i.rule == "missing or invalid evidence status"
                            for i in self.run_fixture(paper=PAPER.replace("synthetic, tested", "probably"))))

    def test_unrun_proposals_are_valid(self):
        self.assertEqual(self.run_fixture(paper=PAPER.replace("synthetic, tested", "proposed, unrun")), [])

    def test_duplicate_index_entry(self):
        self.assertTrue(any(i.rule.startswith("duplicate") for i in
                            self.run_fixture(readme=INDEX + "- [Paper again](paper.md) · Draft 0.1.\n")))

    def test_escaping_target(self):
        self.assertTrue(any(i.level == "error" for i in
                            self.run_fixture(paper=PAPER + "[other](%2e%2e/other.md)\n")))

    def test_privacy_is_warning_without_excerpt(self):
        extra = "fixture.private.internal"
        issues = self.run_fixture(paper=PAPER + extra + "\n")
        self.assertEqual([(i.level, i.rule) for i in issues], [("warning", "internal host marker")])
        self.assertNotIn(extra, str(issues))
        self.assertEqual(printable_path("example.internal"), "[filename withheld]")

    def test_symlink_not_read(self):
        with TemporaryDirectory() as folder, TemporaryDirectory() as external:
            root = Path(folder).resolve()
            (root / "README.md").write_text(INDEX)
            outside = Path(external) / "outside"
            outside.write_text(PAPER)
            (root / "paper.md").symlink_to(outside)
            self.assertTrue(any(i.rule == "tracked text file could not be safely read"
                                for i in inspect(root, {"README.md", "paper.md"})))
