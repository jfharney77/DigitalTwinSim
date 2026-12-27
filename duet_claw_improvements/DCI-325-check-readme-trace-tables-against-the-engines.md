# DCI-325 Keep the READMEs' trace tables honest: `tools/check_readme_traces.py` reads the "## The trace" table in each twin's README (14 twins today), maps its columns to `FabricState`-style fields by a small per-twin key file, and fails when a number in the table no longer matches what `simulate()` returns

- **Category:** Other
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-15

## Summary

Fourteen twins on `add-ai-factory-twins` carry a "## The trace" table in
their README, step by step with the figures the engine produces
(DellPowerScaleH710's day, pool, read ceiling and limiter;
DellPowerEdgeR6715's DIMM count, capacity, bus speed and ceiling; and so
on). Readers, the tour writers and the catalog runs all quote those
tables. Nothing checks them. Goldens (`scripts/golden.py`) pin the engine
against itself, so a change that moves a number updates the golden and
leaves the README quietly wrong.

This item adds one checker. For each twin with a trace table, a small
`readme_trace.json` beside the README names the engine call and maps each
column to a field and a format:

```json
{
  "call": "simulate()",
  "row_key": "phase",
  "columns": {
    "Day":           {"field": "elapsed_days"},
    "Pool":          {"field": "file_pool", "map": {"H710": "h710", "A310": "a310"}},
    "Read ceiling":  {"field": "read_mbps", "format": "int_commas", "strip": " MB/s"},
    "Bound by":      {"field": "read_limiter"}
  }
}
```

The checker parses the markdown table, runs the engine in-process (the
engines are pure, so no server), and reports every cell that disagrees,
with the twin, row, column, README value and engine value.

## Motivation

- The catalog's own specs and every catalog run read these tables as the
  twins' facts; a stale table propagates.
- Ranges like "1 to 6 | 64 to 640 GB" (R6715) and "36,000" with thousands
  separators make naive comparisons fail, so the check needs a little
  structure, but only a little.
- It is cheap insurance on the most-read text in each twin and follows the
  repo's pattern of linters in `tools/` and `scripts/` (`check_twins.py`,
  `check_budgets.py`, `scan_facts.py`).

## Current state

On `add-ai-factory-twins` (`5f368ec`):

- README trace tables in DellConnectrixDCX7, DellOpenManageEnterprise,
  DellPowerEdgeR6715, DellPowerEdgeR6725, DellPowerEdgeR960,
  DellPowerEdgeR9810, DellPowerProtectOne, DellPowerScaleH710,
  DellPowerSwitchS5448F, DellSmartFabricManager, NvidiaConnectX8,
  NvidiaMIG, NvidiaQuantumXPhotonics and NvidiaRunAI.
- `tools/check_twins.py` checks the pattern (modules, scripts, ports,
  engine purity), not content. `scripts/scan_facts.py` and
  `scripts/facts.json` check sourced facts, not traces.
- Spot check this run: the H710 table (7 rows) and the R6715 table (13
  steps, ranges included) both match `simulate()` today when run with
  `PYTHONPATH` set to the repo root so `twinkit` imports. So this is a
  guard, not a fix of a known error.

## Proposed design

- `tools/check_readme_traces.py`:
  1. Find `*/README.md` with a `## The trace` heading; take the first
     markdown table under it.
  2. Load `readme_trace.json` beside it; a twin without one is reported
     as "unchecked" (a warning, not a failure, until all 14 have one).
  3. Import the twin's `backend/app/engine.py` with the repo root on the
     path and evaluate the named call (a whitelist: `simulate()` with
     optional keyword arguments given in the JSON; no `eval` of anything
     else).
  4. Match rows by `row_key` (a phase name or a step number). A README
     row like "1 to 6" expands to those steps and checks every one, with
     "64 to 640 GB" meaning first and last value.
  5. Normalise numbers (strip units and commas, compare integers exactly
     and decimals to the README's shown precision), compare, collect.
  6. Exit 1 on any mismatch, print a table of them.
- Wire into the root `pytest` collection (`scripts/gen_root_pytest.py`
  already generates root tests) so CI runs it.

## Implementation steps

1. Write the parser and the range expansion with unit tests on the R6715
   and H710 tables as fixtures.
2. Write `readme_trace.json` for H710 and R6715; both must pass.
3. Add the other 12 twins' key files one by one; for any mismatch found,
   decide per case whether the README or the engine is right, and fix the
   README (never the engine) in the same commit, naming the mismatch.
4. Hook into the root tests and CI.

## Acceptance criteria

- `python3 tools/check_readme_traces.py` exits 0 on the branch with all 14
  key files present, or lists each mismatch it found and fixed.
- Changing one engine constant that feeds a table (for example H710's
  `drive_seq_mbps`) makes the checker fail with the twin, row and column.
- No twin's engine or golden changes.

## Effort estimate

M (about 4 to 6 hours): the parser and range handling take an hour or
two; the 14 key files take a few minutes each, plus whatever mismatches
turn up.

## Risks

- Some tables are prose-heavy ("not allowed by Dell, unbalanced"); key
  files skip those columns explicitly rather than parsing words.
- Twins whose trace needs a non-default scenario must name it in the key
  file, or the check compares the wrong trace.
- Importing 14 engines in one process can clash on the shared `app`
  package name; load each with `importlib` under a unique module name.

## Status history

- 2026-12-15: Proposed (catalog run, 00:00 ET slot). The 14 READMEs found
  with `git grep "## The trace"` on `add-ai-factory-twins` (`5f368ec`);
  the H710 and R6715 tables checked by hand against `simulate()` and
  found to match.
- 2026-12-15: Approved by John. He wrote "approve all DCI that has not
  been implemented yet" in the channel at 02:27 UTC on 2026-12-16 (21:27 ET
  on 2026-12-15), covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
