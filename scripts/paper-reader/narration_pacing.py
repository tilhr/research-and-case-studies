"""Speech-only punctuation boundaries. Never edits the displayed Markdown."""
import re

COMMA = .25
COLON = .34
SEMICOLON = .42
SHORT_SENTENCE = .48
SENTENCE = .58
QUESTION = .66
PARAGRAPH = .86

# Keep trailing quotation marks and parentheses with the phrase they close.
BREAK = re.compile(r'[.!?…]+[”’"\')\]]*(?=\s|$)|[,;:]([”’"\')\]]*)(?=\s|$)|—')
DOTTED = re.compile(r'(?:\b(?:[A-Za-z]\.){2,}|\b[A-Z]\.|\b(?:mr|mrs|ms|dr|prof|vs|no|fig|eq|sec|st|approx|al)\.)$', re.I)
NUMBERING = re.compile(r'^\s*\d{1,3}\.\s*$')


def spoken_phrases(paragraph):
    """Return (text, minimum silence) pairs, preserving all words and punctuation.

    Keep short lists and closely related clauses intact. A pause inside a sentence
    needs two substantial phrases, so we do not turn every comma into a restart.
    """
    last = 0
    for mark in BREAK.finditer(paragraph):
        end = mark.end()
        if end == len(paragraph):
            continue
        text = paragraph[last:end].strip()
        remainder = paragraph[end:].strip()
        if not text or not remainder:
            continue
        sign = mark[0][0]
        if sign in '.!?…':
            stem = text.rstrip('”’"\')]')
            if sign == '.' and (DOTTED.search(stem) or NUMBERING.fullmatch(stem)):
                continue
            if '?' in mark[0]:
                gap = QUESTION
            elif len(text.split()) < 6:
                gap = SHORT_SENTENCE
            else:
                gap = SENTENCE
        else:
            next_punctuation = BREAK.search(remainder)
            immediate = remainder[:next_punctuation.start()] if next_punctuation else remainder
            minimum = 6 if sign == ',' else 4
            if len(text.split()) < minimum or len(immediate.split()) < minimum:
                continue
            gap = {',':COMMA, ':':COLON, ';':SEMICOLON, '—':COLON}[sign]
        yield text, gap
        last = end
    tail = paragraph[last:].strip()
    if tail:
        yield tail, PARAGRAPH
