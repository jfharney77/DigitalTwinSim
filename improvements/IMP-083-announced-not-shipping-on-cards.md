# IMP-083 Say which products are announced and not shipping, with the date that was checked

- **Category:** Product
- **Visual:** no
- **Priority:** P2
- **Effort:** M (2-6 h)
- **Scope:** `status_watch.json`, `scripts/gen_components.py`, `index.html`, `packages/twin-ui`

## Problem
`status_watch.json` holds 26 claims, one per twin, about products that were announced, not shipping or unconfirmed, with `checked` and `recheckBy` dates. Its only reader is `scripts/status_watch.py`. A grep finds no reference in `index.html`, `gen_components.py` or any frontend. On the front page `DellPowerEdgeR9810`, announced for 2027 with a floorplan its entry calls wholly illustrative, looks like `DellPowerEdgeR760`. The `status` chips there ("built", "partial") describe the simulation, which a reader can easily take for the product.

## Proposed change
Add two fields to each `status_watch.json` entry: `availability` (`announced`, `unconfirmed`, `shipping`) and `short`, one reader-facing sentence. `gen_components.py` copies them with `checked` into `components.json`.

Cards for `announced` and `unconfirmed` show a plain line under the idea: "Announced, not shipping. Checked 6 November 2026." Entries with `checked: null` read "Date of check not recorded." When `recheckBy` has passed, append "May be out of date." Add an "Availability" chip row with "Shipping or not listed" and "Announced or unconfirmed". The twin's own header shows the same sentence once, near the title.

## Implementation steps
1. Classify the 26 entries from their existing `claim` text; where the text does not settle it, use `unconfirmed`. Invent no new status.
2. Extend `gen_components.py` and its `--check`.
3. Add the line and chip row to `index.html`.
4. Add the header sentence through a shared component in `packages/twin-ui`.

## Acceptance criteria
- A test fails if an entry lacks `availability` or `short`, or names a twin that does not exist.
- Every `announced` or `unconfirmed` twin's card carries the sentence.
- Entries such as the Vera Rubin one, whose claim begins "Shipping", show no line.
- Passing `recheckBy` changes the text without regenerating files (compare dates in the browser).

## Risks
Availability itself needs web research to stay true; this shows what the repository last recorded, with its date. Entries about one feature of a shipping product (for example DLSS or Reflex 2) must not mark the whole twin as unshipped.
