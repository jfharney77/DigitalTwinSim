# DCI-376 Draw the chassis wall on DellPowerEdgeXE9680's ChassisView: a fence around the eight GPUs and the NVSwitch that closes at the fuse step, one rail from each GPU to its own NIC that lights when the NICs train, drawn nine times thinner than the NVLink spokes (900 GB/s against 100 GB/s both ways), and a wall gauge reading 7.2 TB/s inside against 0.8 TB/s out

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-16

## Summary

The XE9680 twin's whole story is one sentence in `engine.py`: "the
counter stops at eight because the domain stops at the chassis wall."
The trace carries it in two counters, `gpus_in_domain` (0 until the
`fuse` step, then 8) and `nics_up` (0 until the `fabric` step, then 8),
and the copy explains the units (NVLink's 900 GB/s is bytes, both
directions; 400 Gb/s is bits, about 50 GB/s each way). The map does not
show any of it: `ChassisView.tsx` paints regions and lights the active
set, so the fence, the one-to-one GPU-to-NIC pairing and the ninefold
step down at the wall exist only in words.

This item draws them, from the counters and the anatomy, with no new
engine data.

## Motivation

The XE9680 has had no visual item in the catalog (DCI-230 prices an
all-reduce across the wall; DCI-334 is about gallery cards). Its sibling
XE9780 got DCI-156 (lanes out of the baseboard). The XE9680's lesson is
the opposite one, the wall itself, and a reader should be able to see
it without reading the technical level.

## Current state (`add-ai-factory-twins` at `5f368ec`)

- `DellPowerEdgeXE9680/frontend/src/components/ChassisView.tsx` (179
  lines): data-driven region renderer with `active`, `selected`, tour
  camera and `regionLook`; no trace state is passed in.
- `DellPowerEdgeXE9680/backend/app/anatomy.py`: `_gpu(i)` places
  `gpu-g1`..`gpu-g8` in a 4 × 2 block at x = 20..59 (each 9 × 26);
  `nvswitch` at x = 60, w = 6, h = 54; `host-cpus` x = 68..82,
  y = 1..35; `idrac` and `psu-bank` below it; `_nic(i)` places
  `nic-g1`..`nic-g8` at x = 84, y = 1 + 7(i − 1), 15 × 6. Canvas
  100 × 56.
- `engine.py`: steps 0 to 6 (`off`, `power`, `post`, `gpuinit`, `fuse`,
  `fabric`, `ready`); `gpus_in_domain` 0, 0, 0, 0, 8, 8, 8; `nics_up`
  0, 0, 0, 0, 0, 8, 8; the 900 GB/s and 400 GbE figures are in the
  `fuse` and `fabric` copy.

## Proposed design

1. **Domain fence.** A dashed rounded rectangle around the GPU block and
   the NVSwitch (x 19 to 67, y 0 to 56). Eight pips on its top edge, one
   per GPU, filled when `gpusInDomain` reaches 8; the fence stroke goes
   from dashed to solid at the same step. Label "NVLink domain: 8".
2. **NVLink spokes.** From each GPU's inner edge to the NVSwitch, a
   spoke of width `w_nv`. Lit from the `fuse` step.
3. **NIC rails.** From each GPU's right edge to its own `nic-gN`, a
   rail of width `w_nv / 9`, routed in a lane above the host block
   (y = 1 + 7(i − 1) + 3, the NIC's centre line), drawn at 40 % opacity
   over `nvswitch` and `host-cpus` so it never hides a region. Lit from
   the `fabric` step, one rail per NIC so the pairing reads as 8 single
   lines, not a bus.
4. **Wall gauge.** At the right edge (x = 100) a short bar pair:
   "inside 8 × 900 GB/s = 7.2 TB/s" and "out 8 × 400 Gb/s ≈ 0.8 TB/s
   both ways", the second bar one ninth of the first. Shown from the
   `fabric` step.
5. Pure helper `frontend/src/wallGeometry.ts`: `fencePath(anatomy)`,
   `spokes(anatomy)`, `rails(anatomy)`, `wallGauge(nvGBs, nicGbps,
   count)`; the 9 : 1 ratio is computed (900 / (2 × 400 / 8)), not typed.

## Implementation steps

1. Add an optional `state?: PowerOnState` prop to `ChassisView`; pass
   the current step from `App.tsx` (the playback clock stays there).
2. Write `wallGeometry.ts` with Vitest cases: fence encloses all eight
   GPU rectangles and the NVSwitch; `rails(anatomy)` returns 8 rails,
   rail i ends inside `nic-g{i}`; `wallGauge(900, 400, 8)` gives
   7,200 and 800 GB/s and ratio 9.
3. Draw the four layers behind the region labels; respect
   `prefers-reduced-motion` (no animation, just state).
4. Add one tour beat at the `fabric` step that frames the wall gauge.

## Acceptance criteria

- At steps 0 to 3 no fence pip is filled and no rail is lit; at step 4
  eight pips are filled and the spokes are lit; at step 5 eight rails
  are lit; the counts come from `gpusInDomain` and `nicsUp`.
- Each rail's stroke width is one ninth of a spoke's, from the helper.
- Without `state` the map draws exactly as before (snapshot test).
- No region is hidden by a rail (hit-testing on every region still
  selects it).

## Effort estimate

M (2 to 6 hours): one geometry helper with tests, four SVG layers and a
prop. The routing of eight rails past the host block is the only fiddly
part; the anatomy's fixed NIC rows make it a straight lane per rail.

## Risks

- B200 boards double NVLink to 1.8 TB/s (the engine's copy says so);
  the gauge reads the H100/H200 figure the counters assume. Show the
  generation in the label.
- 400 GbE and 400 Gb/s InfiniBand differ in usable rate; the gauge uses
  line rate and says so.

## Status history

- 2026-12-16: Proposed (catalog run, 20:00 ET slot, started from the
  channel). Geometry read from `anatomy.py`, counters from `engine.py`
  on `5f368ec`.
- 2026-12-27: Approved by John ("Yes, update the catalog", 11:29 UTC, in answer
  to a question about approving DCI-351 to DCI-406).
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
