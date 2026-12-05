# 40. Budgets for bundle size and trace payloads

- **Category:** Verification
- **Effort:** small (a day or two)
- **Status:** built 2026-12-05 — `scripts/check_budgets.py`, `budgets.json` (109 rows, ceilings about 20% above the build of this date), `twinkit/tests/test_budgets.py` and a `budgets` CI job that publishes the table. Not yet run on a GitLab runner.

## Problem

Nothing limits how large a frontend bundle or a trace response grows. The static site multiplies both by ninety, and a trace with a full table on every step can reach megabytes.

## Proposal

Record each frontend's gzip size and each trace endpoint's response size, and fail when either grows past a stated budget.

## Design notes

- `scripts/check_budgets.py` reads `dist/` and calls each trace endpoint in-process.
- Store budgets in `budgets.json` with the current value and a ceiling about 20% above.
- Print a table sorted by size.

## Acceptance checks

- A deliberately bloated trace fails the check.
- The table is published as a CI artifact.

## Risks and open questions

- Budgets set too tight become noise; revisit them when a twin legitimately grows.
