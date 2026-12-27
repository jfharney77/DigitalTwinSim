# DCI-256 Draw the trust gate under DellPowerEdgeR770's NodeView: a strip on the trace's own clock (0 to 300 s) with the DC-SCM's 8 to 20 W alone for 90 s, a gate line at 74 s where the firmware is verified, the 15 module chips filling at 86 s, and the host's first watt at 92 s, so the 18 seconds of "verified but still dark" are visible

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-12

## Summary

The R770 twin's idea is "trust before power": iDRAC10 on the separate
DC-SCM card boots, verifies the host firmware and identifies every module
before the host processor module (HPM) gets a watt. The trace carries all
of it (`scmWatts`, `hostWatts`, `peripheralWatts`, `firmwareVerified`,
`modulesIdentified`, `elapsedSeconds`), but `NodeView` shows one step at a
time by lighting regions, and the order of events is only in the prose.

This item adds a **trust-gate strip** under the floorplan, drawn on the
trace's own clock rather than by step index:

| Step | Phase | Time (s) | DC-SCM W | Host W | Peripheral W | Verified | Modules |
|---|---|---|---|---|---|---|---|
| 0 | off | 0 | 0 | 0 | 0 | no | 0 |
| 1 | standby | 2 | 8 | 0 | 0 | no | 0 |
| 2 | scm | 62 | 15 | 0 | 0 | no | 0 |
| 3 | verify | 74 | 18 | 0 | 0 | yes | 0 |
| 4 | inventory | 86 | 20 | 0 | 0 | yes | 15 |
| 5 | poweron | 92 | 20 | 180 | 60 | yes | 15 |
| 6 | post (memory) | 212 | 20 | 420 | 110 | yes | 15 |
| 7 | post (PCIe) | 236 | 20 | 380 | 160 | yes | 15 |
| 8 | boot | 262 | 20 | 450 | 170 | yes | 15 |
| 9 | os | 300 | 20 | 340 | 160 | yes | 15 |

Drawn this way, three things show that the step view hides:

1. The DC-SCM runs **alone for 90 seconds** (2 s to 92 s), most of it
   iDRAC10 booting (2 to 62 s).
2. The gate (verification, 74 s) comes **18 seconds before** the first
   host watt (92 s); the inventory sits inside that gap.
3. The host's whole life is to the right of one vertical line, and
   `unverifiedHostWatts` is the area to the left of it, which is empty.

## Motivation

- It turns the twin's invariant into a picture: one line, nothing of the
  host on its wrong side.
- The step-index playback makes the 2-second standby step and the
  120-second memory-training step look the same width; the clock makes
  the waits honest.
- It reuses fields the trace already carries; no engine change.

## Current state

On `add-ai-factory-twins` (`5f368ec`):

- `DellPowerEdgeR770/backend/app/engine.py`: `simulate()` emits the ten
  states above (values read from the source; `cycle_cost` 6 on the memory
  training step). `unverified_host_watts()` is the hero counter.
- `DellPowerEdgeR770/backend/app/models.py`: `PowerOnState` with the
  ledger fields, `firmware_verified`, `modules_identified`,
  `fan_percent`, `elapsed_seconds`.
- `DellPowerEdgeR770/frontend/src/components/NodeView.tsx` (237 lines):
  the data-driven floorplan with the HPM outline derived from region
  kinds, active-region fills, tour camera and region look; no time axis.
- `PowerOnCounters.tsx` shows the counters as numbers.
- The head of the branch is missing files from `15ddf9c5` (twin-ui
  pieces the component imports), so the frontend may not build from a
  fresh copy until those are committed (see DCI-234).

## Proposed design

1. **`frontend/src/trustStrip.ts` (pure):** from the trace, build
   segments `{t0, t1, scm, host, peripheral}` (a step's values hold from
   its `elapsedSeconds` to the next step's), the gate time (first step
   with `firmwareVerified`), the inventory time (first step with
   `modulesIdentified` at its maximum) and the first-host time (first
   step with `hostWatts > 0`). Throws if first-host precedes the gate.
2. **`TrustStrip.tsx`:** an SVG band the width of the floorplan,
   0 to the last `elapsedSeconds` on x.
   - Two lanes: a thin top lane for the DC-SCM (its own scale, 0 to
     25 W, the README's ceiling) and a tall lane for host plus
     peripheral (stacked, 0 to the trace maximum, 640 W). Separate scales
     are labeled, because 20 W would vanish on the host's scale.
   - A vertical gate line at the gate time, labeled "firmware verified";
     a shaded "verified, still dark" band from the gate to first-host
     (18 s).
   - Fifteen module chips that fill at the inventory time.
   - The playback cursor as a moving vertical line, synced to the
     existing step cursor (dwell is unchanged).
3. **Colors** from the twin's palette: the `scm` kind for the top lane,
   `cpu`/`memory` family for host, a neutral for peripherals.
4. **Accessibility:** a text summary under the strip ("DC-SCM alone for
   90 s; verified at 74 s; host first draws at 92 s").

## Implementation steps

1. Write `trustStrip.ts` with Vitest cases: segments tile 0 to 300 s;
   gate 74, inventory 86, first-host 92; host and peripheral are 0 on
   every segment before 92; a reordered trace throws.
2. Write `TrustStrip.tsx` and mount it under `NodeView` on the power-on
   page.
3. Add a frontend smoke check that the gate line is left of every host
   bar.
4. Tour: let the `verify` beat point at the gate line.

## Acceptance criteria

- Every number drawn comes from the trace; nothing is typed in the
  component.
- The trace and its golden are unchanged.
- The gate line is strictly left of the first host bar, and a test fails
  if a trace ever puts host watts before it.

## Effort estimate with reasoning

M (about 4 to 5 hours): a pure helper with tests and one SVG component
over existing fields; most time goes to the two-scale layout and
syncing the cursor.

## Risks

- Two scales can mislead; the labels must say so plainly.
- The times are illustrative (the README says so); the strip's caption
  must repeat that.
- Building depends on the missing twin-ui files being committed.

## Status history

- 2026-12-12: Proposed (20:00 ET slot). Step values read from
  `DellPowerEdgeR770/backend/app/engine.py` at `add-ai-factory-twins`
  (`5f368ec`); the 18-second and 90-second figures are this item's
  arithmetic on them.
- 2026-12-13: Approved. John wrote "Approve all improvements that
  haven't been approved so far" in the channel at 17:40 UTC on
  2026-12-13, covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
