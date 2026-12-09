import unittest
from unittest.mock import patch
import subprocess
from lxml import html as H
from code_viewer import LANGUAGES, MAX_NUMBERED_LINES, outline_code, tokens_for
from build_reader import parse

SAMPLES = {
    'python': 'def greet(name):\n\treturn f"Olá, {name}"',
    'javascript': 'const greet = (name) => `Hello ${name}`;',
    'typescript': 'interface Item { title: string }\nconst item: Item = {title:"A"};',
    'html': '<main><h1 data-label="Me &amp; you">Hello</h1></main>',
    'css': ':root { --accent: #113355; }\n.note { color: var(--accent); }',
    'json': '{"ok": true, "count": 3, "label": "é"}',
    'yaml': 'job:\n  labels: [alpha, beta]\n  enabled: true',
    'toml': '[models]\nlabel = "baseline"\ncount = 2',
    'xml': '<?xml version="1.0"?><sample id="1">A &amp; B</sample>',
    'bash': 'for name in a b; do\n  printf "%s\\n" "$name"\ndone',
    'powershell': '$names = @("a", "b")\nforeach ($name in $names) { Write-Output $name }',
    'sql': 'SELECT label, COUNT(*) AS total\nFROM sample GROUP BY label;',
    'c': 'int square(int n) { return n * n; }',
    'cpp': 'template <typename T> T square(T n) { return n * n; }',
    'csharp': 'public record Item(string Name, int Count);',
    'java': 'final class Item { String name = "alpha"; }',
    'go': 'package main\nfunc square(n int) int { return n*n }',
    'rust': 'fn square(n: i32) -> i32 { n * n }',
    'ruby': 'def greet(name)\n  "Hi #{name}"\nend',
    'php': 'function add(int $a, int $b): int { return $a + $b; }',
    'swift': 'let label: String = "alpha"\nprint(label)',
    'kotlin': 'fun square(n: Int): Int = n * n',
    'r': 'counts <- c(1, 2, 3)\nmean(counts)',
    'docker': 'FROM scratch\nLABEL title="Example"',
    'make': 'all:\n\t@printf "%s\\n" hello',
}

class CodeViewerTests(unittest.TestCase):
    def test_language_matrix_preserves_source_and_highlights(self):
        self.assertEqual(set(SAMPLES), set(LANGUAGES))
        for i,(lang, code) in enumerate(SAMPLES.items(),1):
            with self.subTest(language=lang):
                # Exercise Markdown fences, not only the highlighter in isolation.
                source = parse(('~~~'+lang+'\n'+code+'\n~~~\n').encode())
                original = source.xpath('.//pre/code')[0]
                self.assertEqual(original.text_content(), code)
                fig = outline_code(original.text_content(), lang, f'fixture-{i}')
                result, = fig.xpath('./pre/code')
                self.assertEqual(result.text_content(), code)
                self.assertEqual(fig.get('data-highlight'), 'yes')
                self.assertEqual(fig.xpath('.//a/@href'),[f'#fixture-{i}-l{k}' for k in range(1, code.count('\n')+2)])
                self.assertFalse(fig.xpath('.//script | .//style | .//iframe | .//main | .//sample'))

    def test_untagged_unknown_large_and_whitespace(self):
        raw = '\n\t<sample>Hi & bye</sample>\n\n'
        for hint in ('','custom-syntax'):
            fig = outline_code(raw,hint,'unknown')
            self.assertEqual(fig.xpath('./pre/code')[0].text_content(),raw)
            self.assertEqual(fig.xpath('.//*[@class="code-language"]')[0].text,'Plain text')
            self.assertIsNone(fig.get('data-highlight'))
        large = 'x\n' * MAX_NUMBERED_LINES
        fig = outline_code(large,'python','large')
        self.assertFalse(fig.xpath('.//a'))
        self.assertEqual(fig.xpath('./pre/code')[0].text_content(),large)

    def test_aliases_and_markup_are_not_interpreted(self):
        for alias in ('js','ps1','c++','c#','sh','yml','tsx'):
            text = '<example attr="A & B">π</example>'
            fig = outline_code(text,alias,'sample')
            parsed = H.fragment_fromstring(H.tostring(fig))
            self.assertEqual(parsed.xpath('./pre/code')[0].text_content(), text)
            self.assertFalse(parsed.xpath('.//example'))
            self.assertNotEqual(parsed.xpath('.//*[@class="code-language"]')[0].text, 'Plain text')

    def test_lexer_failures_degrade_without_changing_any_source(self):
        raw = '  SELECT π;\n '
        fixtures = [
            ({'side_effect': subprocess.TimeoutExpired('syntax worker', 2)}, 'timeout'),
            ({'side_effect': subprocess.CalledProcessError(2, 'syntax worker')}, 'exit'),
            ({'side_effect': OSError('unavailable')}, 'worker missing'),
            ({'return_value': subprocess.CompletedProcess([], 0, b'not json')}, 'malformed stream'),
            ({'return_value': subprocess.CompletedProcess([], 0, b'[["tok-keyword","truncated"]]')}, 'truncated'),
            ({'return_value': subprocess.CompletedProcess([], 0, b'[[["not-a-token"],"raw"]]')}, 'invalid shape'),
        ]
        self.addCleanup(tokens_for.cache_clear)
        for kwargs, name in fixtures:
            with self.subTest(failure=name), patch('code_viewer.subprocess.run', **kwargs) as worker:
                tokens_for.cache_clear()
                fig = outline_code(raw,'sql','failure')
                self.assertEqual(fig.xpath('./pre/code')[0].text_content(),raw)
                self.assertIsNone(fig.get('data-highlight'))
                self.assertTrue(fig.xpath('.//a[@href="#failure-l1"]'))
                self.assertTrue(fig.xpath('.//button[@data-code-action="copy"]'))
                worker.assert_called_once()

if __name__ == '__main__':
    unittest.main(verbosity=2)
