# IMP-176 NvidiaKyber800VDC: show where the 123.6 kW is lost, as a heat mark at each stage on the map

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** M
- **Scope:** `NvidiaKyber800VDC/frontend/src/components/PathView.tsx`, `App.tsx`

## Problem
At full load one megawatt-class path takes in 1,020.3 kW and delivers 896.8. The 123.6 kW between them is the twin's argument, and `e2e/artifacts/NvidiaKyber800VDC/step-8.png` shows it only as totals and a table. The map is a chain of equal-looking blocks. Nothing on it says that the regulator at the chip loses more than the other four stages together, or that the row busbar everyone talks about loses almost nothing.

The backend already serves the split. The `ledger` rows carry `lossWatts` and a `regionId` for each stage: rectifier 15,305 W, busway 5,026, rack busbar 258, DC/DC 24,994, regulator 77,980. `App.tsx` passes them only to `LedgerTable`.

## Proposed change
Draw one heat mark leaving each stage, all on one scale. A mark is a short bar of fixed thickness whose length is the loss, with a wavy end so it cannot be mistaken for the power line. The largest, at the regulator, is 4.5 map units long. The busbar's would be too short to see, so it is a tick with its figure. Each mark carries its kilowatts.

The marks point away from the power path: down from the rectifier and busway into free space, right from the two converters. A caption gives the sum, which equals `lossWatts`.

## Implementation steps
1. Pass `ledger` to `PathView`.
2. Add a pure `heatMarks(ledger, regions, scale)` helper, with a minimum tick and a flag for it.
3. Draw marks only on steps where `gridWatts` equals the ledger's first `inWatts`.
4. Recompute from the posted ledger when the reader moves the path controls.
5. Add a unit test that the marks sum to the step's `lossWatts`.

## Acceptance criteria
- Mark lengths are proportional to `lossWatts`, except the flagged tick.
- The printed figures sum to the step's total loss within rounding.
- Steps 0 to 6 show no marks.
- No mark overlaps a label, the ghost 54 V parts or the copper drawing.
- `scripts/smoke.sh NvidiaKyber800VDC` and `e2e/run_check.sh flowpath NvidiaKyber800VDC` pass; no golden changes.

## Risks
Step 6 runs at part load, and the served ledger is for full load only. Showing the split there needs a per-step backend field, which this item leaves out. The stage efficiencies are the twin's own labelled values, so reuse the table's wording for what is sourced. There is little room right of the converters; the marks may need to sit under their names.
