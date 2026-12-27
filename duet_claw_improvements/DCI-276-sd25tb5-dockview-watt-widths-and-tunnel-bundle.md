# DCI-276 Draw the one cable's two budgets on DellThunderboltDock's DockView: power connectors as thick as their watts (314.5 W in at step 11, split 280 to the laptop, 16.5 downstream, 18 to the dock) under the adapter's 330 W line with the published 370.5 W ghosted past it, and the cable as a bundle of tunnels (96 Gb/s of displays, 10.8 PCIe, 2.5 Ethernet, 0.5 USB) inside lanes that flip from 80/80 to 120/40 when the third display arrives

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-13

## Summary

The Dell Pro Thunderbolt 5 Smart Dock (SD25TB5) twin's whole story is
that one cable carries two negotiated budgets: watts one way and
gigabits both ways. The trace computes both ledgers every step
(`adapterWatts`, `hostWatts`, `downstreamWatts`, `dockWatts`,
`linkDownGbps`, `linkUpGbps`, `displayGbps`, `pcieGbps`,
`ethernetGbps`, `usbGbps`, `bandwidthBoost`), but `DockView` draws
neither. Its connectors only go from thin to heavy when both ends are
lit, so a 1 W trickle and the 280 W laptop feed look the same, and the
moment the link turns asymmetric is invisible.

This item draws them on the map itself:

