# DCI-156 Draw the road out and the air on DellPowerEdgeXE9780's NodeView: each GPU's lane to its own port lit hop by hop with a "0 slots crossed" tag, air streaks through the GPU tray at the fan speed, and a supply-bank bar that reads 13,000 of 19,200 W

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-09

## Summary

`NodeView` (`DellPowerEdgeXE9780/frontend/src/components/NodeView.tsx`)
draws the server's regions and the baseboard wiring from
`anatomy.links`: NVLink lines turn bright once `nvlinkLive`, and the
GPU-to-SuperNIC-to-port lines once `fabricLive`. Everything else the
trace knows is drawn only as line charts under the map (`viz.py`
declares seven charts: server watts, fan watts, fan percent, HBM, GPUs
in the domain, ports up, PCIe slots used for GPU networking). The
twin's one idea, "the network has moved onto the GPU board", is a
statement about *where* each GPU's traffic goes, and its secondary
lesson, "air cooling near its limit", is about air moving through the
tray. Neither is drawn in place.

This item adds three layers to the map, all from fields the trace
already carries:

1. **Eight lanes out.** For each GPU, the three-hop road
   `gpu-gN → supernic-gN → port-gN` drawn as one lane (a thicker
   stroke under the existing fabric line). Each hop lights when its
   region is in `activeRegions` and the lane goes solid when
   `gpuFabricPortsUp` reaches 8 (step 6). At the port end, a small tag
   reads "0 PCIe slots crossed", computed from
   `pcieSlotsUsedForGpuNetworking`; the four `slot-*` regions in the
   top row get a faint "not on any GPU's road" hatch from that step on.
2. **Air streaks.** Short arrows from the three `gpu-fans-*` regions
   across the two GPU rows toward the SuperNIC column. The count of
   streaks per fan is `round(fanPercent / 15)` (30 % → 2, 45 % → 3,
   60 % → 4, 65 % → 4, 90 % → 6) and their opacity follows the same
   value, so the tray visibly "breathes harder" at burn-in. Streaks
   start at step 3, where the engine has the GPU fans proving airflow
   before the tray gets power, which is the interlock the narration
   describes.
3. **Bank bar.** Along the bottom edge, beside `psu-a` and `psu-b`, a
   horizontal bar scaled to one bank of six 3,200 W supplies
   (19,200 W, the engine's `PSU_WATTS × PSU_COUNT / 2`), filled to
   `powerWatts` and split into a fan segment (`fanWatts`) and the rest.
   Step 7 reads 13,000 W, 67.7 % of the bank, of which 1,600 W
   (12.3 %) is fans; step 4 reads 8,400 W (43.8 %), fans 700 W (8.3 %).

## Motivation

The charts already show the numbers over time. What they cannot show
is that the eight ports sit on the GPU board's own edge, that no lane
touches the four host slots, and that the fans in this chassis run
ahead of the GPUs. A learner who looks only at the map today sees eight
dashed lines turn bright; with the lanes, the hatch on the slots and
the streaks, the map itself carries the twin's argument.

`future_enhancements/assets/visual_adoption.json` lists this twin with
the shared charts adopted. No catalog item touches `DellPowerEdgeXE9780`
(checked on 2026-12-09), and `TWIN_IMPROVEMENTS.md` has no entry for
it.

## Current state

- Anatomy (`backend/app/anatomy.py`), 100 × 70 units: host row at
  y 1 to 19 (`nvme-bay`, `cpu-fans`, `host-cpus`, `idrac`, `slot-1` to
  `slot-4`); GPU fans `gpu-fans-a/b/c` at x 0 to 8; GPUs `gpu-g1` to
  `gpu-g8` in two rows (y 24 and 42.5); `nvswitch` at x 61; SuperNICs
  at x 69 and ports at x 86, eight 3.9-unit rows from y 24 to 58;
  `psu-a` and `psu-b` along the bottom (y 61). 24 links (NVLink and
  fabric).
- Engine run (2026-12-09, `simulate()`, 8 steps): power 0, 120, 1,500,
  1,900, 8,400, 8,900, 9,300, 13,000 W; fan watts 0, 0, 120, 400, 700,
  700, 800, 1,600; fan percent 0, 0, 30, 45, 60, 60, 65, 90;
  `gpuFabricPortsUp` 8 from step 6; `pcieSlotsUsedForGpuNetworking` 0
  on every step; `cycleCost` 5 on step 4 (the long tray bring-up).
- The narration of step 7 states the peak "stays under 19.2 kW, one
  bank of six 3,200 W supplies"; the bar draws that sentence.
- `NodeView` takes `nvlinkLive` and `fabricLive` booleans only; `App`
  renders it twice (trace page and anatomy page).

## Proposed design

- New pure module `DellPowerEdgeXE9780/frontend/src/nodeGlyphs.ts`:
  - `lanes(anatomy, active) → {gpu, hops: {from, to, lit}[]}[]`,
    following `anatomy.links` of kind `fabric` rather than assuming
    ids, so a future anatomy with a different port layout still works.
  - `streaks(fanPercent, fans) → {x1, y1, x2, y2, opacity}[]`.
  - `bankBar(powerWatts, fanWatts, bankWatts) → {fanFrac, restFrac,
    label}`; `bankWatts` is passed in from a constant mirrored from the
    engine and checked by a test against the trace's narration value.
- `NodeView` gains an optional `state?: PowerOnState` prop. With no
  state (the anatomy page) nothing new is drawn.
- Lanes under the regions, streaks over the GPU rows at reduced
  opacity, bar in the bottom margin. Colours from `kindStyles`
  (`fabricport` for lanes, `airflow` for streaks, `power` for the bar).
- Reduced motion: streaks are static arrows, no dash animation.

## Implementation steps

1. Write `nodeGlyphs.ts` with Vitest cases on the trace fixture: eight
   lanes, every lane's last hop a `fabricport`, no hop a `slot`; streak
   counts 0, 0, 2, 3, 4, 4, 4, 6 per fan over the eight steps; bank
   fractions 0.4375 at step 4 and 0.6771 at step 7.
2. Add the `state` prop and the three layers to `NodeView`.
3. Pass `state={trace[cursor]}` from `App.tsx` on the trace page only.
4. Run the SVG contrast check (`e2e/svg_contrast.json` already lists
   this twin) and `npm run build`.
5. Screenshot steps 3, 4, 6 and 7 for the PR.

## Acceptance criteria

- Steps 0 to 2: no streaks from the GPU fans, no solid lanes.
- Step 3: GPU-fan streaks appear while no GPU is active.
- Step 6: eight solid lanes, each ending at its own port, and the four
  slots hatched; the tag reads "0 PCIe slots crossed".
- Step 7: bar at 13,000 of 19,200 W with a 1,600 W fan segment.
- Anatomy page unchanged; no backend change; golden digest unchanged.

## Effort estimate

M, about 4 hours: one layout module with tests, three layers and one
prop. The streak placement across two GPU rows needs a screenshot pass.

## Risks

- The lanes overlap the existing fabric lines; drawing them as a wider,
  low-opacity stroke underneath avoids double lines.
- The fan percent and watts are labelled illustrative in the engine;
  the streaks inherit that, and the bar's caption says "illustrative
  draw, Dell's supply count".

## Status history

- 2026-12-09: Proposed (12:00 ET slot).
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing nodeGlyphs.ts and its Vitest. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
