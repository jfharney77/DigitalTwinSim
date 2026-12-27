# DCI-251 Draw the AC ledger on DellPowerEdgeT560's TowerView: each cord as wide as the watts it carries (88 + 88 W at power-on, 142 + 143 W at work, 0 + 165 W after the cord pull), a socket gauge of 0.11 to 2.38 A against the 12 A continuous limit and the 15 A breaker, and each supply's load as a share of its 600 W

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-12

## Summary

The T560 twin's idea is that a tower's binding constraints are an
ordinary wall socket and a person within earshot. The engine already keeps
the socket's ledger on every step (`supplyAWatts + supplyBWatts =
wallWatts`, `wallAmps`, `circuitHeadroomAmps` against 12 A), but
`TowerView` draws each cord as the same thin line, lit or unlit. The
drawing never shows the number the twin is about.

This item draws that ledger on the map, from the trace's own fields:

| Step | Phase | Cord A W | Cord B W | Wall A | Headroom A | A's share of 600 W | B's share |
|---|---|---|---|---|---|---|---|
| 1 | standby | 6 | 7 | 0.11 | 11.89 | 1.0 % | 1.2 % |
| 2 | poweron | 88 | 88 | 1.47 | 10.53 | 14.7 % | 14.7 % |
| 3 | post | 137 | 137 | 2.28 | 9.72 | 22.8 % | 22.8 % |
| 4 | idle | 77 | 77 | 1.28 | 10.72 | 12.8 % | 12.8 % |
| 5 | work | 142 | 143 | 2.38 | 9.62 | 23.7 % | 23.8 % |
| 6 | warm | 82 | 83 | 1.38 | 10.62 | 13.7 % | 13.8 % |
| 7 | cordpull | 0 | 165 | 1.38 | 10.62 | 0 % | 27.5 % |
| 8 | settled | 77 | 77 | 1.28 | 10.72 | 12.8 % | 12.8 % |

(Values from running `simulate()` at `15ddf9c5^`, the last commit on
`add-ai-factory-twins` where the T560 backend imports cleanly; the shares
are AC watts over the 600 W rating, a drawing aid, since the rating is a
DC output figure.)

Three things become visible at a glance: the whole day uses a fifth of
the socket, the cord pull moves every watt to one cord without changing
the wall draw, and even then the surviving supply runs at about a quarter
of its rating.

## Motivation

- The twin's hero counter, `dataHallRequirements`, is zero on every step;
  the gauge shows *why* (2.38 A of 12) instead of asking the reader to
  trust a zero.
- The cord pull is the twin's most physical moment and today it only
  greys out one line.
- It reuses data already in the trace: no engine change, no golden re-pin.

## Current state

On `add-ai-factory-twins` (`5f368ec`):

- `DellPowerEdgeT560/frontend/src/components/TowerView.tsx` (275 lines):
  derives "a power cord from the wall socket to each supply (lit only
  while that supply has AC)" from region kinds `outlet` and `power`; has
  an `overlay` prop drawn over the cords and under the blocks.
- `backend/app/engine.py`: `CONTINUOUS_AMPS = 12.0`, `CIRCUIT_AMPS = 15.0`,
  `TRACE_SUPPLY = "600 W"`, the two-cord split in `_state`, and
  `circuit_headroom_amps`.
- `DayCounters.tsx` prints the same figures as text.
- Note: at `5f368ec` the engine imports `app.acoustics`, which
  `15ddf9c5` did not commit (see DCI-120 and DCI-234), so the backend
  does not run from a fresh clone of that head.

## Proposed design

1. **`frontend/src/socketLedger.ts` (pure):** `cordWidths(state, max)`
   maps `supplyAWatts` and `supplyBWatts` to stroke widths on a square-root
   scale (so 6 W is still visible and 165 W is not a slab), with a fixed
   maximum at the 12 A continuous limit times the wall voltage (1,440 W at
   120 V); `socketGauge(state)` returns `{amps, continuous: 12, breaker:
   15, headroom}`; `supplyShare(watts, rating)`.
2. **Cords:** the existing cord path, stroked at the computed width, with
   a small watt label at its middle. On `cordpull` the unplugged cord is
   drawn dashed and empty, and the surviving one widens in the same
   frame; a one-step "moved 82 W" ghost shows where the load went.
3. **Socket gauge:** a vertical bar beside the `wall-outlet` region, 0 to
   15 A, with the 12 A continuous mark and the 15 A breaker mark, filled to
   `wallAmps`; headroom printed under it.
4. **Supply share:** a thin load bar on each `power` region, filled to
   the share above, with the rating printed once.
5. **Accessibility:** the overlay adds a text summary to the map's
   accessible description ("cord A 142 W, cord B 143 W, socket 2.38 A of
   12 A continuous").

## Implementation steps

1. Commit the missing `app/acoustics.py` (DCI-120) so the twin runs, or
   build against `15ddf9c5^`.
2. Write `socketLedger.ts` with Vitest cases: widths monotonic in watts;
   cords A + B equal the wall watts on every step; the cordpull step's
   cord A is 0 and cord B 165; gauge never above 15 A.
3. Draw cords, gauge and bars through `TowerView`'s `overlay` prop; keep
   the region renderer data-driven (no T560-specific coordinates).
4. Check label contrast with the DCI-035 contrast check.
5. Screenshot steps 2, 5 and 7 for the PR.

## Acceptance criteria

- The trace JSON and golden digest are unchanged.
- Cord widths and labels read the step's own `supplyAWatts` and
  `supplyBWatts`; the gauge reads `wallAmps`; nothing is hard-coded.
- At `cordpull` one cord is empty and the other carries the full wall
  watts, and the gauge does not move.
- The overlay passes the contrast check and is described for screen
  readers.

## Effort estimate with reasoning

M (about 4 to 5 hours): one pure helper with tests and an overlay through
an existing prop. Most of the time is scale choices and labels that stay
legible at the map's zoom levels.

## Risks

- Width on a square-root scale may read as "proportional"; the label
  carries the number, and the legend says the scale.
- The 600 W rating is a DC output figure and the cords carry AC watts;
  the share bar must say "of rating", not "efficiency" or "load factor".
- If DCI-120's acoustics work changes the build, the table moves; the
  overlay reads the trace, so only the screenshots need redoing.

## Status history

- 2026-12-12: Proposed (16:00 ET slot). Fields, limits and the cord
  derivation read from `DellPowerEdgeT560` on `add-ai-factory-twins`
  (`5f368ec`); the table is from running that twin's `simulate()` at
  `15ddf9c5^`; the shares are this item's arithmetic.
- 2026-12-13: Approved. John wrote "Approve all improvements that
  haven't been approved so far" in the channel at 17:40 UTC on
  2026-12-13, covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
