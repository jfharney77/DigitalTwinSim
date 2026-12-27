# DCI-091 Draw the carbon ledger on PhysicsLifecycle's LifecycleView: one block per device and part, use carbon growing beside them, and the bar that always closes

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-06

## Summary

PhysicsLifecycle's circular-design half is a ledger that closes every tick:
total carbon = cumulative embodied + cumulative use, divided by useful
years. The README calls the closing identity the point of the twin. On
screen, `LifecycleView` paints its ten regions with the load ramp the other
Physics twins use (blue idle to red saturated), so the "Carbon ledger
(closes)" block shows a colour and a percent, not a ledger.

This item draws the ledger inside the `ledger` region and a crisis strip
along the `device`, `battery` and `materials` regions: a horizontal bar
whose segments are the first device's embodied carbon, each replacement
part (6, 12, 8 kgCO2e), each whole replacement device (280 kgCO2e), and the
use carbon growing day by day at the end. The bar's right end is the total,
and a tick under it reads "÷ useful years = kg per useful-year". Sealed
against serviceable becomes a difference in bar length you can see: 924 kg
in three blocks of 280 against 440 kg in one block of 246 plus three slivers.

## Motivation

- The ledger region's colour is not a load and its percent is not a
  percent. `engine.py` sets `region_load["ledger"] = min(100, cpy)`, where
  `cpy` is kgCO2e per useful-year. Running `sealed-vs-serviceable` for 2,920
  days: the serviceable laptop ends at 55.1 kg per useful-year and the
  block reads "55%"; the sealed one ends at 231.0 and the block clamps to
  "100%" with the dashed "SATURATED" outline. A kilogram figure is being
  shown as a share of something, and the sealed design's real figure is
  hidden by the clamp.
- The `grid` region does the same with grid intensity as a percent of coal
  (41.2 % for the average grid). That is closer to a fraction, but it is
  still not a load.
- The guided narration says "each crisis becomes a whole new machine, the
  e-waste scale climbs" and "carbon per useful year roughly doubles". The
  run's own figures (below) make the point in a bar: three 280 kg blocks
  against one 246 kg block. Today the reader gets it only from the
  `Instruments` numbers and the log.

Figures from running the engine on `add-ai-factory-twins` at `8a5be8a`,
`Scenario(config=SERVICEABLE or SEALED, duration_d=2920)`:

| Day | Serviceable: event, embodied, use | Sealed: event, embodied, use |
|---|---|---|
| 0 | first device 246.4 kg, use 0 | first device 280.0 kg, use 0 |
| 912 | port part +6 → 252.4, use 52.5 | whole device +280 → 560.0, use 52.5 |
| 1278 | battery part +12 → 264.4, use 73.6 | whole device +280 → 840.0, use 73.6 |
| 1460 | refurbished for a second life | refurb uneconomic (35 %), recycled; use stops at 84.1 |
| 1642 | RAM part +8 → 272.4, use 94.5 | — |
| 2920 | total 440.5 kg, 8.0 useful years, 55.1 kg/yr | total 924.1 kg, 4.0 useful years, 231.0 kg/yr |

(The serviceable first device is 246.4 kg because `chassis_recycled`
applies `recycled_chassis_saving`; the sealed preset has it off.)

## Current state

- `PhysicsLifecycle/frontend/src/components/LifecycleView.tsx` (159 lines):
  `loadColor(pct)` ramp, `inkFor` contrast ink (DCI-035), one rect and
  label per region, a "%" figure on regions at least 20 × 7, a 30-swatch
  legend "colored by load / fill".
- `PhysicsLifecycle/backend/app/engine.py`: `simulate` accumulates
  `embodied_cum`, `use_cum`, `devices`, `ewaste`; `resolve()` adds a part
  or a whole device and logs it; `region_load` maps every region to 0–100.
- `SimState` (`models.py`) already carries `embodied_kg_cum`, `use_kg_cum`,
  `total_carbon_kg`, `useful_years`, `carbon_per_useful_year`,
  `devices_consumed`, `ewaste_kg`, `device_alive`, `on_second_life`.
- `anatomy.py`: regions `coverage`, `sites`, `integration`, `environment`
  (telecom) and `device`, `battery`, `materials`, `grid`, `ledger`,
  `secondlife` (circular).
- `LifecycleView` is shared by both personalities; the telecom regions are
  unaffected by this item.

## Proposed design

### Ledger entries, derived in the frontend

No engine change. A pure helper, `PhysicsLifecycle/frontend/src/ledgerBlocks.ts`:

```ts
type LedgerBlock =
  | { kind: "device"; day: number; kg: number; n: number }   // nth device
  | { kind: "part"; day: number; kg: number; label: string } // port, battery, RAM
  | { kind: "use"; kg: number };                             // one block, grows

function ledgerBlocks(trace: SimState[], log: LogEntry[], upTo: number): LedgerBlock[]
```

