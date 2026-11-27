# 32. Reading levels for the catalog and use cases

- **Category:** Teaching
- **Effort:** large (several weeks)
- **Status:** proposed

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
