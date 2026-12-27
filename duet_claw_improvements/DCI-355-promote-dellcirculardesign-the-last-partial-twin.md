# DCI-355 Promote DellCircularDesign, the repo's only `partial` component, to `built`: two of the three gaps `docs/LIFECYCLE.md` gives are already closed (its trace prose is leveled and its spec says built), the third is a per-component CLAUDE.md file it never got, and its README's other gap (no CustomerSetup page) is not something `built` requires

- **Category:** Other
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** S
- **Added:** 2026-12-16

## Summary

`components.json` lists 131 components as `built`, 3 `reference`,
2 `scaffold`, 4 `archived` and exactly one `partial`: DellCircularDesign.
The status matters beyond a label: `scripts/dev.sh --list`, the tables in
`CLAUDE.md` and `README.md`, and the gallery sort by it, so the one twin
whose trace *closes* (every kilogram reused, reclaimed or lost) is listed
as unfinished.

The reasons on record no longer hold:

- `docs/LIFECYCLE.md` says it is partial because "its trace steps are
  unleveled, its spec still says 'spec only', and `CLAUDE.md` has no section
  for it". On `add-ai-factory-twins` head `5f368ec`, the twin has
  `backend/app/leveling.py` and `tests/test_leveling.py`, its engine imports
  `L` from it, its README says "Trace prose is authored at all five reading
  levels", and `initial_spec.md` opens "Status: **built** (backend,
  frontend, trace prose at all five reading levels, and a narrated
  `#tour`)".
- The root `CLAUDE.md` no longer has per-twin sections at all: per-component
  guidance moved to `<Component>/CLAUDE.md` files ("Where the rest of the
  guidance lives"). DellCircularDesign has none; DellFortZero, built in the
  same loop iteration, does.
- Its README's `## What's missing` block lists that CLAUDE.md gap and "No
  `CustomerSetup/` page uses the twin yet". `LIFECYCLE.md`'s rule for
  `built` is "backend, frontend, tests, reading levels, documentation", with
  the suite green and the frontend building; a CustomerSetup page is not in
  it, and many built twins appear on none.

## Motivation

- One status change makes every listing honest, and empties the `partial`
  bucket that `gen_components.py` guards with a rule.
- The CLAUDE.md file is the useful part: it loads when an agent works in
  that directory, and this twin's mass-ledger invariants are exactly what a
  careless refactor would break.
- No catalog item covers it; DCI-200 (lever ranking) is the only other
  DellCircularDesign item.

## Current state

- `scripts/gen_components.py`, `EDITORIAL`: `"DellCircularDesign":
  ("lifecycle", "partial", "A product's material ledger, which closes rather
  than ends.")`.
- `DellCircularDesign/README.md` opens with the `## What's missing` block
  and "Status in `components.json`: **partial**".
- `docs/LIFECYCLE.md`, "Where things stand", carries the stale paragraph
  above and a count line ("3 `reference`, 38 `built`, 1 `partial`, 7
  `scaffold`") from before the November triage.
- `DellCircularDesign/` has `backend/` (engine, leveling, tour, viz and
  eight test files with a golden digest), `frontend/` (LoopView and the
  usual pages), `scripts/`, `sources.json`; no `CLAUDE.md`.
- `.gitlab-ci.yml` and `ports.json` already list it.

## Proposed design

1. Write `DellCircularDesign/CLAUDE.md` in the shape of
   `DellFortZero/CLAUDE.md`: run and test commands, ports 8024/5197, the
   phase order, and the invariants from the README and `test_engine.py`
   (the mass ledger closes on every step; reused + reclaimed + lost equals
   what entered; the recover step opens the ledger and the tour's signature
   beat `#tour/disassembly` pins it).
2. Run the twin's suite (`pytest DellCircularDesign`) and its frontend
   build; record the result. If either fails, stop and record what failed:
   the twin stays `partial` with that as its one-line reason.
3. Remove the README's `## What's missing` block and its status line.
4. Set `EDITORIAL["DellCircularDesign"]` to `built`; run
   `python3 scripts/gen_components.py` and `python3 scripts/gen_docs.py`.
5. Replace `LIFECYCLE.md`'s stale "one partial component" paragraph with a
   dated line saying DellCircularDesign was promoted and why, and point the
   count at `components.json`.

## Implementation steps

As above, in one commit; CI's `component-index` job (`--check` on both
generators) proves the regeneration was done.

## Acceptance criteria

- `components.json` has 0 `partial` components; `gen_components.py --check`
  and `gen_docs.py --check` pass.
- `pytest DellCircularDesign` is green and its frontend builds, both at the
  commit that flips the status.
- `DellCircularDesign/CLAUDE.md` exists and every invariant it lists is
  asserted by a test it names.
- `LIFECYCLE.md` no longer gives reasons that the code contradicts.

## Effort estimate

S, about 1.5 hours: one short guidance file written from the README and
tests, one status flip, two generator runs and a doc paragraph.

## Risks

- `15ddf9c5` changed only this twin's `styles.css` (13 lines removed),
  and its engine runs at the head, but the frontend build must still be
  checked there; if it fails, the flip waits (DCI-234's import check would
  catch a missing file).
- Someone may want the CustomerSetup page anyway; it can be a separate
  item, since `built` does not need it.

## Status history

- 2026-12-16: Proposed (catalog run, 00:00 ET slot, started from the
  channel). Facts read from `add-ai-factory-twins` head `5f368ec`.
- 2026-12-27: Approved by John ("Yes, update the catalog", 11:29 UTC, in answer
  to a question about approving DCI-351 to DCI-406).
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
