# DCI-316 Draw the watts on NvidiaGraceCPU's NodeView: a watt tag on every LPDDR5X bank with the DIMM yardstick's figure ghosted beside it (8 W against 40 W at full load), memory connections as wide as the bandwidth they carry, a three-part ledger strip on the module outline (468 / 32 / 100 W), and the rack strip marked at 33 and 27 nodes with the six-node gap hatched

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-14

## Summary

NvidiaGraceCPU's whole argument is watts: memory on the module draws
one-fifth of what DIMMs would, so a 20,000 W rack holds 33 nodes instead of
27. The engine computes every one of those figures on every step
(`cores_watts`, `memory_watts`, `rest_watts`, `node_watts`,
`memory_bandwidth_gbps`, `nodes_within_budget`, and the counterfactual's
`cf_memory_watts`, `cf_node_watts` and `cf_nodes_within_budget`). The map,
`NodeView.tsx`, shows none of them. It lights regions, draws five identical
connection lines per bank, a feed bar with "N W in use", and a rack strip
of 42 ticks filled up to `racked`. The numbers live in the shared counters
and ledger under the map, so the reader has to carry them across.

This item puts the numbers where the parts are:

1. **A watt tag on each memory bank**, with the DIMM yardstick's figure as
   a dashed ghost bar beside it: 8 W against 40 W per bank at full load
   (32 W and 160 W over four banks), 2 W against 10 W at idle.
2. **Connections as wide as the bandwidth.** The five lines per bank
   become one band whose width is the bank's share of
   `memory_bandwidth_gbps` (250 GB/s per bank at load, two banks per
   processor), so idle and off read as thin and empty.
3. **A ledger strip along the top edge of the module outline**, split
   cores / memory / rest in proportion to the node ledger (468 / 32 / 100 W
   at load), with the memory segment's DIMM length (160 W) drawn as a
   dashed overrun past the end of the strip.
4. **Two marks on the rack strip**: a solid "fits" mark after position 33
   (`nodes_within_budget`, 19,800 W) and a dashed "with DIMMs" mark after
   position 27 (`cf_nodes_within_budget`, 19,656 W), with positions 28 to
   33 hatched and labelled "6 nodes, 864 cores the slots would cost".

## Motivation

- The twin's hero counters are a slot count of 0 and an upgradable
  capacity of 0. They state the price well, but the saving is a ledger
  that only appears as a number under the map. A reader looking at the map
  sees memory banks and lines, not why they matter.
- The compare view (`#compare`) already draws the DIMM node beside this
  one; the ghost bars bring the comparison into the single view as well,
  so the lesson survives a reader who never opens compare.
- No catalog item has touched NvidiaGraceCPU's map. DCI-198 adds a power
  and roofline model behind a cap and does not draw on `NodeView`.

## Current state

- `NvidiaGraceCPU/frontend/src/components/NodeView.tsx` (375 lines on
  `add-ai-factory-twins`): `links` draws `LINES_PER_BANK = 5` lines per
  on-module bank, lit when both bank and processor are active; the module
  outline is the bounding box of `onModule` regions with the caption
  "ONE MODULE · no DIMM slots"; the `feed` region draws a budget bar; the
  `rack` region draws `RACK_POSITIONS = 42` ticks from a `RackFill`
  (`racked`, `online`, `watts`, `budget`).
- `NvidiaGraceCPU/backend/app/models.py`, `WattsState`: carries every
  number the drawing needs, listed above, plus `memory_on_module_gb`.
- `NvidiaGraceCPU/backend/app/engine.py`: `MEMS` names four banks
  (`mem-a-1`, `mem-a-2`, `mem-b-1`, `mem-b-2`), `node_ledger()` returns
  (468, 32, 100) at load and (90, 8, 60) at idle; the DIMM ledger is
  (468, 160, 100) and (90, 40, 60). `NODES = 33`, `CF_NODES = 27`.
- `App.tsx` passes `rack` and `active` to `NodeView` but not the step's
  ledger.

## Proposed design

All drawing; no engine change. The figures come from the step, split per
bank in a pure helper so the split is tested and the component stays a
renderer.

### `frontend/src/nodeGlyphs.ts` (new, pure)

