# Kalamazoo Psalter

[Visit the Kalamazoo Psalter](https://willf.github.io/kalamazoo-psalter/)

A single-page site for the weekday Psalter reading plan, with the full numbered verses of the King James Version and downloadable booklet and two-page formats from 2027 to 2036.

## Reading plan

- One reading each weekday, with Saturdays and Sundays free.
- Psalms 1–118 and 120–150 are read in order twice a year. Each psalm is kept whole, and readings are balanced by verse count.
- Psalm 119 is read on Wednesdays, one of its 22 eight-verse stanzas at a time. The sequence starts again after verse 176, completing two full passes plus the first eight or nine stanzas in a 52- or 53-week year, respectively.
- In a 52-week year, the non-Wednesday readings form two 26-week cycles. In a 53-week year, the second cycle is spread over 27 weeks, allowing shorter readings while still completing the same 149 psalms twice.

Weeks are dated from Sunday and assigned to the calendar year of their Monday, so consecutive annual schedules cover every weekday across New Year.

## License

- Source code: [MIT](LICENSE).
- Original schedules, booklet PDFs, site text and artwork: [CC BY 4.0](LICENSE-CONTENT.md).

Both permit reuse and adaptation, including for commercial purposes, with appropriate attribution.

## Publish on GitHub Pages

1. Add the project files (including the existing PDFs and `2028-2036` directory) to a GitHub repository.
2. Open **Settings → Pages**, select **Deploy from a branch**, and choose your published branch and `/ (root)` as the source.
3. The public site is configured for `https://willf.github.io/kalamazoo-psalter/`.

Open `index.html` directly to preview the site. The `.nojekyll` file tells GitHub Pages to serve the files as-is.

The two reading sequences in `assets/reading-plan.js` correspond to `READINGS` and `READINGS_27_WEEKS` in `generate_psalter.py`. If the printed reading plan changes, update these arrays as well.

King James Version, Cambridge Paragraph Bible (1873, public domain). The 150 Psalms and their 2,461 numbered verses, poetic lines, italics, small capitals, and headings were obtained from [eBible.org's USFM edition](https://www.ebible.org/details.php?id=engkjvcpb). Run `python3 import_kjv.py engkjvcpb_usfm.zip` to regenerate the Scripture data from that download.
