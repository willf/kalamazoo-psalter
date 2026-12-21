#!/usr/bin/env python3
"""Generate The Psalms reading booklet for any year.

Usage: python3 generate_psalter.py 2028
       python3 generate_psalter.py 2028 --output-dir ./2028

Requires Python 3 and ReportLab (python3 -m pip install reportlab).
Each reading week belongs to the calendar year of its Monday, so the
booklets cover weekdays continuously across year boundaries. Years
with 53 Mondays use a 27-week second pass through the non-119 psalms.
The print-ready PDF is imposed for duplex US Letter, short-edge flipping,
then folding in half. A two-page US Letter portrait schedule, half-letter
reading-order PDF, and Markdown copy are also produced.
The original Baskerville typography is used on macOS,
with built-in PDF fonts available as a fallback on other systems.
"""

import argparse
from datetime import date, timedelta
from pathlib import Path

try:
    from reportlab.lib.colors import HexColor
    from reportlab.lib.pagesizes import landscape, letter
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.pdfgen import canvas
except ModuleNotFoundError as error:
    if error.name == 'reportlab':
        raise SystemExit('Install ReportLab first: python3 -m pip install reportlab') from error
    raise


# The balanced 26-week sequence, repeated in the second half of the year.
# Each tuple gives the Monday, Tuesday, Thursday, and Friday readings.
READINGS = (
    ('1-3', '4-5', '6', '7-8'),
    ('9', '10', '11-12', '13-14'),
    ('15-16', '17', '18', '19'),
    ('20-21', '22', '23-24', '25'),
    ('26', '27', '28-29', '30'),
    ('31', '32', '33', '34'),
    ('35', '36', '37', '38'),
    ('39', '40', '41', '42-43'),
    ('44', '45', '46-47', '48'),
    ('49', '50', '51', '52-54'),
    ('55', '56', '57-58', '59'),
    ('60-61', '62-63', '64-65', '66-67'),
    ('68', '69', '70-71', '72'),
    ('73', '74', '75-76', '77'),
    ('78', '79', '80', '81-82'),
    ('83', '84', '85', '86-87'),
    ('88', '89', '90', '91'),
    ('92-93', '94', '95-96', '97-98'),
    ('99-101', '102', '103', '104'),
    ('105', '106', '107', '108'),
    ('109', '110-111', '112', '113-114'),
    ('115', '116-117', '118', '120-121'),
    ('122-124', '125-128', '129-131', '132-133'),
    ('134-135', '136', '137-138', '139'),
    ('140-141', '142-143', '144', '145'),
    ('146', '147', '148', '149-150'),
)

# Balanced by verse count for the second pass in a 53-week year.
READINGS_27_WEEKS = (
    ('1-3', '4-5', '6', '7'),
    ('8', '9', '10', '11-12'),
    ('13-14', '15-16', '17', '18'),
    ('19', '20-21', '22', '23-24'),
    ('25', '26', '27', '28-29'),
    ('30', '31', '32', '33'),
    ('34', '35', '36', '37'),
    ('38', '39', '40', '41'),
    ('42-43', '44', '45', '46-47'),
    ('48', '49', '50', '51'),
    ('52-54', '55', '56', '57-58'),
    ('59', '60', '61-62', '63-64'),
    ('65', '66-67', '68', '69'),
    ('70-71', '72', '73', '74'),
    ('75-76', '77', '78', '79'),
    ('80', '81-82', '83', '84'),
    ('85', '86-87', '88', '89'),
    ('90', '91', '92-93', '94'),
    ('95-96', '97', '98-99', '100-101'),
    ('102', '103', '104', '105'),
    ('106', '107', '108', '109'),
    ('110-111', '112', '113-114', '115'),
    ('116-117', '118', '120-121', '122-123'),
    ('124-125', '126-128', '129-131', '132-133'),
    ('134-135', '136', '137-138', '139'),
    ('140-141', '142-143', '144', '145'),
    ('146', '147', '148', '149-150'),
)

