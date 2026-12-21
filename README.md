# Kalamazoo Psalter

[Visit the Kalamazoo Psalter](https://willf.github.io/kalamazoo-psalter/)

A single-page site for the weekday Psalter reading plan, with the full numbered verses of the King James Version and downloadable booklet and two-page formats from 2027 to 2036.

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

King James Version (public domain). The 150 Psalms and their 2,461 numbered verses were obtained from [Arul John's Bible-kjv dataset](https://github.com/aruljohn/Bible-kjv/blob/master/Psalms.json), blob `d221e0bad586a656349457259c818aab9b6a1700`.
