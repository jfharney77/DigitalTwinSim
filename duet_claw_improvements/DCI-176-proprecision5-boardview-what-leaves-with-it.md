# DCI-176 Draw what leaves with each part on DellProPrecision5's BoardView: a hatched "leaves with it" set for the selected part (5 soldered parts and the mainboard for any one of them, the module alone for the memory), solder and screw marks on every part, and the memory as installed, usable and paged bars

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-10

## Summary

The Pro Precision 5 twin's whole lesson is `repair_ledger()`: what leaves the
machine when one part is replaced. Today the answer only reaches the reader
as two counters (`partsRetired`, `mainboardsReplaced`) and the copy.
`BoardView` draws every region the same way whether it is soldered, a
module or a separate chassis part, so the map cannot show *why* the
counter is 0.

This item makes the ledger visible on the map itself, with three layers and
no backend change:

1. **Attachment marks.** Every region carries a small glyph from its
   `attach` field: a row of solder dots along the bottom edge for
   `soldered`, two screw heads for `module`, a latch tab for `separate`.
   The reader can see at a glance that the memory is the only main silicon
   with screws.
2. **"Leaves with it" lens.** Selecting a part draws a hatched outline over
   every region in `repair_ledger(anatomy, selected).parts_retired`, plus a
   hatched mainboard outline when `mainboards_replaced` is 1, and a tag
   ("leaves alone" or "takes the mainboard and 4 other parts"). Computed from
   the anatomy the backend already sends, by a TypeScript port of the
   ledger that is checked against the backend's numbers.
3. **Memory bars.** A three-bar strip under the map from the current
   `UpgradeState`: installed GB, usable GB and paged-to-disk GB, so the
   `fit` to `train` stretch (64 GB installed, 0 usable) reads as two bars
   that disagree.

## Motivation

- The twin's invariants say "the ledger does not flatter the product" (the
  graphics memory really is soldered). Today a reader has to read the test
  file to see it. With the lens, selecting the GDDR7 hatches the processor,
  graphics chip, connector and charging circuit too.
- `future_enhancements/assets/visual_adoption.json` marks this twin's
  `compare` overlay as "planned", because the soldered counterfactual has no
  ghost part on the map. That plan is about the counterfactual machine. This
  item is about the real machine and is a prerequisite for it: the lens's
  `retireSet()` is the function the compare overlay would call on the
  counterfactual anatomy.

## Current state

Read on `add-ai-factory-twins` (head `5a22ed8`), unchanged on `main`
(the twin is not on `main`).

- `DellProPrecision5/backend/app/engine.py`: `repair_ledger(anatomy,
  part_id)` returns every soldered region and one mainboard for a soldered
  part, else the part alone; `soldered_counterfactual()` flips the memory's
  `attach`.
- `DellProPrecision5/backend/app/anatomy.py`: ten regions. Soldered:
  `dgpu`, `vram`, `soc`, `connector`, `charger` (five). Module: `lpcamm2`,
  `ssd`. Separate: `thermal`, `battery`, `base-cover`.
- Running the engine unchanged gives, per region (real anatomy |
  counterfactual): every soldered part 5 parts and 1 mainboard | 6 and 1;
  `lpcamm2` 1 and 0 | 6 and 1; `ssd`, `thermal`, `battery`, `base-cover`
  1 and 0 in both.
- `simulate()` gives nine states. Installed / usable / paged GB:
  `running` 16 / 16 / 24, `shutdown` 16 / 0 / 0, `open` 16 / 0 / 0,
  `remove` 0 / 0 / 0, `fit` 64 / 0 / 0, `close` 64 / 0 / 0, `train`
  64 / 0 / 0, `boot` 64 / 64 / 0, `upgraded` 64 / 64 / 0.
- `DellProPrecision5/frontend/src/components/BoardView.tsx` (235 lines)
  derives the mainboard outline from the soldered regions' bounding box and
  draws the empty slot while `memoryOut`; it has `selected` and `onSelect`
  but draws nothing for the selection beyond the accent stroke.
- `App.tsx` renders `BoardView` twice (trace page and anatomy page).

## Proposed design

New file `DellProPrecision5/frontend/src/ledgerGlyphs.ts`:

