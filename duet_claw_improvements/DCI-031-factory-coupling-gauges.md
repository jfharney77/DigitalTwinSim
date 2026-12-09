# DCI-031 Coupling gauges on PhysicsAIFactory's FactoryView: the lines carry the numbers

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented
- **Effort:** M
- **Added:** 2026-12-04

## Summary

`PhysicsAIFactory/frontend/src/components/FactoryView.tsx` says in its own
header comment that "the mesh is the lesson; keep it visible", yet the mesh is
drawn as four identical grey dashed lines that never change. Turn each
connector into a small gauge that shows the quantity that crosses it, using
fields the engine already emits on every `SimState`, and make the rack grid
show which GPUs are online rather than painting every installed rack the same
tint. Also lift the block labels off fills where they are hard to read.

## Motivation

- The factory's whole argument is coupling: storage supply against compute's
  demand, IT power against the budget, cooling feeding compute. Today the
  reader sees the coupling only as text inside each block (`blockStat`), and
  the lines between blocks carry nothing.
- Every number the gauges need is already on the trace: `storage_demand_gbps`
  and `storage_supply_gbps`, `facility_mw` and `mw_budget`, `power_capped`,
  `fabric_eff_pct`, `pue`, `gpus_installed` and `gpus_online`
  (`PhysicsAIFactory/backend/app/models.py`, class `SimState`). This is a pure
  frontend change.
- The rack grid tints every installed rack by one global `gpu_util_pct`, so a
  failure (`failures_cum` rising, `gpus_online` dropping) leaves the grid
  looking exactly as busy as before. The hero number of this twin is
  `gpu_idle_data_pct`; the picture should show idle capacity, not hide it.
- The block labels are hard to read on the busy end of the activity ramp.
  Computed from the file's own colours with the WCAG 2 formula: label
  `#e8eef7` on the half-busy blue `#2596be` is 2.91:1, on the busy green
  `#5fae4e` 2.35:1, and the stat text `#dce6f2` on that green 2.18:1. WCAG AA
  asks for 4.5:1 (3:1 for large text). On idle slate the same label is
  11.43:1, so the problem appears exactly when the factory is working.

## Current state

- `FactoryView.tsx` (249 lines on `add-ai-factory-twins`, head `41255e5`):
  six regions painted by `regionStatus` with a three-stop ramp, red for
  `limitingRegions`; connectors are hard-coded `<line>` elements with
  `stroke="#3a4a60"` and fixed dash arrays; the rack grid uses
  `statusColor(30 + 70 * util)` for every installed rack.
- The Visual set commit (`aef1dbd`) wrapped the view in `MapFrame` /
  `useAccessibleMap` from `@twinsim/twin-ui`. That must be kept.
- `future_enhancements/10` (Sankeys) and `/11` (flow particles) name pilot
  twins; neither names PhysicsAIFactory, and neither puts a ratio on a line.
  DCI-009 (idle-GPU balancer) is an engine feature on the same twin and does
  not touch this view.

## Proposed design

Three changes, all inside `FactoryView.tsx` plus a few CSS rules.

1. **Connector gauges.** Replace each dashed line with a capped bar along the
   same path, made of two layers: a track (what is needed or allowed) and a
   fill (what is delivered or used).

   | Connector | Track | Fill | Over or short |
   |---|---|---|---|
   | data → compute | `storage_demand_gbps` | `storage_supply_gbps` | short: the unfilled part is hatched and labelled with `gpu_idle_data_pct` |
   | fabric ↔ compute | 100 % | `fabric_eff_pct` | the gap is the communication tax |
   | power → compute | `mw_budget` | `facility_mw` | at the wall when `power_capped`; the cap glyph turns limiting red |
   | cooling → compute | `facility_mw` | `facility_mw / pue` (IT share) | the gap is the cooling and overhead share |

   Fill fraction `f = clamp(fill / track, 0, 1)`; a short link shows `1 − f`
   hatched. Bar thickness is fixed (the ratio is the message, not the volume),
   so nothing rescales when the scenario changes size. Each gauge carries one
   short number at its midpoint (for example `92 % fed`), spelled out at
   reading levels 1 and 2 as the existing `blockStat` does.

