# 32. Reading levels for the catalog and use cases

- **Category:** Teaching
- **Effort:** large (several weeks)
- **Status:** partly built 2026-12-05 — levels 1 and 5 authored for region descriptions, use-case narratives and the main catalog details on all 90 narrative twins (about 3,500 strings). Option summaries, sourcing notes, rationales, strings computed from engine numbers and the most caveat-dense NVIDIA entries still read at level 3, on purpose. Whether category blurbs were done varies by twin.

## Problem

Overviews, trace steps and tours are authored at several levels. Region descriptions, catalog entries and use-case narratives fall back to level 3 everywhere, so a novice reads plain prose on the trace page and jargon on the next tab.

## Proposal

Extend leveling to the catalog and use-case text, starting with levels 1 and 5.

## Design notes

- Wrap strings in `L(...)`; the mechanism and tests already exist and need no change.
- Author level 1 as a change of register, not a paraphrase; the repo has already caught 21 near-duplicate variants.
- Prioritise the reference twins and the ten most-linked from the course.

## Acceptance checks

- `test_leveling.py` coverage at levels 1 and 5 rises for each twin touched.
- No variant is byte-identical to its neighbour.

## Risks and open questions

- This is a large amount of writing; quality matters more than coverage.