TITLE = 'The Psalms'
DEDICATION = 'With ♥️ by Dr. Will Fitzgerald'
HEADERS = ('Week', 'Week of', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday')
MONTHS = ('Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec')
WEEKS_PER_PAGE = 13
PAGE_WIDTH, PAGE_HEIGHT = 396, 612  # Half-letter, in points.
MARGIN = 23
COLUMN_WIDTHS = (31, 48, 50, 50, 65, 57, 49)
INK = HexColor('#181818')
HEART_COLOR = HexColor('#A92136')


def build_schedule(year):
    """Return the Sunday-dated weeks whose Mondays fall in the given year."""
    january_first = date(year, 1, 1)
    first_monday = january_first + timedelta(days=(-january_first.weekday()) % 7)
    first_sunday = first_monday - timedelta(days=1)
    week_count = (date(year, 12, 31) - first_monday).days // 7 + 1
    second_pass = READINGS_27_WEEKS if week_count == 53 else READINGS
    rows = []
    for index, (monday, tuesday, thursday, friday) in enumerate(READINGS + second_pass):
        sunday = first_sunday + timedelta(weeks=index)
        week_of = f'{MONTHS[sunday.month - 1]} {sunday.day}'
        if sunday.year != year:
            week_of += f" ’{sunday.year % 100:02d}"
        stanza = index % 22
        wednesday = f'119:{stanza * 8 + 1}-{stanza * 8 + 8}'
        rows.append((str(index + 1), week_of, monday, tuesday, wednesday, thursday, friday))
    return rows


def register_fonts():
    """Use the original macOS fonts when installed, or PDF-native alternatives."""
    baskerville = Path('/System/Library/Fonts/Supplemental/Baskerville.ttc')
    symbols = Path('/System/Library/Fonts/Apple Symbols.ttf')
    regular, semibold, heart = 'Times-Roman', 'Times-Bold', 'Symbol'
    if baskerville.is_file():
        pdfmetrics.registerFont(TTFont('Baskerville', str(baskerville), subfontIndex=0))
        pdfmetrics.registerFont(TTFont('Baskerville-SemiBold', str(baskerville), subfontIndex=4))
        regular, semibold = 'Baskerville', 'Baskerville-SemiBold'
    if symbols.is_file():
        pdfmetrics.registerFont(TTFont('AppleSymbols', str(symbols)))
        heart = 'AppleSymbols'
    return regular, semibold, heart


def write_markdown(path, year, rows):
    lines = [f'# {TITLE}', '', str(year), '']
    for page_index in range(4):
        start = page_index * WEEKS_PER_PAGE
        end = len(rows) if page_index == 3 else start + WEEKS_PER_PAGE
        lines.extend([
            f'## Weeks {start + 1}-{end}', '',
            '| ' + ' | '.join(HEADERS) + ' |',
            '| ' + ' | '.join(['---:'] + [':---:'] * 6) + ' |',
        ])
        lines.extend('| ' + ' | '.join(row) + ' |' for row in rows[start:end])
        lines.append('')
    lines.extend([DEDICATION, ''])
    path.write_text('\n'.join(lines), encoding='utf-8')


def draw_page(pdf, year, rows, page_index, fonts, x_offset=0):
    """Draw one of the four logical booklet pages."""
    regular, semibold, heart = fonts
    pdf.saveState()
    pdf.translate(x_offset, 0)
    pdf.setFillColor(INK)
    pdf.setFont(regular, 29)
    pdf.drawString(MARGIN, 563, TITLE)
    pdf.setFont(regular, 13)
    pdf.drawRightString(PAGE_WIDTH - MARGIN, 565, str(year))

    top = 538
    header_height = 25
    start = page_index * WEEKS_PER_PAGE
    end = len(rows) if page_index == 3 else start + WEEKS_PER_PAGE
    page_rows = rows[start:end]
    row_height = 33.7 * WEEKS_PER_PAGE / len(page_rows)
    pdf.setStrokeColor(INK)
    pdf.setLineWidth(0.8)
    pdf.line(MARGIN, top, PAGE_WIDTH - MARGIN, top)
    pdf.setFont(semibold, 9.6)
    x = MARGIN
    for label, width in zip(HEADERS, COLUMN_WIDTHS):
        pdf.drawCentredString(x + width / 2, top - 15.5, label)
        x += width
    pdf.setLineWidth(0.4)
    pdf.line(MARGIN, top - header_height, PAGE_WIDTH - MARGIN, top - header_height)

    for index, row in enumerate(page_rows):
        y = top - header_height - index * row_height - row_height / 2 - 3.5
        x = MARGIN
        for reference, width in zip(row, COLUMN_WIDTHS):
            size = 11.5 if pdf.stringWidth(reference, regular, 11.5) <= width - 4 else 9.5
            pdf.setFont(regular, size)
            pdf.drawCentredString(x + width / 2, y, reference)
            x += width

    bottom = top - header_height - len(page_rows) * row_height
    pdf.setLineWidth(0.8)
    pdf.line(MARGIN, bottom, PAGE_WIDTH - MARGIN, bottom)

    if page_index == 3:
        dedication_parts = (
            ('With ', regular, INK),
            ('♥', heart, HEART_COLOR),
            (' by Dr. Will Fitzgerald', regular, INK),
        )
        size = 11.5
        text_width = sum(pdf.stringWidth(text, font, size) for text, font, _ in dedication_parts)
        x = PAGE_WIDTH - MARGIN - text_width
        for text, font, color in dedication_parts:
            pdf.setFont(font, size)
            pdf.setFillColor(color)
            pdf.drawString(x, 45, text)
            x += pdf.stringWidth(text, font, size)

    pdf.restoreState()


def write_pdf(path, year, rows, fonts, imposed):
    page_size = landscape(letter) if imposed else (PAGE_WIDTH, PAGE_HEIGHT)
    pdf = canvas.Canvas(str(path), pagesize=page_size)
    pdf.setTitle(TITLE)
    pdf.setAuthor('')
    if imposed:
        # The outside spread contains pages 4 and 1; inside contains 2 and 3.
        for left, right in ((3, 0), (1, 2)):
            draw_page(pdf, year, rows, left, fonts)
            draw_page(pdf, year, rows, right, fonts, x_offset=PAGE_WIDTH)
            pdf.showPage()
    else:
        for page_index in range(4):
            draw_page(pdf, year, rows, page_index, fonts)
            pdf.showPage()
    pdf.save()


def write_two_page_pdf(path, year, rows, fonts):
    """Write the annual schedule on two full-size portrait sheets."""
    regular, semibold, heart = fonts
    pdf = canvas.Canvas(str(path), pagesize=letter)
    pdf.setTitle(TITLE)
    pdf.setAuthor('')
    margin, right = 42, 570
    widths = (42, 72, 78, 78, 100, 80, 78)
    top, header_height = 712, 27

    for page_index, page_rows in enumerate((rows[:26], rows[26:])):
        pdf.setFillColor(INK)
        pdf.setFont(regular, 32)
        pdf.drawString(margin, 741, TITLE)
        pdf.setFont(regular, 15)
        pdf.drawRightString(right, 743, str(year))
        pdf.setStrokeColor(INK)
        pdf.setLineWidth(0.9)
        pdf.line(margin, top, right, top)
        pdf.setFont(semibold, 11)

        x = margin
        for label, width in zip(HEADERS, widths):
            pdf.drawCentredString(x + width / 2, top - 17, label)
            x += width

        pdf.setLineWidth(0.4)
        pdf.line(margin, top - header_height, right, top - header_height)
        pdf.setFont(regular, 12.5)
        row_height = 22.5 * 26 / len(page_rows)
        for index, row in enumerate(page_rows):
            y = top - header_height - index * row_height - row_height / 2 - 3.8
            x = margin
            for reference, width in zip(row, widths):
                pdf.drawCentredString(x + width / 2, y, reference)
                x += width

        pdf.setLineWidth(0.9)
        bottom = top - header_height - len(page_rows) * row_height
        pdf.line(margin, bottom, right, bottom)
        if page_index == 1:
            dedication_parts = (
                ('With ', regular, INK),
                ('♥', heart, HEART_COLOR),
                (' by Dr. Will Fitzgerald', regular, INK),
            )
            size = 12.0
            x = right - sum(pdf.stringWidth(text, font, size) for text, font, _ in dedication_parts)
            for text, font, color in dedication_parts:
                pdf.setFont(font, size)
                pdf.setFillColor(color)
                pdf.drawString(x, 66, text)
                x += pdf.stringWidth(text, font, size)

        pdf.showPage()
    pdf.save()


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('year', type=int, help='Calendar year, for example 2028')
    parser.add_argument('--output-dir', type=Path, default=Path(__file__).resolve().parent,
                        help='Destination folder (default: the script folder)')
    args = parser.parse_args()
    if not 2 <= args.year <= 9999:
        parser.error('year must be between 2 and 9999')

    rows = build_schedule(args.year)
    fonts = register_fonts()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    base = f'{TITLE} - {args.year}'
    booklet = args.output_dir / f'{base} Booklet.pdf'
    two_page = args.output_dir / f'{base} Two-Page Schedule.pdf'
    reader = args.output_dir / f'{base} Reading Schedule.pdf'
    markdown = args.output_dir / f'{base} Reading Schedule.md'
    write_pdf(booklet, args.year, rows, fonts, imposed=True)
    write_two_page_pdf(two_page, args.year, rows, fonts)
    write_pdf(reader, args.year, rows, fonts, imposed=False)
    write_markdown(markdown, args.year, rows)
    for path in (booklet, two_page, reader, markdown):
        print(path)


if __name__ == '__main__':
    main()
