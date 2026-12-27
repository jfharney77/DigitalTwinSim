# 07. A picture gallery on the landing page

- **Category:** Real images
- **Effort:** small (a day or two)
- **Status:** built 2026-12-03 — `components.json` carries a `thumbnail` for all 109 components with a backend (32 locked photos, 77 map drawings from `scripts/gen_thumbnails.py`); `index.html` shows them lazily with reserved size, a Photo or Map badge, the credit, and family and status chips. `e2e/gallery_lcp.check.mjs` measures largest contentful paint on a throttled connection (172 ms on Fast 4G and 248 ms at 1.6 Mbit/s, served from this machine) and is part of `scripts/smoke_static.sh`.

## Problem

`index.html` lists ninety-odd components as rows of text read from `components.json`. A newcomer cannot tell a rack from a laptop without opening each one.

## Proposal

Give each component card a thumbnail: the real product photo where a licensed one exists (spec 01), and otherwise a small render of the twin's own anatomy map (spec 13). Add filter chips for family and status.

## Design notes

- Add an optional `thumbnail` field to `components.json`, written by `gen_components.py` from the lock file or the generated SVG.
- Lazy-load images and reserve their aspect ratio so the page does not jump.
- A photo thumbnail carries a visible credit on hover and in the card's accessible name.

## Acceptance checks

- Every `built` component has a thumbnail of one of the two kinds.
- The page's largest contentful paint stays under 2.5 s on a throttled connection in a Playwright check.

## Risks and open questions

- Mixing photos and schematics in one grid can look uneven; a small corner badge distinguishes them.
