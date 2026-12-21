# IMP-109 DellPowerEdgeR760Thermal: draw each fan's speed and its share of the fan watts, so five fans are seen paying more than six

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** M
- **Scope:** `DellPowerEdgeR760Thermal/frontend`

## Problem
"Kill a fan" teaches that five fans running faster draw more than six running slower, because fan power follows the cube of speed. The map shows none of that. `ThermalChassisView.tsx` fills each fan with the temperature colour, so six running fans are six equal blue rectangles in `e2e/artifacts/DellPowerEdgeR760Thermal/scenario-kill-a-fan.png` at 59% and `air-field-and-margin-rings.png` at 15%. The component reads `fanRpmPct` only to choose one of three dash speeds for the airflow lines. When a fan dies its block says "dead", and its neighbours do not change.

The speed and watts are in the instruments column and a before-and-after table far down the left of the page.

## Proposed change
Inside each fan block draw a dial: an arc whose sweep is `fanRpmPct`, and below it a disc whose area is that fan's watts, `fanPowerW / aliveFans`. Doubling the arc then makes the disc eight times larger, which shows the cube law directly.

When a fan dies, its dial is replaced by the cross that is there now. The other five keep a thin outline of the disc they had just before the event, so the growth is visible without opening the table. Fan watts print once, above the column, as "13.9 W for 6 fans".

The temperature colour stays on the block, behind the dial.

## Implementation steps
1. Write a pure helper from the current tick, the trace and the event list to arc, disc and ghost sizes, with the disc scaled to the run's peak.
2. Draw the dials in the `cooling` regions, below the fan name.
3. Take the ghost from the last tick before the first fan-death event; with no such event there is no ghost.
4. Put speed and watts in each fan's accessible name.

## Acceptance criteria
- Disc area divided by the cube of the arc is constant across a run with a fixed fan kit.
- In the kill-a-fan scenario, once settled, each survivor's disc is larger than its ghost and the total is higher than before.
- Clicking a fan still kills it.
- The drawing changes by step, with no spinning, so reduced motion needs nothing.

## Risks
The fan blocks are about 40 px wide on the present layout, so the dial must be tested at that size. The scale is per run, so discs from two runs cannot be compared; the printed watts can. The even split is exact in this model, which gives every live fan the same speed (`engine.py`, `fan_w = alive_fans * fan_pmax * (rpm / 100) ** 3`), and says nothing about real fans.
