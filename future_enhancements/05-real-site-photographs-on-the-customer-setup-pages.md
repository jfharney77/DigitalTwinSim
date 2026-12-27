# 05. Real site photographs on the customer-setup pages

- **Category:** Real images
- **Effort:** small (a day or two)
- **Status:** built 2026-11-30 — `CustomerSetup/scripts/photo_strip.py` writes the strip, the `photos` list in `sources.json` and the README section from each folder's lock. Four of ten pages have photographs (McLaren, TACC Horizon, NERSC Doudna, Isambard 3), all from Wikimedia Commons; the other six say in one line that none was found. No press-kit image was used, so no editorial-use terms needed a decision.

## Problem

The seven `CustomerSetup/` pages describe real deployments (Colossus, TACC Horizon, McLaren) and show only the repo's own drawing. A photograph of the actual hall or rack is the fastest way to tell a reader this is a real place.

## Proposal

Add a credited photo strip to each setup page, sourced from the customer's or operator's press kit where its terms allow reuse, and from Commons otherwise.

## Design notes

- Add `photos` to each folder's `sources.json`: file, credit, licence, source URL, access date, and the claim the photo supports.
- TACC and US national laboratories publish imagery under terms that generally permit reuse with credit; check each page's terms and record the URL of those terms.
- Render through `shared/setup.css` so all seven pages share one strip style.

## Acceptance checks

- `CustomerSetup/tests/test_links.py` asserts each photo file exists, has a credit and licence, and that the licence is on the allow-list.
- Pages with no licensable photo say so in one line instead of showing nothing.

## Risks and open questions

- Press-kit terms often allow editorial use only; a teaching site is probably within that, but record the exact wording and let the owner decide per image.