```ts
export interface BankTag { id: string; watts: number; dimmWatts: number; gbps: number }
export function bankTags(step: WattsState, bankIds: string[]): BankTag[]
// watts = memoryWatts / banks, dimmWatts = cfMemoryWatts / banks,
// gbps = memoryBandwidthGbps / banks (all exact divisions in this trace)

export interface LedgerSegment { part: "cores" | "memory" | "rest"; from: number; to: number }
export function ledgerStrip(step: WattsState): { segments: LedgerSegment[]; dimmOverrun: number }
// fractions of nodeWatts; dimmOverrun = (cfMemoryWatts - memoryWatts) / nodeWatts

export function rackMarks(step: WattsState): { fits: number; withDimms: number; gapCores: number }
// fits = nodesWithinBudget, withDimms = cfNodesWithinBudget, gapCores = (fits - withDimms) * 144
```

The helper returns zeros on steps where the node is off or absent, so the
map draws nothing extra there.

### `NodeView` changes, behind an optional `ledger?: WattsState` prop

- Bank tags: a small pill above each bank, "8 W", with a dashed ghost bar
  under it scaled so 40 W is the bank's own width. Tags use the memory
  kind's colour; ghosts use the `ghost` kind's dashed stroke.
- Bandwidth bands: one rect per bank-to-processor gap, height
  `bank.h × gbps / 500`, so a bank at its share of 500 GB/s per processor
  fills half its own height. Lit as the lines are today.
- Ledger strip: a 1.2-unit-high bar on the outline's top edge, three
  segments, with the dashed overrun for the DIMM memory segment. The
  caption moves above the strip.
- Rack marks: two vertical marks in the rack region and a hatch pattern
  (`<pattern>`, defined once) over positions 28 to 33, with the caption
  under the strip.
- Without `ledger`, the map draws exactly as today (the compare view's
  right-hand map passes none).

## Implementation steps

1. Write `nodeGlyphs.ts` and `nodeGlyphs.test.ts` with Vitest cases on the
   trace fixture: at the `load` step, bank tags 8 / 40 W and 250 GB/s each,
   ledger fractions 0.78 / 0.0533 / 0.1667 with overrun 0.2133; at idle,
   2 / 10 W; rack marks 33, 27, 864 cores on every step from the first
   racked node; all zeros on the off steps.
2. Add the `ledger` prop and the four layers to `NodeView`, each in its
   own `<g>` with a class name, drawn above the regions and under
   `overlay`.
3. Pass the current step from `App.tsx`; leave the compare map without it.
4. Check the twin's `svg_contrast` and keyboard e2e checks still pass, and
   that the screen-reader text (from `useAccessibleMap`) gains each bank's
   watt figure.
5. Update the twin's README "Where the idea is carried" table with a
   "Map" row.

## Acceptance criteria

- At the full-load step, each bank shows 8 W beside a 40 W ghost, the
  bands are equal and half their bank's height, the strip reads
  468 / 32 / 100 with a 128 W dashed overrun, and the rack shows 33 and 27
  with six hatched positions labelled 864 cores.
- At idle the tags read 2 W and 10 W and the bands are thinner (the engine's
  idle bandwidth figure, whatever it is).
- With `ledger` omitted the SVG is byte-identical to today's (snapshot
  test).
- `npm run build` and the twin's Vitest suite pass; no backend file changes.

## Effort estimate

M (3 to 5 hours): one pure helper with tests and four SVG layers in an
existing component. The numbers are already on the step, so there is no
model work; most of the time is layout at the map's small unit scale.

## Risks

- The map's coordinate units are small; tags can crowd the banks.
  Mitigation: hide the pills below a zoom threshold (the pan-zoom hook
  already exposes the camera) and keep the bands.
- The 40 W ghost rests on NVIDIA's one-fifth claim, as the counterfactual
  does. The ghost's tooltip says so, in the same words as the compare
  view.
- The fault and swap steps are a what-if (DCI-020 relabel). The bank tags
  on those steps follow the engine and need no special case, but the
  hatched gap stays drawn, because the rack budget does not change.

## Status history

- 2026-12-14: Proposed (catalog run, sixty-fourth batch). Figures read
  from `NvidiaGraceCPU/backend/app/engine.py` and `models.py` on
  `add-ai-factory-twins` (`5f368ec`).
- 2026-12-15: Approved by John. He wrote "approve all DCI that has not
  been implemented yet" in the channel at 02:27 UTC on 2026-12-16 (21:27 ET
  on 2026-12-15), covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
