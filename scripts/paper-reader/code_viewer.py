"""Offline highlighting for reviewed research. Unknown and large snippets stay plain."""

import functools
import json
from pathlib import Path
import subprocess
import sys

from lxml import html as H

# Stable public labels and explicit aliases; never guess language from paper content.
LANGUAGES = {
    'python': ('Python', 'py python3'),
    'javascript': ('JavaScript', 'js jsx node'),
    'typescript': ('TypeScript', 'ts tsx'),
    'html': ('HTML', 'html5'),
    'css': ('CSS', ''),
    'json': ('JSON', ''),
    'yaml': ('YAML', 'yml'),
    'toml': ('TOML', ''),
    'xml': ('XML', 'svg'),
    'bash': ('Shell', 'sh shell zsh ksh'),
    'powershell': ('PowerShell', 'ps1 pwsh posh'),
    'sql': ('SQL', 'sqlite postgres postgresql mysql'),
    'c': ('C', 'h'),
    'cpp': ('C++', 'c++ cc cxx hpp'),
    'csharp': ('C#', 'c# cs'),
    'java': ('Java', ''),
    'go': ('Go', 'golang'),
    'rust': ('Rust', 'rs'),
    'ruby': ('Ruby', 'rb'),
    'php': ('PHP', ''),
    'swift': ('Swift', ''),
    'kotlin': ('Kotlin', 'kt kts'),
    'r': ('R', 'rscript'),
    'docker': ('Dockerfile', 'dockerfile'),
    'make': ('Makefile', 'makefile'),
}
ALIASES = {alias: (name, label) for name, (label, rest) in LANGUAGES.items()
           for alias in (name, *rest.split())}
MAX_HIGHLIGHT_CHARS = 24_000
MAX_NUMBERED_LINES = 600

HIGHLIGHT_TIMEOUT = 2
TOKEN_STYLES = frozenset({None, 'tok-comment', 'tok-keyword', 'tok-string', 'tok-number',
                          'tok-name', 'tok-operator'})

def token_class(kind):
    from pygments.token import Comment, Keyword, Literal, Name, Number, Operator, String

    for group, label in ((Comment, 'comment'), (Keyword, 'keyword'), (String, 'string'),
                         (Number, 'number'), (Name.Tag, 'keyword'), (Name.Attribute, 'name'),
                         (Name.Function, 'name'), (Name.Builtin, 'name'),
                         (Literal, 'string'), (Operator, 'operator')):
        if kind in group:
            return 'tok-' + label
    return None

def lex_worker(alias):
    # This process handles syntax only. It never runs, loads or imports the snippet.
    from pygments.lexers import get_lexer_by_name

    if alias not in LANGUAGES:
        raise ValueError('Unsupported lexer')
    raw = sys.stdin.buffer.read(MAX_HIGHLIGHT_CHARS * 4 + 1).decode('utf-8')
    if len(raw) > MAX_HIGHLIGHT_CHARS or raw.count('\n') >= MAX_NUMBERED_LINES:
        raise ValueError('Lexer input exceeded its bounds')
    lexer = get_lexer_by_name(alias, **({'startinline': True} if alias == 'php' else {}))
    # Use the raw token stream, avoiding whitespace preprocessing.
    stream = [(token_class(kind), value) for _, kind, value in lexer.get_tokens_unprocessed(raw) if value]
    sys.stdout.write(json.dumps(stream, ensure_ascii=True))

def valid_token_stream(parts, raw):
    return (isinstance(parts, list)
            and len(parts) <= len(raw)
            and all(isinstance(part, list) and len(part) == 2
                    and (part[0] is None or isinstance(part[0], str) and part[0] in TOKEN_STYLES)
                    and isinstance(part[1], str) and part[1]
                    for part in parts)
            and ''.join(part[1] for part in parts) == raw)