Walk `trace[0..upTo]`. The first state's `embodiedKgCum` is device 1. At each
step where `embodiedKgCum` rises: if `devicesConsumed` rose too, it is a
device block of the rise; otherwise a part block, labelled from the log
line at the same day ("A port broke", "The battery wore out", "The RAM
became insufficient"; fallback "part"). The use block is
`trace[upTo].useKgCum`. Invariant (asserted in the helper's tests): the sum
of block kg equals `totalCarbonKg` at `upTo` within the trace's 0.1 kg
rounding, on every step of both presets.

If a future engine change emits explicit entries, the helper becomes a
pass-through; the drawing does not change.

### The bar

Drawn inside the `ledger` region in place of the load fill (the region keeps
its outline, label and keyboard focus):

- One horizontal axis in kgCO2e, scaled so the larger of the two presets'
  final totals fits; when a compare run is loaded (`ComparePanel`), both
  runs share the scale so lengths compare. Without a compare run the scale
  is fixed at 1,000 kg so the sealed run visibly overflows less than it
  would on an auto scale. (Overflow past the region is clipped with an
  arrow and the figure.)
- Device blocks: a solid fill per device, numbered 1, 2, 3. Part blocks: a
  narrow block in a lighter shade with its icon letter (P, B, R). Use: a
  hatched block at the end in the grid's colour, growing each tick.
- Under the bar: "total 440.5 kg ÷ 8.0 useful years = 55.1 kg per
  useful-year", from the state, not recomputed.
- A thin marker at the replacement-cascade point when a sealed crisis adds a
  device, so the playback shows the bar jump.

### Crisis strip

Along the bottom of the `device` region, a day axis 0 to `duration_d` with a
pin at each crisis day (912, 1278, 1642) coloured by outcome: part (green
outline) or device (red fill); the hand-off day (1460) as a ring that is
filled for a second life and crossed for recycled. Pins reuse the
`Timeline` pin colours so the vocabulary matches.

### What the other regions show

`grid` keeps the ramp but its label changes from a percent to the
intensity in kg/kWh from the state's config (no "%"). `materials` shows
e-waste in kg. `ledger` and `grid` stop reading as loads. The legend keeps
"colored by load" only for regions that still show a load and adds a key
for the ledger's device, part and use fills.

## Implementation steps

1. Write `ledgerBlocks.ts` and its Vitest cases (add Vitest to this app's dev
   dependencies if it is not there): the four-row table above for
   serviceable, the three-device sum for sealed, the sum invariant on every
   step of both presets, and a part whose log line is missing.
2. Draw the bar inside the `ledger` region, with the caption from state.
3. Draw the crisis strip in the `device` region.
4. Relabel `grid` and `materials` with their own units; update the legend.
5. Shared scale with `ComparePanel` when a compare run exists.
6. Run the DCI-035 contrast check on the new fills and labels; add the
   component to `e2e/svg_contrast.json` if it is not listed.

## Acceptance criteria

- At day 2,920 of serviceable, the bar shows one device block of 246.4 kg,
  three part blocks of 6, 12 and 8 kg and a use block of 168.1 kg; the
  caption reads 440.5 kg, 8.0 useful years, 55.1 kg per useful-year.
- At day 2,920 of sealed, three device blocks of 280 kg and a use block of
  84.1 kg; caption 924.1 kg, 4.0, 231.0. No "SATURATED" outline appears on
  the ledger region in either run.
- The block sum equals `totalCarbonKg` on every step (test).
- With serviceable and sealed loaded together, the sealed bar is drawn
  about 2.1 times as long as the serviceable one on one scale.
- The telecom personality's map is unchanged (snapshot or golden check).
- Keyboard and screen-reader structure from `useAccessibleMap` still works;
  the ledger region's accessible name includes the total.

## Effort estimate with reasoning

M (about 4 to 5 hours). One pure helper with simple diff logic and tests
(1.5 h), one SVG block inside an existing region plus a strip (2 h),
relabelling and legend (0.5 h), compare scaling and the contrast check
(1 h). No engine, model or golden change.

## Risks

- Deriving parts from jumps relies on one event per day. Two events landing
  on the same day would merge into one block; the helper splits by the log
  lines found that day and the test covers it.
- The sealed run overflows a fixed 1,000 kg scale on long horizons. The clip
  arrow with the figure keeps it honest; an auto scale would hide the
  comparison.
- Every carbon constant is an estimate (the twin's honesty rule). The
  caption carries the same "estimate" badge the `Instruments` figures do.

## Status history

- 2026-12-06: Proposed. `LifecycleView.tsx`, `engine.py`, `models.py`,
  `anatomy.py` and `presets.py` read on `add-ai-factory-twins` at
  `8a5be8a`; the table comes from running the engine on both presets for
  2,920 days.
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing frontend ledgerBlocks.ts and regionPaint.ts. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