```ts
export type Attach = "soldered" | "module" | "separate";
export interface RetireSet { parts: string[]; mainboard: boolean; }
export function retireSet(a: LaptopAnatomy, partId: string): RetireSet;
export function attachMarks(r: BoardRegion): Mark[]; // dots, screws or a tab
export function memoryBars(s: UpgradeState, maxGb: number): Bar[]; // 3 bars
export function lensTag(set: RetireSet): string;
```

- `retireSet` mirrors `repair_ledger` line for line (soldered → every
  soldered id and `mainboard: true`; else `[partId]`). A Vitest fixture
  copies the backend's per-region table above, generated once by a script
  that runs `repair_ledger` for every region, so a drift between the two
  implementations fails a test.
- `attachMarks`: solder dots at 1.2-unit pitch along the bottom edge
  (`max(2, floor((w − 2) / 1.2))` dots), two screw circles of radius 0.6
  at the module's short-edge midpoints, a 2 × 0.8 tab on the right edge for
  separate parts. Marks are `pointerEvents="none"` and hidden below the
  label threshold that `BoardView` already uses, so small regions stay
  legible.
- Lens: a `<pattern>` of 45° hatching in `var(--accent)` at 35 % opacity
  over each retired region, and a dashed hatched outline on the board rect
  when `mainboard` is true. The tag sits under the map in the existing 4-unit
  footer band.
- Memory bars: three horizontal bars scaled to 64 GB, labelled with the
  numbers; paged bar drawn in the storage kind colour, because the paged
  gigabytes live on the SSD.
- `BoardView` gets two optional props, `lens?: boolean` and
  `upgrade?: UpgradeState`. With neither, its SVG is byte-identical to
  today's (checked by a snapshot test), so the anatomy page and the tour do
  not change unless they opt in.

## Implementation steps

1. Write `scripts/dump_ledger.py` (or a pytest helper) that prints the
   per-region ledger table as JSON; commit the JSON as the Vitest fixture.
2. Write `ledgerGlyphs.ts` and `ledgerGlyphs.test.ts`: the ten-region
   table, `memoryBars` on all nine states (installed 16, 16, 16, 0, 64, 64,
   64, 64, 64; usable 16, 0, 0, 0, 0, 0, 0, 64, 64; paged 24, 0, …, 0), and
   `lensTag` strings.
3. Add the attachment marks layer to `BoardView` behind `lens`.
4. Add the hatch pattern, the board outline hatch and the tag.
5. Pass `lens` and the current state from the trace page in `App.tsx`;
   leave the anatomy page and tour untouched.
6. Snapshot test: `BoardView` without the new props renders the same SVG as
   before.
7. Add a sentence to the README's "Geometry" section and to
   `visual_adoption.json`'s reason for this twin.

## Acceptance criteria

- Selecting any of the five soldered parts hatches exactly those five
  regions plus the mainboard outline, and the tag reads "takes the
  mainboard and 4 other parts".
- Selecting `lpcamm2` hatches only the module; selecting `ssd`, `battery`,
  `thermal` or `base-cover` hatches only itself.
- The Vitest ledger fixture equals the backend's `repair_ledger` output for
  every region.
- During `fit`, `close` and `train`, the installed bar is full (64 GB) and
  the usable bar is empty; during `running` the paged bar reads 24 GB.
- `BoardView` with no new props is byte-identical to today; `npm run build`
  and the backend tests pass; no backend file changes.

## Effort estimate with reasoning

M (about 4 to 5 hours). One pure helper with a fixture copied from the
backend, three SVG layers in a component that already has the geometry and
selection, and a snapshot guard. No engine change, so no golden digest
update.

## Risks

- **Two ledgers drifting.** The TypeScript `retireSet` duplicates the
  backend rule. The fixture test is the guard; if the anatomy grows, the
  fixture script must be re-run.
- **Clutter.** Ten regions with marks and hatching can crowd a 105 × 69
  view. Marks hide on regions too small for a label, and hatching is drawn
  only for the selected part.
- **Overlap with the planned compare overlay.** This item deliberately
  stops at the real machine; the counterfactual ghost stays with the
  compare plan.

## Status history

- 2026-12-10: Proposed (04:00 ET slot). Ledger and state numbers from running
  the unchanged engine on `add-ai-factory-twins`; the Pro Precision 5 twin
  had no catalog item before.
- 2026-12-10: Approved. John wrote "Approve all" in the channel at 03:25
  UTC on 2026-12-11, covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
