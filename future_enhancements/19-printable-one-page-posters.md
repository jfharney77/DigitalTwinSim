# 19. Printable one-page posters

- **Category:** Visual
- **Effort:** small (a day or two)
- **Status:** built 2026-12-03, by a different route — `scripts/gen_posters.py` writes one self-contained A3 page per twin from backend data (map redrawn in a print palette, the one idea, the hero counter where the trace declares one, the phases, the sources, an address and the reading level) and `scripts/posters_pdf.mjs` prints each with `page.pdf()` and fails on anything but one page or on text under 9 pt; `SITE_POSTERS=1 scripts/build_site.sh` puts them in `site/posters/`. There is no `#poster` route in the twins (109 bespoke `App.tsx` files); a twin's own page gets only a plain `@media print` stylesheet. Map labels that cannot fit at 9 pt are left off and the poster says how many.

## Problem

A twin exists only on a screen with a backend behind it. A teacher cannot hand one out, and a reader cannot pin one up.

## Proposal

Add a print stylesheet and a `#poster` route: the anatomy map large, the one idea in a sentence, the hero counter, the phase list and the sources, on one A3 or tabloid page.

## Design notes

- Use `@media print` and `@page`; the diagram switches to a light palette for ink.
- Build posters for all twins into `site/posters/` as PDF with Playwright's `page.pdf()` during `build_site.sh`.
- Include a short URL and the reading level used.

## Acceptance checks

- Each poster is exactly one page (checked by PDF page count).
- Printed text is at least 9 pt.

## Risks and open questions

- Dark diagrams inverted for print can lose their state colours; define a print palette, do not auto-invert.
