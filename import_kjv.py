#!/usr/bin/env python3
"""Convert eBible.org's public-domain Cambridge Paragraph Bible Psalms to site data.

Download https://ebible.org/Scriptures/engkjvcpb_usfm.zip and run:
    python3 import_kjv.py engkjvcpb_usfm.zip
"""

import argparse
import json
from html import escape
from pathlib import Path
import re
from zipfile import ZipFile

SOURCE = 'https://www.ebible.org/details.php?id=engkjvcpb'


def formatted(text):
    """Preserve the source's italic additions and small capitals."""
    markup = escape(text.strip(), quote=False)
    for marker, opening, closing in (
        ('add', '<em>', '</em>'),
        ('sc', '<span class="small-caps">', '</span>'),
    ):
        markup = markup.replace(f'\\{marker} ', opening)
        markup = markup.replace(f'\\{marker}*', closing)
    if '\\' in markup:
        raise ValueError(f'Unrecognized inline USFM marker: {text}')
    return markup


def parse_psalms(usfm):
    psalms = []
    chapter = None
    verse = None
    stanza_break = False
    heading = None

    for line in usfm.splitlines():
        line = line.strip()
        if not line:
            continue
        marker, _, text = line.partition(' ')
        if marker == '\\c':
            if int(text) != len(psalms) + 1:
                raise ValueError(f'Unexpected psalm number: {text}')
            chapter = {'verses': []}
            psalms.append(chapter)
            verse = None
            stanza_break = False
            heading = None
        elif marker == '\\d':
            chapter['superscription'] = formatted(text)
        elif marker == '\\qc':
            heading = formatted(text)
        elif marker == '\\b':
            stanza_break = True
        elif marker == '\\v':
            number, _, words = text.partition(' ')
            number = int(number)
            if number != len(chapter['verses']) + 1:
                raise ValueError(f'Unexpected verse in Psalm {len(psalms)}: {number}')
            verse = {'lines': [formatted(words)]}
            if stanza_break:
                verse['breakBefore'] = True
            if heading:
                verse['heading'] = heading
            chapter['verses'].append(verse)
            stanza_break = False
            heading = None
        elif marker == '\\q1':
            if text:
                if stanza_break:
                    verse['lines'].append('')
                    stanza_break = False
                verse['lines'].append(formatted(text))
        elif marker not in ('\\id', '\\h', '\\toc1', '\\toc2', '\\toc3', '\\mt1'):
            raise ValueError(f'Unrecognized USFM marker: {marker}')

    if len(psalms) != 150 or sum(len(psalm['verses']) for psalm in psalms) != 2461:
        raise ValueError('Unexpected Psalm or verse count')
    return psalms


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path, help='eBible.org Cambridge Paragraph Bible USFM ZIP')
    args = parser.parse_args()
    with ZipFile(args.source) as archive:
        filename = next(name for name in archive.namelist() if re.search(r'PSA.*\.usfm$', name))
        psalms = parse_psalms(archive.read(filename).decode('utf-8-sig'))

    output = Path(__file__).resolve().parent / 'assets' / 'kjv-psalms.js'
    lines = [
        '// King James Version, Cambridge Paragraph Bible (1873); public domain.',
        f'// Source: {SOURCE}',
        '// Poetic lines, supplied-word italics, small capitals, and Psalm headings.',
        'const KJV_PSALMS = [',
    ]
    lines.extend('  ' + json.dumps(psalm, ensure_ascii=False, separators=(',', ':')) + ',' for psalm in psalms)
    lines.extend(['];', ''])
    output.write_text('\n'.join(lines), encoding='utf-8')
    print(f'Wrote {output} with 150 psalms and 2,461 verses.')


if __name__ == '__main__':
    main()
