# DCI-361 Draw where iDRAC's 80 seconds go on DellIDRAC's BlockView: a boot ribbon under the block map with one segment per step as wide as its seconds and as tall as its watts (568 J to ready, Lifecycle Controller init alone 25 s or 31 %), and the management NIC's address marked at 62 s, so the reader sees that a plugged-in server cannot be reached for three quarters of iDRAC's boot

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-16

## Summary

DellIDRAC's bring-up trace carries a time and a power on every step
(`elapsed_seconds`, `power_watts`), but `BlockView` only lights blocks and
`BringUpCounters` prints the current numbers. Nothing on screen shows the
shape of the boot: which stage eats the time, how little power the whole
island draws, and how long the box stays unreachable on the network.

Add a **boot ribbon** under the block map: a horizontal strip from 0 to
80 s (ready) with one segment per step, its width the step's duration and
its height the step's watts, coloured by the block kind that dominates the
step's `active_regions`. Two vertical marks sit on it: **"reachable" at
62 s** (step 9, the management NIC gets its address) and **"console live"
at 80 s** (step 12). The segment for the current step is outlined as the
playback moves, and the energy so far is written at the playhead.

## Figures from the trace (engine.py on `add-ai-factory-twins`, `simulate()`)

| Step | Label (short) | Ends at s | Duration s | W | Energy J |
|---|---|---|---|---|---|
| 1 | Standby rail | 1 | 1 | 4 | 4 |
| 2 | SoC out of reset | 3 | 2 | 5 | 10 |
| 3 | Root of Trust verifies | 6 | 3 | 5 | 15 |
| 4 | Bootloader, DRAM init | 10 | 4 | 6 | 24 |
| 5 | Embedded Linux | 18 | 8 | 7 | 56 |
| 6 | Sideband buses | 24 | 6 | 7 | 42 |
| 7 | Services start | 30 | 6 | 8 | 48 |
| 8 | Lifecycle Controller init | 55 | 25 | 8 | 200 |
| 9 | NIC gets its address | 62 | 7 | 7 | 49 |
| 10 | Remote presence | 68 | 6 | 7 | 42 |
| 11 | Monitoring online | 74 | 6 | 7 | 42 |
| 12 | Ready, console live | 80 | 6 | 6 | 36 |
| 13 | Steady watch | 86 | 6 | 6 | 36 |

Sum to ready: **568 J over 80 s, 7.1 W on average.** The Lifecycle
Controller step is **25 of 80 s (31 %) and 200 of 568 J (35 %)**. Nothing
can reach the controller until **62 s, 77.5 % of the way to ready.** All
figures follow the engine's own convention (a step's duration is its stamp
minus the previous stamp) and inherit the engine's "illustrative but
plausible" label; the ribbon must say so.

## Motivation

- The twin's thesis is "what wakes up before the server does". The ribbon
  turns that into one picture: a long, low strip of a few watts, mostly
  spent before anyone can reach the box.
- The 25-second Lifecycle Controller step is already marked as costly
  (`cycle_cost=6`) so the player dwells on it, but a reader who skips
  ahead never learns why. The ribbon shows its width at once.
- It answers the question operators actually ask after a power event:
  "how long until I can reach iDRAC?" (62 s here, not 80).

## Current state

- `DellIDRAC/backend/app/engine.py`: `simulate()` returns 14
  `BringUpState`s with `elapsed_seconds`, `power_watts`, `active_regions`,
  `cycle_cost`. `simulate_firmware_rollback()` builds a second trace
  through `_update_state`.
- `DellIDRAC/frontend/src/components/BlockView.tsx`: data-driven SVG of the
  anatomy, lights `active` blocks; no time axis.
- `DellIDRAC/frontend/src/components/BringUpCounters.tsx`: current step's
  numbers only.
- `App.tsx` owns the playback clock and renders BlockView twice (page and
  tour).
- The branch head's `engine.py` imports `.memhistory`, which `15ddf9c5` did
  not commit (DCI-058's missing file). The trace values above are literals
  in the source; run the engine at `15ddf9c5^` or after DCI-058's files land.

## Proposed design

- New pure helper `DellIDRAC/frontend/src/bootRibbon.ts`:
  `segments(trace)` → `{step, x0, width, height, kind, joules}[]` with x in
  seconds and height in watts, plus `marks(trace)` returning the first step
  whose `active_regions` contains `nic` (reachable) and the first `ready`
  phase step (console live). Kind is the most frequent kind among the
  step's active regions, ties by the existing KINDS order.
- New `BootRibbon.tsx` (SVG, Dell clean-design skin, no eyebrow text, no
  divider rules): drawn under the map, width shared with BlockView, height
  scaled so 8 W fills it. Labels sit on the marks, the playhead writes
  "x s, y J so far". Accessible names give each segment's label, seconds
  and watts.
- Shown for any trace whose steps carry non-decreasing `elapsed_seconds`;
  the rollback trace gets its own ribbon from the same helper.
- No engine change. The playback clock stays in `App.tsx`; the ribbon only
  reads the cursor.

## Implementation steps

1. Write `bootRibbon.ts` and Vitest cases pinned to the table: 13 segments,
   widths 1 / 2 / 3 / 4 / 8 / 6 / 6 / 25 / 7 / 6 / 6 / 6 / 6, energy to the
   ready step 568 J, reachable mark at 62 s, ready mark at 80 s.
2. Write `BootRibbon.tsx` and mount it under the page BlockView in
   `App.tsx`, passing the trace and cursor.
3. Add the "illustrative timings and watts" line beside the ribbon, worded
   from the engine docstring.
4. Check the rollback trace renders a ribbon with its own marks (or none
   when it has no NIC step).
5. `npm run build`; backend tests unchanged.

## Acceptance criteria

- The ribbon's segment widths equal the trace's step durations and its
  total width equals the last step's `elapsedSeconds`.
- The Lifecycle Controller segment is the widest and reads 25 s.
- The reachable mark sits at 62 s and the ready mark at 80 s on the
  bring-up trace; the energy label reads 568 J at the ready step.
- Golden trace, backend tests and the BlockView geometry tests are
  unchanged.

## Effort estimate

M (about 3 to 4 hours): one pure helper with tests, one SVG component and
its wiring; the data is already in the trace.

## Risks

- The watts and seconds are the twin's illustrative values; a ribbon makes
  them look measured. Keep the label on the ribbon, not only in prose.
- A 1 s segment next to a 25 s one is thin; give segments a minimum
  drawn width and keep the true width in the accessible name.
- Do not claim the 62 s figure for real hardware; Dell publishes no boot
  time for iDRAC9.

## Status history

- 2026-12-16: Proposed (catalog run, 08:00 ET slot, started from the
  channel). Figures read from `DellIDRAC/backend/app/engine.py` on
  `add-ai-factory-twins` at `5f368ec`; energy and shares computed here.
- 2026-12-27: Approved by John ("Yes, update the catalog", 11:29 UTC, in answer
  to a question about approving DCI-351 to DCI-406).
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
