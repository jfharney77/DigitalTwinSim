# IMP-035 Fit every label inside its box on the CustomerSetup drawings

- **Category:** Visual
- **Visual:** yes
- **Priority:** P1
- **Effort:** M (2-6 h)
- **Scope:** CustomerSetup/

## Problem
The hand-placed SVG text on the customer drawings runs out of its boxes. A headless render of each `CustomerSetup/*/setup.html` at 1440 px, comparing every `<text>` with the smallest box containing its start, flagged 9 of the 10 pages (only Lambda was clean). Largest overshoots: TACC-Horizon 331 px (the "Bring-up order" line), McLarenRacing 225 px, Rackspace 211 px, RHB-Bank 186 px. On xAI-Colossus the line "3.2 Tb/s of GPU NICs per server ..." runs under the SPINE box, "TRAINING DATA TIER ... every rack" runs under the "representative" pill, and the twins line leaves the GPU RACKS box. NERSC's "3 drawn · real count unpublished" pill is 6 px too narrow. At 390 px the xAI and NERSC pages also scroll sideways (document width 714 and 713 px). `CustomerSetup/tests/test_links.py` checks links, not geometry.

## Proposed change
- Every label sits inside its block with at least 8 px of padding. Long lines break into two `<text>` rows and the block grows downward; font sizes stay as they are.
- Pills size to their text.
- On phones the drawing sits in its own horizontally scrollable frame, so the page body never scrolls sideways.
- Walkthrough dimming (`setup.js`) keeps working: new rows go inside the same `<g data-wt>` group.

## Implementation steps
1. Add `e2e/customer_fit.check.mjs`: load each setup page from disk, report any text whose box crosses its containing rect or an unrelated rect, and any `scrollWidth > clientWidth` at 390 px.
2. Run it to get the list, then edit the SVG in each of the nine `setup.html` files.
3. Wrap each drawing SVG in a scroll container styled in `CustomerSetup/shared/setup.css`.
4. Document the check in `CustomerSetup/README.md`.

## Acceptance criteria
- The check reports zero spills on all ten pages at 1440 px.
- No setup page has horizontal page scroll at 390 px.
- `python3 CustomerSetup/tests/test_links.py` still passes.

## Risks
The measurement is a heuristic and may flag a label meant to straddle a box; allow an explicit opt-out attribute. Glyph widths depend on the installed monospace font, so keep the 8 px margin.
