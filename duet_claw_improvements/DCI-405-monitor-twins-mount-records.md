# DCI-405 A mount record on every monitor twin: panel weight without stand, VESA pattern and Dell's source, in one shared `twinkit` type with a check that every monitor profile carries one, so an arm, a wall mount or a desk-load question reads the same numbers (no monitor twin carries either figure today)

- **Category:** Other
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** S
- **Added:** 2026-12-17

## Summary

The suite has monitor twins in four places (`PhysicsDisplay`'s presets,
`DellUltraSharp52`, `DellAlienwareOLED39`, `DellProP27Conferencing`),
and approved or proposed items add more (DCI-062, 132, 187, 227, 237, 272,
312, 337, 352, 362, 397). None of them records how much the panel weighs
without its stand or which VESA pattern it takes; `git grep` finds
"VESA" only as the name of the standards body (DisplayPort, DisplayHDR,
Adaptive-Sync). Any mounting question, starting with DCI-402's monitor
arm, would have to re-read datasheets in its own code.

This item adds one small type and one check:

- `twinkit/mount.py`: `MountSpec(panel_kg: float, with_stand_kg: float |
  None, vesa_mm: tuple[int, int] | None, source_url: str, read_on: date)`
  with `None` meaning "Dell does not publish it" (for example a monitor
  with an integrated stand), never a guess.
- Each monitor profile gains `mount: MountSpec`.
- A repo-level test walks every twin's monitor profiles and fails when
  one has no `mount`, when `panel_kg > with_stand_kg`, or when the source
  is not a dell.com or delltechnologies.com address.

First row, read for this item: U2724D, 4.49 kg panel only, 6.56 kg with
stand and cables, VESA 100 × 100 mm (Dell's U2724D datasheet, read
2026-12-17).

## Motivation

- Weight and VESA are the two facts every mounting decision needs, they
  are on every Dell monitor datasheet, and they cost one line per
  monitor.
- One shared type keeps an arm twin, a future wall-mount or desk-load
  item and the catalog pages from each carrying a different copy.
- The check catches a monitor twin added later without the data, which
  is how the gap arose.

## Current state (`add-ai-factory-twins` at `5f368ec`)

- No `weight` or VESA-pattern field in any monitor twin's models,
  catalog or presets (searched `PhysicsDisplay`, `DellUltraSharp52`,
  `DellAlienwareOLED39`, `DellProP27Conferencing`, `NvidiaGSync`).
- `twinkit/` already hosts shared physical types (`fluids`) that twins
  import, so a `mount` module fits the existing pattern.
- DCI-402 (this run) is the first consumer.

## Proposed design

- `twinkit/mount.py` as above, plus `fits_vesa(mount, plate_mm)` and
  `in_range(mount, lo_kg, hi_kg)`.
- Add `mount` to each monitor profile with the figure and the datasheet
  address; where a twin has several monitors (PhysicsDisplay presets),
  one record each.
- `tests/test_mount_records.py` at the repo root (the root pytest already
  collects every component) with the three failure conditions.

## Implementation steps

1. Write `twinkit/mount.py` with unit tests (U2724D row; `fits_vesa`
   true at 100 × 100; `in_range` true at 2.2 to 10 kg).
2. Read the panel-only weight and VESA pattern from the Dell datasheet of
   each monitor twin's product and add the records.
3. Add the repo-level check; make DCI-402 read from it if it has landed.

## Acceptance criteria

- Every monitor profile on the branch has a `mount` record with a Dell
  source and a read date; the check fails on a profile without one.
- No record contains a figure that is not on the cited page.

## Effort estimate

S (under 2 hours): one small module, a handful of datasheet lookups and
one test.

## Risks

- Some monitors have stands that cannot be removed or no VESA support;
  `None` must be allowed and shown as "not mountable" rather than failing
  the check.
- Datasheets differ by region; the record should cite the page actually
  read.

## Status history

- 2026-12-17: Proposed (catalog run, 16:00 ET slot, started from the
  channel). Monitor twins searched on `5f368ec`; U2724D datasheet read
  2026-12-17.
- 2026-12-27: Approved by John ("Yes, update the catalog", 11:29 UTC, in answer
  to a question about approving DCI-351 to DCI-406).
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
