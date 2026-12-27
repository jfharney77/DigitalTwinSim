# TI-111 DellPowerEdgeR770AP: the AP socket is about 1.5 times an R770 socket for every kind of work, because its roofline ridge does not move
- **Category:** Visual
- **Priority:** P2
- **Status:** Proposed
- **Effort:** S
- **Added:** 2026-12-12

## Summary
The twin shows 1.5 times the bandwidth and nearly the same GB/s per core. A buyer
may conclude the AP is for memory-bound work. It is not specially so: compute
grew by the same factor. With the twin's own clock and efficiency estimates, the
R770 ridge is 86 x 2.0 x 32 / (0.8 x 409.6) = 16.80 FLOP/byte and the AP ridge is
128 x 2.0 x 32 / (0.8 x 614.4) = 16.67. The two roofs are parallel: 1.50 times on
the slope, 1.49 times on the flat. What the AP buys over the R770 is fewer
sockets for the same balance, not a different balance. Draw it.

## Current state
- `DellPowerEdgeR770AP/backend/app/memory.py`: `ridge_flop_per_byte()`,
  `peak_gflops()`, `sustained_gbps()`, `TRIAD_FLOP_PER_BYTE`.
- `engine.py` serves `ridgeFlopPerByte` per step for the AP only.
- `frontend/src/types.ts` declares the field; no component draws it. There is a
  `BandwidthTable.tsx` and no roofline.

## Proposed design
- `memory.py`: `roof(cores, channels, mts, intensity)` = min(peak, I x sustained)
  and `rooflines()` returning R770, AP, and the MRDIMM counterfactual.
- API: add `roofline` beside `table` in the `/api/memory` response (additive; the
  trace steps are unchanged, the golden digest is accepted with that reason).
- UI: a log-log SVG under the trace with the two roofs, the ridge ticks, the
  triad point (0.083 FLOP/byte) and a slider for intensity that reads out
  "AP socket / R770 socket = N.NN". The MRDIMM roof is dashed: it is the one
  change that moves the ridge (to about 12.1), and Dell does not sell it.

## Implementation steps
1. Functions and tests in `memory.py`.
2. Response field and type; `Roofline.tsx` with its drawing arithmetic in a
   plain module tested by `npm test`.
3. One paragraph of leveled copy; contrast check entry.

## Acceptance criteria
- Ridges 16.80 (R770) and 16.67 (AP) within 0.01; MRDIMM ridge 12.12.
- The AP/R770 ratio lies between 1.48 and 1.51 at every intensity from 0.01 to
  100 FLOP/byte.
- The chart labels the clock and efficiency as estimates.
- Trace steps byte-identical.

## Sources to confirm
No new source. `ETA` cancels between the two machines. `AVX_CLOCK_GHZ` = 2.0 is an
estimate for the AP and is here applied to the R770's 86-core part as well; that
part's AVX-512 clock was not read, and a different clock scales the flat roof.
The R770's 8 channels and 86 cores are the R770 twin's figures.

## Risks
The parallel result rests on the equal-clock assumption. Put a second slider on
the R770 clock so a reader sees how far the flat roofs can separate, and word the
headline "at equal all-core clocks".