1. **Watt widths.** Every power connector (`adapter → power`,
   `power → pd`, `cable → pd`, and a new thin stub from `power` to the
   downstream ports) is stroked in proportion to the watts it carries
   at the current step. A small bar beside the adapter stacks host,
   downstream and dock watts against a 330 W rating line, with Dell's
   published maxima (300 W to a Dell laptop plus 70.5 W of port budgets,
   370.5 W before the dock's own draw) drawn as a hatched ghost that
   runs 40.5 W past the line.
2. **The tunnel bundle.** The cable region is drawn as a tube with four
   lanes. Each direction's lanes are filled by the tunnels the trace
   reports, as coloured strands in a fixed order (displays, PCIe,
   Ethernet, USB). At step 8 two 4K 120 Hz displays (64 Gb/s) fit in two
   of the four 40 Gb/s lanes running each way (80/80). At step 9 the
   third display (96 Gb/s) no longer fits, Bandwidth Boost turns three
   lanes toward the dock and one back (120/40), and the drawing turns
   one lane's arrow around.

## Motivation

- The trace's two numbers that teach the most are already computed and
  only printed in `PlugCounters`. A reader who watches the map sees the
  plug-in as a sequence of lit boxes, not as two budgets filling.
- The twin's own catalog says the nameplates "cannot all be met at
  once" (`catalog.py`, the adapter category). A ghost past the 330 W
  line shows that claim in one glance, without needing the sum in words.
- The lane flip is the moment Thunderbolt 5 differs from Thunderbolt 4.
  Drawn as a turned arrow, it answers "why did the upstream drop to 40?"
  before the reader asks.
- This is a concrete instance of the repo's own
  `future_enhancements/24-draw-the-trace-s-numbers-not-only-print-them.md`
  for a twin no catalog item has drawn yet.

## Current state

Read on `add-ai-factory-twins` (`5f368ec`), engine run unchanged:

- `DellThunderboltDock/frontend/src/components/DockView.tsx` (278 lines):
  data-driven map; `EDGES` lists power, data and both-way connectors by
  kind; a connector is heavy only while both ends are active. No field
  of `DockState` other than `activeRegions` reaches it.
- `DellThunderboltDock/backend/app/engine.py`: `ADAPTER_RATING_W = 330`,
  `DOWNSTREAM_PORT_BUDGETS_W` summing to 70.5 W, `LINK_SYMMETRIC =
  (80, 80)`, `LINK_BOOST = (120, 40)`, `DISPLAY_4K120_GBPS = 32`,
  `dock_overhead_watts(h) = 4 + 0.05 h`.
- The trace (13 steps), from running `simulate()`:

| Step | Phase | Adapter W | Host W | Down W | Dock W | Link down / up | Display / PCIe / Eth / USB Gb/s | Displays |
|---|---|---|---|---|---|---|---|---|
| 2 | vsafe | 12 | 7.5 | 1 | 3.5 | 0 / 0 | 0 | 0 |
| 5 | contract | 295 | 280 | 1 | 14 | 0 / 0 | 0 | 0 |
| 6 | link | 296 | 280 | 1 | 15 | 80 / 80 | 0 | 0 |
| 8 | displays | 301 | 280 | 4.5 | 16.5 | 80 / 80 | 64 / 0 / 0 / 0.5 | 2 |
| 9 | displays | 301.5 | 280 | 4.5 | 17 | 120 / 40 | 96 / 0 / 0 / 0.5 | 3 |
| 11 | steady | 314.5 | 280 | 16.5 | 18 | 120 / 40 | 96 / 10.8 / 2.5 / 0.5 | 3 |
| 12 | steady | 120.25 | 95 | 16.5 | 8.75 | 120 / 40 | same | 3 |

  Upstream traffic peaks at 1.6 Gb/s of 40.
- `DellThunderboltDock/frontend/src/components/PlugCounters.tsx` prints
  these values as text.

## Proposed design

### Data

No engine or model change. A pure helper
`DellThunderboltDock/frontend/src/budgets.ts`:

```ts
export interface WattEdge { from: RegionKind; to: RegionKind; watts: number }
export function wattEdges(s: DockState): WattEdge[]   // adapter→power = adapterWatts, power→pd = hostWatts, cable→pd = hostWatts, host→cable = hostWatts, power→downstream = downstreamWatts
export function strokeFor(watts: number, max = 330): number   // 0.25 + 1.6 * sqrt(watts / max), so 1 W is still visible
export interface Strand { kind: "display" | "pcie" | "ethernet" | "usb"; gbps: number }
export function laneFill(s: DockState): { down: Strand[]; up: Strand[]; lanesDown: 2 | 3; lanesUp: 2 | 1 }
```

`laneFill` takes `lanesDown = 3` exactly when `bandwidthBoost` is true,
and splits upstream by the same proportions over `upstreamGbps` (the
trace gives only the total upstream, so the up direction is drawn as one
neutral strand; that limitation is stated in the legend).

Square-root stroke scaling keeps the 1 W trickle readable beside 314.5 W
(linear would make it 0.3 % of the width).

### Drawing

- In `DockView`, connectors whose `path` is `power` or `both` take
  `strokeFor(watts)`; data connectors keep today's style.
- A 4-unit-wide stacked bar right of the `adapter` region: host (warm),
  downstream (amber), dock (grey), a solid line at 330 W, and the
  370.5 W published sum as a hatched ghost segment with the label
  "published maxima 370.5 W + dock". The bar's numbers are the trace's,
  never re-derived.
- The `cable` region gains an inner tube of four lane slots, each with a
  small direction chevron. Strands fill lanes in order, with each
  strand's length proportional to Gb/s over the lanes' total. The lane
  that turns at step 9 animates its chevron through 180° over the
  existing dwell.
- Region tooltips gain the two lines "carries N W" and "N of M Gb/s".
- Colours from the shared palette (`scripts/gen_palette.py`); no new hex.

## Implementation steps

1. Write `budgets.ts` with Vitest cases pinned to the trace: step 11 gives
   adapter 314.5, host 280, downstream 16.5, dock 18; step 8 gives
   `lanesDown = 2` and display strands summing to 64; step 9 gives
   `lanesDown = 3` and 96; `strokeFor(1) > 0.3`.
2. Thread the current `DockState` into `DockView` (today it receives only
   the active set) from `App.tsx`.
3. Draw the stroke widths and the watt bar; then the tube and strands.
4. Add the two tooltip lines and a legend entry for "lane direction".
5. Check reduced-motion: the chevron turn becomes an instant swap.

## Acceptance criteria

- At step 11 the adapter connector is visibly the widest power stroke,
  the downstream stub the narrowest non-zero one, and the bar's segments
  read 280 / 16.5 / 18 under the 330 W line with the hatched ghost past
  it.
- At step 8 two of four lanes point each way; at step 9 three point
  toward the dock and the display strands fill 96 of 120.
- No engine, model, golden trace or hero counter (`cablesToHost`)
  changes; `budgets.ts` tests pass; the frontend builds.
- At every step the bar's three segments sum to `adapterWatts`.

## Effort estimate with reasoning

M (about 4 to 5 hours). One pure helper with four tests, one prop
threaded from `App`, and two drawing layers in an existing SVG. The
geometry is the only fiddly part: the cable region is small, so the
tube needs a minimum zoom label fallback.

## Risks

- The cable region may be too small at default zoom for four lanes;
  fallback is a callout box tethered to it.
- The upstream split by tunnel is not in the trace; drawing one neutral
  strand avoids inventing it.
- The "published maxima" ghost could read as a fault. The label says it
  is a sum of nameplates Dell does not promise at once, which is how the
  twin's catalog already words it.

## Status history

- 2026-12-13: Proposed (12:00 ET slot). `DockView.tsx`, `engine.py` and
  `catalog.py` read on `5f368ec`; every number from running the unchanged
  engine.
- 2026-12-15: Approved by John. He wrote "approve all DCI that has not
  been implemented yet" in the channel at 02:27 UTC on 2026-12-16 (21:27 ET
  on 2026-12-15), covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
