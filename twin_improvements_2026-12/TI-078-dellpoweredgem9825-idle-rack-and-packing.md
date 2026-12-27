# TI-078 DellPowerEdgeM9825: a booted, idle rack already draws 47 % of its full load, so packing work saves nothing unless the emptied sleds are powered off
- **Category:** Intelligence
- **Priority:** P3
- **Status:** Proposed
- **Effort:** S
- **Added:** 2026-12-12

## Summary
36,864 cores online is not 36,864 cores earning. A planner sets the share of the rack
   that is busy and compares three placements: spread over every node, packed with the
   rest idle, and packed with the rest powered down to standby. In the twin's own
   per-node budgets the first two draw the same, and only the third saves: about 24.5 kW
   at half load.

## Current state
`DellPowerEdgeM9825/backend/app/engine.py` has `_LINKED` (420 + 170 + 90 W) plus 30 W
standby, 710 W a node booted and idle, and `NODE_FULL_WATTS = 1500`. The trace shows
power-on to full load only. `margins.py` (DCI-204) asks which limit binds at full load;
no code asks what a partly used rack costs.

## Proposed design
Add `backend/app/packing.py`, pure, reusing `_LINKED`, `_FULL`, `_STANDBY_W`,
`heat_ledger` and `coolant_rise_c`. Node power is taken as linear between idle and full
(an assumption, stated). For a busy share `u`:
- spread: 72 x (710 + u x 790);
- packed, rest idle: n x 1500 + (72 - n) x 710, with n = ceil(72u);
- packed, rest off: n x 1500 + (72 - n) x 30.
Return watts, liquid and air split, coolant rise, cores ready now, and minutes to get
the powered-off cores back (the trace's own power-to-load times). `GET
/api/packing?busy=0.5&level=`, a slider panel on the bring-up page. Default trace
unchanged.

## Implementation steps
1. Write `packing.py` and tests.
2. Add route, models, leveled copy and panel.
3. State on the panel that a real power curve is not a straight line, so spread and
   packed will differ on hardware.

## Acceptance criteria
- At full boot-idle the rack draws 51,120 W, 47.3 % of 108,000 W.
- At u = 0.5: spread 79,560 W, packed-idle 79,560 W, packed-off 55,080 W.
- liquid + air == IT on every row, no tolerance.
- At u = 1 the three rows are equal to the trace's full-load step.
- `GET /api/poweron` is byte-identical.

## Sources to confirm
Every wattage is the twin's estimate; Dell publishes no M9825 per-node power. Before
wording the remedy, confirm that iDRAC or the M9825's management supports scripted
power-off and on of a sled, and that the linear model is named as a simplification.

## Risks
The headline percentage is only as good as two invented budgets. Lead with the structure
(idle draw is large; packing alone moves nothing in a linear model) and keep the
kilowatts marked illustrative.
