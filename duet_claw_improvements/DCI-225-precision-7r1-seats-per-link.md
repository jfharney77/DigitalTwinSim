# DCI-225 How many remote seats a link carries, in DellProPrecision7R1: one seat's stream runs 6 to 60 Mbit/s across the twin's own session (24.5 Mbit/s on average under an estimated working mix), so a 1 GbE office link sized for every seat repainting at once holds 15 seats, 24 at a 0.1 % chance of running short, and 36 only if you size to the average

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-11

## Summary

The Pro Precision 7 R1 twin follows one remote 1:1 session and itemises
its cost: pixels down at 60 Mbit/s for the first frame, 8 while loading,
45 while interacting, 6 while a long render runs, 50 on the repaint after
a link drop and 30 while writing output, with input up at 2 to 40 kbit/s
and a 22 ms round trip (all the twin's illustrative figures). A buyer's
next question is how many of these seats share one link.

This item reads the twin's per-step rates as a per-seat distribution,
weights them by an estimated share of a working day (interact 40 %,
render 35 %, load 10 %, finish 8 %, full repaint 2 %, off 5 %), and
sizes a link three ways, assuming seats act independently:

| Link (90 % usable) | Peak-sized (60 Mbit/s each) | 1 % short | 0.1 % short | 0.01 % short | Average-sized |
|---|---|---|---|---|---|
| 500 Mbit/s WAN | 7 | 12 | 10 | 9 | 18 |
| 1 GbE | 15 | 27 | 24 | 22 | 36 |
| 10 GbE | 150 | 333 | 323 | 315 | 367 |

Mean 24.5 Mbit/s, standard deviation 19.3. The "short" columns are the
exact probability, at a random instant, that the seats' combined rate
exceeds the link (convolution of the per-seat distribution). The lesson:
peak sizing wastes most of a link, average sizing fails often, and the
answer is a risk the buyer chooses; sharing gets better as the link
grows (2.2 times the peak count at 10 GbE, 1.6 at 1 GbE).

## Motivation

- It answers the deployment question the twin's own "costs: latency,
  bandwidth" closing step raises, with its own numbers.
- DCI-173 (Approved) covers the 7 R1's turbo and power budget; nothing
  covers the network side.

## Current state

On `add-ai-factory-twins` (5a22ed8),
`DellProPrecision7R1/backend/app/engine.py`: eleven steps with
`pixelsDownMbps` (0, 0, 0, 60, 8, 45, 6, 0, 50, 30, 0), `inputUpKbps`
(4, 2, 40, 2, 4, 20 where active) and `roundTripMs` 22, all labelled
illustrative in the copy; `FRAME_MB = 33.2`. No sizing exists. Running
the unchanged engine gives the rates above.

## Proposed design

- `DellProPrecision7R1/backend/app/seats.py`, pure: `seat_mix()` reads
  the rates from `simulate()` by phase (no second copy of the numbers)
  and pairs them with the labelled time shares; `overflow(n, cap)` by
  exact convolution on a 1 Mbit/s grid; `seats(cap, eps)`; the table
  above.
- `/api/seats?cap=&eps=` and a `SeatsPanel` with a link picker, a risk
  picker and a small histogram of the combined rate for the chosen count.
- Upstream check: input up is at most 40 kbit/s a seat, so 1,000 seats
  use 40 Mbit/s; the panel shows the uplink is never the limit.

## Implementation steps

1. `seats.py` with tests pinning mean 24.5, sd 19.31, and the 12 table
   cells; a seeded Monte Carlo check (seed 225).
2. A sensitivity sweep on the time shares (interact 25 % to 55 %),
   reported in the panel as a range.
3. Endpoint, panel and copy at the twin's reading levels, stating the
   independence assumption (a whole team reconnecting after an outage
   repaints together, which is the peak-sized case).

## Acceptance criteria

- Per-step rates come from the engine, not retyped.
- Table reproduced exactly; Monte Carlo within its 99 % interval.
- The copy names the time shares as estimates and the 22 ms round trip
  as unaffected by seat count until the link saturates.

## Effort estimate with reasoning

M: one pure module over existing trace fields, one endpoint and one
panel; the convolution is a few lines.

## Risks

- Real remote-display protocols adapt their bitrate to the link, so a
  "short" instant degrades quality rather than dropping a session; the
  copy says the table is about keeping full quality.
- Seats are not independent at shift start or after an outage; the
  peak-sized column is the honest number for that moment.

## Status history

- 2026-12-11: Proposed (16:00 ET slot). `DellProPrecision7R1` README and
  `engine.py` read and run on `add-ai-factory-twins` 5a22ed8; table from
  a scratch script (exact convolution).
- 2026-12-11: Approved. John wrote "approve all new features" in the
  channel at 04:17 UTC on 2026-12-12, covering every item then marked
  Proposed; priority unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
