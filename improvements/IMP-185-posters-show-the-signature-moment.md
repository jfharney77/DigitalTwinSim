# IMP-185 Posters (gen_posters.py): light the signature step and draw the phases as long as they take

- **Category:** Visual
- **Visual:** yes
- **Priority:** P3
- **Effort:** M
- **Scope:** scripts/gen_posters.py, scripts/posters_pdf.mjs, twinkit/tests/test_posters.py

## Problem
I generated three posters with `scripts/gen_posters.py --html-only` into a temporary folder and rendered them at A3 landscape proportions. The map on a poster is the machine at rest: every block in its family tint, none lit, so a printed VxRail sheet shows thirty equal boxes. The one idea is a sentence above a picture that does not illustrate it.

The trace becomes a two-column list: raw phase ids in bold ("stepdown", "esxi") beside labels. All rows look alike, although the twins teach that one stage is far longer than the rest. On the Kyber poster the insulation check, cost 8 of the trace, gets the same line as a step costing 1. `gather()` reads the phases and the tour's sources, and uses neither the step cost nor the tour's signature step.

## Proposed change
- The map is drawn at the tour's signature step: its lit regions get a 2 pt dark outline and a stronger tint, the others a paler one. A caption under the map names the step: "Shown: primary election".
- The list of phases becomes one horizontal strip across the foot of the map, one segment per step, width by the square root of cost as in the app's `Timeline`, with the label under each segment that has room and the rest listed. The longest step is named. The signature step has a notch.
- The right column keeps the counter and sources, and gains the space the list used.
- Raw phase ids are no longer printed.

State shows by outline weight, so a greyscale printer keeps it. The 9 pt minimum and the one-page rule stay.

## Implementation steps
1. In `gather()` read the tour response, find the signature step and its `traceCursor` and regions.
2. Add lit styling to `draw_map`.
3. Add a strip drawn with the same width rule as `segmentWidths`; port it to Python with a shared test vector.
4. Fall back to today's unlit map for twins with no tour (the physics apps).
5. Extend `test_posters.py`.

## Acceptance criteria
- For every narrative twin the lit set equals the signature step's regions.
- Each poster is one page with no text under 9 pt.
- Strip widths match the app's timeline for the same trace to within 1%.

## Risks
The signature step id lives in each twin's tests and in `CLAUDE.md`, not in a served field, so the generator needs a small table or a new field. Long labels will not fit narrow segments.
