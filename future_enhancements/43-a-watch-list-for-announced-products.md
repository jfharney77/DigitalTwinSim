# 43. A watch list for announced products

- **Category:** Content and provenance
- **Effort:** small (a day or two)
- **Status:** built 2026-11-25 — `status_watch.json` (26 rows), `scripts/status_watch.py`, `twinkit/tests/test_status_watch.py`. The scheduled CI job is not wired up.

## Problem

Many twins describe products that were announced and not shipping when built: Kyber, Reflex 2, BlueField-4, the R9810, the M9825 and others. The copy says so with a date, and nothing prompts anyone to look again.

## Proposal

Keep a `status_watch.json` at the repo root: twin, the claim, the date checked, the source, and a date to recheck.

## Design notes

- Populate from the "announced, not confirmed shipping" notes in `CLAUDE.md`.
- A scheduled job lists entries past their recheck date.
- When a status changes, the entry records the old and new wording.

## Acceptance checks

- Every twin whose copy says "announced" has an entry (a test greps for the phrase).
- No entry is more than 120 days past its recheck date.

## Risks and open questions

- Rechecking needs web research; the job only reminds.
