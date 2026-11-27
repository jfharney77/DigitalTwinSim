# 41. Machine-readable sources for every twin

- **Category:** Content and provenance
- **Effort:** medium (about a week)
- **Status:** built 2026-11-25 — `scripts/gen_sources.py` writes `<Component>/sources.json` for all 109 components with a backend (`--check`, `--report`); `twinkit/tests/test_sources.py` rides in the root suite. Not done: the README sources sections are not generated from the file, `supports` and `dateAccessed` are empty except where a verification pass filled them, and 800-odd entries read `unrecorded`.

## Problem

Each twin's README lists what was opened, read second-hand and not opened, in prose. The split cannot be queried, aggregated or checked, and `CustomerSetup/` already solved this with `sources.json`.

## Proposal

Give every twin a `sources.json`: URL, title, publisher, access date, how it was read, and the claims it supports, with claim ids referenced from the anatomy sources and catalog.

## Design notes

- Reuse `CustomerSetup`'s schema and its coverage test.
- "How it was read" is an enum: opened, summarised, search-excerpt, mirror, not-opened.
- Generate the README's sources section from the file so they cannot disagree.

## Acceptance checks

- Every URL in a twin's prose appears in its `sources.json`.
- A repo-wide report lists claims resting only on search excerpts.

## Risks and open questions

- Backfilling ninety twins is slow; require it for new twins now and backfill by family.