@functools.lru_cache(maxsize=128)
def tokens_for(raw, alias):
    plain = ([(None, raw)], False)
    if len(raw) > MAX_HIGHLIGHT_CHARS or raw.count('\n') >= MAX_NUMBERED_LINES or not raw or not alias:
        return plain
    try:
        result = subprocess.run(
            [sys.executable, '-I', str(Path(__file__).resolve()), '--lex', alias],
            input=raw.encode('utf-8'), capture_output=True, check=True, timeout=HIGHLIGHT_TIMEOUT,
        )
        parts = json.loads(result.stdout)
    except (OSError, subprocess.SubprocessError, ValueError):
        return plain
    # An unavailable lexer or rejected stream only affects decoration. Never emit partial or changed code.
    if not valid_token_stream(parts, raw):
        return plain
    return parts, any(style for style, _ in parts)

def add_text(node, value):
    if len(node):
        node[-1].tail = (node[-1].tail or '') + value
    else:
        node.text = (node.text or '') + value

def outline_code(raw, hint, ident):
    alias, label = ALIASES.get(hint.lower(), (None, 'Plain text'))
    figure = H.Element('figure', {'class':'code-viewer','id':ident})
    bar = H.Element('div', {'class':'code-toolbar','data-code-ui':''})
    caption = H.Element('span', {'class':'code-language','id':ident+'-label'})
    caption.text = label
    bar.append(caption)
    controls = H.Element('div', {'class':'code-controls','hidden':'hidden'})
    for cmd, text in (('wrap','Wrap lines'), ('copy','Copy code')):
        btn = H.Element('button', {'type':'button','data-code-action':cmd})
        if cmd == 'wrap': btn.set('aria-pressed','false')
        btn.text = text
        controls.append(btn)
    status = H.Element('span', {'class':'code-status','role':'status','aria-live':'polite'})
    controls.append(status)
    bar.append(controls)
    figure.append(bar)
    pre = H.Element('pre', {'class':'code-scroll','tabindex':'0','role':'region',
                            'aria-labelledby':ident+'-label'})
    code = H.Element('code')
    pre.append(code)
    figure.append(pre)

    if raw.count('\n') >= MAX_NUMBERED_LINES:
        code.text = raw
        return figure
    pieces, highlighted = tokens_for(raw, alias)
    if highlighted: figure.set('data-highlight','yes')
    def next_line(number):
        line_id = f'{ident}-l{number}'
        line = H.Element('span', {'class':'code-line','id':line_id})
        link = H.Element('a', {'class':'code-gutter','href':'#'+line_id,'data-line':str(number),
                               'aria-label':f'Link to line {number}','tabindex':'-1'})
        line.append(link)
        code.append(line)
        return line
    number = 1
    line = next_line(number)
    for kind, part in pieces:
        for index, segment in enumerate(part.split('\n')):
            if index:
                line.tail = '\n'
                number += 1
                line = next_line(number)
            if not segment: continue
            if kind:
                token = H.Element('span', {'class':kind})
                token.text = segment
                line.append(token)
            else:
                add_text(line,segment)
    if code.text_content() != raw:
        raise ValueError('Code viewer changed the snippet')
    return figure

def enhance_code(doc, hints):
    blocks = doc.xpath('.//pre[code]')
    if len(blocks) != len(hints):
        raise ValueError('Unexpected code block structure')
    ids = set(doc.xpath('.//*[@id]/@id'))
    for n, (pre, hint) in enumerate(zip(blocks, hints), 1):
        ident = f'provenloom-code-{n}'
        fig = outline_code(pre.xpath('code')[0].text_content(), hint, ident)
        fig_ids = {ident, *fig.xpath('.//*[@id]/@id')}
        if ids & fig_ids:
            raise ValueError('Code viewer anchor conflicts with a paper anchor')
        ids |= fig_ids
        fig.tail = pre.tail
        pre.getparent().replace(pre, fig)


if __name__ == '__main__':
    if len(sys.argv) != 3 or sys.argv[1] != '--lex':
        raise SystemExit('Syntax worker requires an allowlisted lexer name')
    lex_worker(sys.argv[2])
