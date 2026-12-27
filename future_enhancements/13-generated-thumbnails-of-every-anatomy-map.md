# 13. Generated thumbnails of every anatomy map

- **Category:** Visual
- **Effort:** small (a day or two)
- **Status:** built 2026-12-03 — `scripts/gen_thumbnails.py` writes `frontend/public/thumb.svg` for all 109 components with a frontend (`--check`, each under 4 kB) and `components.json` references them. `scripts/gen_og_tags.py` writes `og:title`, `og:description` and `og:image` into every `index.html`. The 1200×630 PNG is drawn by `scripts/gen_og_images.mjs` when the site is built and is not committed; the tag's path is relative unless `SITE_BASE_URL` is set, and some crawlers need it absolute.

## Problem

There is no small picture of any twin. The landing page, the course, the buying scenarios and link previews all refer to a twin by name only.

## Proposal

Render each twin's anatomy to a static SVG at build time, and to a 1200×630 PNG for link previews.

## Design notes

- `scripts/gen_thumbnails.py` imports each backend's anatomy in-process (as `compose/loader.py` does) and draws regions by kind with a shared palette; it does not need a browser.
- Write to `<Twin>/frontend/public/thumb.svg` and reference it from `components.json`.
- Add `og:image` and `og:title` tags to each frontend's `index.html`.

## Acceptance checks

- `gen_thumbnails.py --check` fails when an anatomy changes without its thumbnail.
- Every built component has a thumbnail under 20 kB.

## Risks and open questions

- A generic renderer will not match each twin's bespoke view exactly; the thumbnail is an icon, not a screenshot.
