# TI-080 DellPowerEdgeXE9712: surviving the loss of a power feed takes about twice the shelves that carrying the load does
- **Category:** Intelligence
- **Priority:** P2
- **Status:** Proposed
- **Effort:** S
- **Added:** 2026-12-12

## Summary
The catalog says a lost feed derates the rack and does not drop it. By how much is
arithmetic the buyer can act on. At the trace's 120 kW and 33 kW a shelf, four shelves
carry the load, five survive one shelf, and eight (four on each of two feeds) survive a
feed. With six shelves split three and three, a lost feed leaves 99 kW, 82.5 % of the
load.

## Current state
`DellPowerEdgeXE9712/backend/app/engine.py` reaches `power_watts=120000` at `ready` and
lights `power-shelf-a` and `power-shelf-b`. `catalog.py` (Power category) gives 33 kW a
shelf of six 5,500 W supplies and says shelves are redundant across feeds. No count of
shelves, no N+1 rule and no feed arithmetic exists anywhere in the engine. The
coolant-fault scenario is about liquid.

## Proposed design
Add `backend/app/feeds.py`, pure: inputs load watts, shelf watts, supplies per shelf,
shelf count, the split between feeds A and B, and a failure (none, one supply, one
shelf, feed A). Output usable watts, shortfall, and the share of load that must be shed.
A table of minimum shelf counts for each failure. `GET /api/feeds` and a panel on the
power-on page; the two drawn shelves are labelled "A side" and "B side" and dim in the
panel's preview only. State that how the rack sheds load (GPU power caps, tray drop) is
not modelled. Trace unchanged.

## Implementation steps
1. Find Dell's or NVIDIA's shelf count for the IR9048 / GB200 NVL72 build and use it as
   the default; if not found, default to 8 and label it.
2. Write `feeds.py`, tests, route, panel, leveled copy.
3. Tighten the catalog sentence to quote the computed derate for the default.

## Acceptance criteria
- 120 kW / 33 kW: 4 shelves minimum, 5 for one shelf lost, 8 for a feed lost on an even
  split.
- Six shelves, feed A lost: 99,000 W usable, 21,000 W short.
- One supply lost costs 5,500 W, not a shelf.
- An uneven split reports the worse of the two feeds.
- `GET /api/poweron` in both scenarios is byte-identical.

## Sources to confirm
To confirm: shelf count, whether a shelf takes one feed or two, and the shelf's own
redundancy rating (33 kW may already include a spare supply, which would change every
row). 120 kW is the twin's figure.

## Risks
The one-shelf-one-feed assumption may be wrong. Make it an input and name it on the
panel.
