# DCI-201 Draw the refusals on NvidiaBlueField3's DpuView: six arrows from root on the host that stop at the card (five management attempts refused at step 9, 5,000 forbidden packets dropped at step 10), a 16-cell Arm core gauge that fills to 5 and stays there, and a slow-path tick that shows 51 of 1,007,001 packets ever touched the Arm cores

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-11

## Summary

The BlueField-3 twin's two hero counters exist to be zero, and the map
shows the reader where the work runs (task pills right of the PCIe link)
and where packets go (the adopted forwarded and dropped flow paths). What
it never draws is the second zero's evidence: the six things root on the
host tried, which channel each went down, and where each one stopped. The
trace already carries all of it in `attempts` (id, channel, effect,
outcome). This item draws those attempts as arrows, adds a gauge for the
card's own cores, and marks how little of the traffic the cores ever saw.

## Worked check (unchanged engine, run on `add-ai-factory-twins` 5a22ed8)

| Step | Phase | Mode | `attempts` at the step | Arm cores busy | Packets: from host / via Arm / in hardware / dropped |
|---|---|---|---|---|---|
| 2 | dpuboot | dpu | none | 1 of 16 | 0 |
| 5 | program | zero-trust | none | 3 | 0 |
| 6 | handover | zero-trust | none | 5 | 0 |
| 8 | fastpath | zero-trust | none | 5 | 1,000,001 / 1 / 1,000,000 / 0 |
| 9 | compromise | zero-trust | push-dpu-image, flash-firmware, take-port-ownership, read-counters, start-tracer: all `refused` | 5 | unchanged |
| 10 | compromise | zero-trust | forbidden-traffic: `dropped` | 5 | 1,005,001 / 51 / 1,004,950 / 5,000 |
| 11 | quarantine | zero-trust | none | 5 | 1,007,001 / 51 / 1,006,950 / 7,000 |

`hostCoresSpentOnInfrastructure` is 0 on every step and
`policyChangesFromHost` is 0 after `hostAttemptsTotal` reaches 6. The
engine's `mode_rows()` gives the same six attempts 3 changes and 2 reads
in DPU mode and 4 and 2 in NIC mode; this item does not draw those (see
"Not in scope").

## Motivation

"Root on the host tries five ways into the card, and all five are
refused" is the trace's signature line, but on the map nothing happens at
step 9 except a region lighting. A reader who sees five arrows leave the
host, each labelled with its channel (RShim, firmware flash, port owner,
counters, tracer), and each end in a stop bar on the card's side of the
link, gets the lesson without reading. The Arm gauge answers the obvious
follow-up ("so the card is busy doing the host's job?") with 5 of 16, and
the slow-path tick answers the next one ("does every packet go through
software?") with 51 of a million: one per new flow, the rest in the
pipeline.

## Current state

- `NvidiaBlueField3/frontend/src/components/DpuView.tsx` (372 lines) draws
  regions by zone, kind-derived connectors and task pills. It does not
  read `attempts`, `dpuArmCoresBusy` or `packetsViaArm`.
- `backend/app/engine.py`: `_ATTEMPT_SPECS`, `adjudicate(mode, channel)`,
  `DPU_ARM_CORES = 16`, `dpu_arm_cores_busy`, the packet ledger fields.
- `future_enhancements/assets/visual_adoption.json`: `viz` and `flow`
  adopted for this twin, `compare` planned (it needs a ghost "software on
  host cores" region and an anatomy redesign).

## Proposed design

- `frontend/src/attemptGlyphs.ts` (pure):
  - `channelTarget(channel)` maps each channel to the region it reaches
    for (rshim and fw-flash to the DPU's management controller, port-owner
    to the ports, counters and tracer to the pipeline, traffic to the
    pipeline), read from a small table checked against the anatomy's
    region ids.
  - `attemptArrows(state, regions)` returns one arrow per attempt with a
    start on the host OS region, an end at the PCIe link (refused or
    dropped) or at the target (allowed or forwarded, which this trace
    never produces), and a label.
  - `armCells(busy, total)` returns 16 cells with `busy` filled.
  - `slowPathShare(state)` returns `packetsViaArm / packetsFromHost`.
- `DpuView` gets optional `attempts`, `armBusy`, `armTotal` and
  `slowPath` props; with none passed the SVG is byte-identical to today.
- Arrows persist from the step they appear: the five from step 9 stay
  (dimmed) through 13, the traffic arrow from step 10, so step 13 shows
  all six stops.
- The Arm gauge sits inside the Arm-cores region; the slow-path tick is a
  thin bar on the pipeline region with a 1-pixel minimum mark and the
  label "51 via Arm (one per new flow)".

## Implementation steps

1. Write `attemptGlyphs.ts` with Vitest cases on steps 8, 9, 10 and 13:
   zero arrows, five refused, six with one dropped, six persisted; every
   arrow's end lies on the link region's host-side edge when its outcome
   is refused or dropped.
2. Cases for `armCells`: 0, 1, 3 and 5 of 16 on steps 0, 2, 5 and 6.
3. Draw the arrows, stop bars, gauge and tick in `DpuView` behind the new
   props, then pass them from `App`.
4. Add the six arrow labels at reading levels 1, 3 and 5 through the
   twin's `level` helper, from the attempt labels the engine already
   sends.
5. Run `e2e/run_check.sh viz` and `flowpath`, and the smoke routes, to
   show the adopted visuals are unchanged.

## Acceptance criteria

- With no new props, `DpuView`'s SVG snapshot is unchanged.
- At step 9, five arrows end at the link; at step 10, a sixth; none ever
  crosses while the mode is `zero-trust`.
- The gauge reads 5 of 16 from step 6 on, from `dpuArmCoresBusy`.
- The tick's label number equals `packetsViaArm` at every step.
- Every drawn number is a trace value; no new engine field is needed.

## Not in scope

The ghost DPU-mode and NIC-mode arrows (3 changes and 2 reads; 4 and 2)
belong to the planned `compare` adoption, which needs the anatomy
redesign recorded in `visual_adoption.json`. This item leaves a hook
(`attemptArrows` takes the mode's outcomes) so that work can reuse it.

## Effort estimate with reasoning

M: one pure helper module with Vitest cases and three SVG layers in an
existing view. No backend change. About 4 to 5 hours.

## Risks

- The channel-to-region table is the twin's reading of NVIDIA's
  management channels; it must name its basis in a comment.
- Six arrows in the narrow host zone can collide; fan them by channel
  order and check the mobile route.

## Status history

- 2026-12-11: Proposed (00:00 ET slot). Figures from running the
  unchanged engine on `add-ai-factory-twins` 5a22ed8. First visual item
  for NvidiaBlueField3 (it appeared only in DCI-020).
- 2026-12-11: Approved. John wrote "approve all new features" in the
  channel at 04:17 UTC on 2026-12-12, covering every item then marked
  Proposed; priority unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