2. **Rack grid shows availability.** Of `racks` cells, light
   `round(gpus_online / gpusPerRack)` at the utilization tint, draw
   `installed − online` as outlined "down" cells (no fill, a diagonal), and
   keep not-yet-installed cells as today. Order is deterministic (down racks
   fill from the end of the grid), so the same trace always draws the same
   picture.

3. **Readable labels.** Put block labels and stats on a small translucent
   plate (`rgba(13, 20, 32, 0.72)`) drawn behind the text, which gives at
   least 7:1 against `#e8eef7` whatever the fill under it. The plate is a
   `<rect>` sized from a simple text-length estimate (characters × font size ×
   about 0.55), so no DOM measurement is needed.

Colours for the gauges come from the shared palette tokens the Visual set
introduced, not new hex values, so the dark-mode work stays consistent.

## Implementation steps

1. Add a pure helper `couplings(state)` in
   `PhysicsAIFactory/frontend/src/components/factoryCouplings.ts` that returns
   the four `{id, track, fill, f, short, label}` records. Unit-test it with
   the twin-ui node test setup (fixtures: a fed hour, a starved hour, a capped
   hour).
2. Draw the gauges in `FactoryView.tsx` in place of the four `<line>`s, keeping
   the `a11yMap` props on the region groups. Give each gauge an `aria-label`
   built from the same record.
3. Change the rack-grid loop to the online/down/not-installed split.
4. Add the label plates.
5. Extend the twin's smoke manifest with a route that lands on a failure hour,
   and run `scripts/smoke.sh PhysicsAIFactory` and `--dark`.

## Acceptance criteria

- For every state in the default trace, each gauge's fill fraction equals the
  helper's value, and the helper's values match the trace fields (test).
- On an hour where `storage_supply_gbps < storage_demand_gbps`, the data
  gauge shows a hatched shortfall and the idle-for-data number.
- On an hour with `power_capped` true, the power gauge is full and its cap is
  limiting red.
- After a failure, the count of "down" rack cells equals
  `round((gpus_installed − gpus_online) / gpusPerRack)`.
- Every block label and stat has at least 4.5:1 contrast against what is
  directly behind it, computed from the plate colour (test on the constants).
- The accessible map still announces each region; the smoke runs, light and
  dark, pass.

## Effort estimate with reasoning

**M (about 4 to 5 hours).** One component, no backend change, four gauges with
the same shape, one helper with small tests, and a smoke run. The only fiddly
part is routing the bars along the existing connector geometry without
overlapping the block labels.

## Risks

- **Clutter.** Four gauges plus six blocks plus a rack grid can crowd a small
  diagram. Mitigation: one number per gauge, none at reading level 1 on phone
  widths.
- **Misreading the cooling gauge.** "IT share of facility power" is not
  cooling capacity. The label must say what it is (`1 / PUE`), or the gauge
  should be dropped for this twin if the wording cannot be made plain.
- **Rounding racks.** `gpus_online` need not be a whole number of racks;
  rounding can show zero down racks after one GPU fails. The tooltip carries
  the exact GPU count.

## Status history

- 2026-12-04: Proposed. Contrast ratios computed from the file's own colours
  while writing the spec; all needed fields confirmed on `SimState`.
- 2026-12-06 00:00 ET check: **Implemented** in John's `8a5be8a` on `add-ai-factory-twins` ("Implement the DCI catalog (DCI-001 to DCI-055)"). Code confirmed at `PhysicsAIFactory/frontend/`. The commit's record (`duet_claw_improvements/IMPLEMENTATION_2026-12-05.md`) says: Built.
