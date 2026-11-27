# 19. Printable one-page posters

- **Category:** Visual
- **Effort:** small (a day or two)
- **Status:** proposed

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
