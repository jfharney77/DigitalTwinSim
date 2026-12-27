# DCI-331 Draw each setup as it really is on CustomerSetup's gallery cards: a miniature generated from the page's own diagram in place of the hand-drawn rectangle sketch, dashed where the page is representative, and a three-part basis bar under it counted from the page's sourced, inferred and representative tags

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-15

## Summary

`CustomerSetup/index.html` is the front door to the ten customer
deployments. Each card carries a 300 × 90 thumbnail, but the thumbnail is
not the page's diagram: it is four to six hand-typed rectangles in fixed
hex colours (`#4f7cff`, `#ffd23f`, `#3fd2c7`, `#ff7a3c` on the xAI card),
so the gallery shows ten near-identical sketches while the pages behind
them draw 17 to 45 shapes each. The one honesty feature every page carries,
its per-row basis tag (sourced, inferred or representative), is invisible
until you open the page.

This item replaces each sketch with a miniature generated from the page's
own diagram and adds a basis bar under it:

- **Miniature:** the page's `<svg>` scaled to the card width (each page's
  viewBox is 1060 wide and 500 to 690 tall, so the thumbnail is 300 wide
  and 142 to 195 tall), shapes only, text dropped, strokes and dashes kept.
  Representative blocks are already dashed on the pages, so they stay
  dashed in the thumbnail, and a reader sees how much of a setup is drawn
  to scale before opening it.
- **Basis bar:** three segments sized by the page's own tags, labelled in
  words. Today's counts, read from the pages' `class="basis …"` spans
  (one per row of each page's block table):

| Page | Sourced | Inferred | Representative |
|---|---|---|---|
| xAI-Colossus | 3 | 2 | 1 |
| TACC-Horizon | 3 | 2 | 1 |
| McLarenRacing | 3 | 1 | 2 |
| RHB-Bank | 2 | 0 | 2 |
| Rackspace | 2 | 2 | 0 |
| F1Soft | 1 | 1 | 2 |
| DoD-FortZero | 1 | 1 | 2 |
| NERSC-Doudna | 4 | 0 | 4 |
| Lambda-QuantumX-Photonics | 1 | 1 | 2 |
| Isambard-3 | 1 | 0 | 3 |

Isambard-3's bar is three-quarters representative, which matches its
README ("Built by HPE, not Dell; only the Grace block is sourced"); today
the gallery card cannot show that.

## Motivation

The gallery is where a visitor decides which setup to open. A real
miniature tells them what kind of drawing waits (six racks in a row,
a vault behind a gap, a fabric over a GPU wall), and the basis bar tells
them how much of it is reported fact. Both come from data the pages
already hold, so the gallery can never drift from them again.

## Current state

- `CustomerSetup/index.html` (`add-ai-factory-twins`, `5f368ec`): ten
  `<a class="card">` blocks, each with `<div class="thumb"><svg
  viewBox="0 0 300 90">` and hand-written `rect`/`line` elements in hex
  colours.
- Each `CustomerSetup/<Folder>/setup.html` has one diagram `<svg
  viewBox="0 0 1060 H" role="img">` (H from 500 to 690) with `data-wt`
  groups, and a block table whose rows carry
  `<span class="basis sourced|inferred|representative">`.
- `CustomerSetup/shared/setup.css` styles the basis spans and the dashed
  representative blocks; `CustomerSetup/tests/test_links.py` already
  checks that every page keeps its basis tags
  (`test_pages_carry_the_contract`).
- `e2e/check_diagram_contrast.py` checks diagram colour contrast.
- `scripts/build_site.sh` copies the pages into the hosted site.
- `future_enhancements/13` (built) gave every twin a generated
  `thumb.svg` through `scripts/gen_thumbnails.py --check` for the twins'
  landing page; it does not cover the CustomerSetup gallery. This item
  follows the same pattern (generated, `--check` in the tests).

## Proposed design

1. **`CustomerSetup/scripts/thumbs.py`** (standard library only, like
   `photo_strip.py`): for each folder, parse `setup.html`, take the first
   diagram `<svg>`, keep `rect`, `line`, `path`, `polyline`, `polygon` and
   `circle` with their geometry, `stroke`, `fill`, `stroke-dasharray` and
   `transform`, drop `text`, `title`, event attributes and `data-*`, set
   `viewBox` to the page's own and `width="300"`, and set a minimum
   stroke width of 2 page units so thin lines survive the 0.283 scale.
   Count the basis spans in the block table.
2. Write the result into `index.html` between
   `<!-- thumb:<Folder> -->` and `<!-- /thumb -->` markers, so the file
   stays hand-editable and the script is idempotent.
3. **Basis bar:** a `<div class="basis-bar">` with three `<span>`s whose
   `flex-grow` is the count, using the same colour tokens as the pages'
   basis spans, and a text line under it, for example
   "3 sourced · 2 inferred · 1 representative". The words carry the
   meaning; colour only repeats it.
4. Keep the dark diagram background inside the thumbnail (the pages draw
   dark diagrams inside light chrome), and keep the card's Dell
   clean-design chrome as it is.
5. Add `aria-hidden="true"` to the miniature (the card's heading and
   one-idea line already describe it) and put the counts in the card's
   accessible text.

## Implementation steps

1. Write `thumbs.py` with a `--check` mode that exits non-zero when
   `index.html` differs from what it would write.
2. Run it, review the ten miniatures at 300 px, and tune the minimum
   stroke width if a dense page (xAI-Colossus, 45 shapes; Isambard-3, 43)
   turns to noise.
3. Add the basis-bar styles to `CustomerSetup/shared/setup.css` (or the
   gallery's own style block) with the page tokens.
4. Add `test_gallery_thumbs_are_current` to `test_links.py` (runs
   `thumbs.py --check`) and `test_basis_bar_matches_pages` (bar counts
   equal the page's span counts).
5. Add the gallery to `e2e/check_diagram_contrast.py`'s page list and
   check the hosted build with `scripts/build_site.sh`.

## Acceptance criteria

- Every card's thumbnail is generated from its page's diagram; no
  hand-typed hex rectangles remain in `index.html`.
- Representative (dashed) blocks are dashed in the thumbnail.
- Each card shows a basis bar whose counts equal the page's tags, with
  the counts in words.
- `thumbs.py --check` passes in the tests; changing a page's diagram
  without regenerating fails them.
- Contrast check passes; the hosted build shows the same gallery.

## Effort estimate

M (about 4 to 5 hours). The SVG subset is small and the pages are
consistent (one diagram each, same width). The time goes into making ten
dense diagrams legible at 28 % scale and into the two tests.

## Risks

- A page that later adds a second `<svg>` (for example a legend) before
  the diagram. The script takes the one with `role="img"` and an
  `aria-label` ending in "diagram", and fails loudly otherwise.
- Dense miniatures can read as texture. If tuning the stroke width is not
  enough, the script can keep only the `data-wt` group outlines.
- DCI-334 changes the same cards' twin chips; build whichever comes
  second on top of the first, since both use generated blocks between
  markers.

## Status history

- 2026-12-15: Proposed (catalog run, 08:00 ET slot). Thumbnail markup,
  viewBoxes, shape counts and basis counts read on `add-ai-factory-twins`
  (`5f368ec`).
- 2026-12-15: Approved by John. He wrote "approve all DCI that has not
  been implemented yet" in the channel at 02:27 UTC on 2026-12-16 (21:27 ET
  on 2026-12-15), covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
