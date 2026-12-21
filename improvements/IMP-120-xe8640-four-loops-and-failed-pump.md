# IMP-120 DellPowerEdgeXE8640: draw four loops that do not overlap, mark the failed pump, and uncross the facility-water label

- **Category:** Visual
- **Visual:** yes
- **Priority:** P1
- **Effort:** M
- **Scope:** `DellPowerEdgeXE8640/frontend`, `DellPowerEdgeXE8640/backend/app/anatomy.py`

## Problem
Three things on this map are wrong or hard to read.

The loops are not loops. `_loop()` in `anatomy.py` gives each GPU a one-way line to the radiator. The lines for H100 1 and 2 run at the same height and overlap, as do 3 and 4, so four circuits look like two pipes. They are drawn on top of the blocks, so each passes through the word "Pump" and over the front fans (`e2e/artifacts/DellPowerEdgeXE8640/scenario-pump-out.png`).

A failed pump is hard to spot. When `pump-g3` fails it only loses its highlight, so it looks like a part that is idle at this step. The loops keep moving, and that is deliberate: the step's text says the design allows one pump to be out, that Dell does not publish how the loops are plumbed, and that the heat is drawn still leaving. The saved screenshot shows the later shutdown step, so I read this one in the code.

The red strike through "Facility water: not connected" crosses the words it is meant to support.

## Proposed change
Each GPU gets its own closed circuit: out from the cold plate, through its pump, to its own quarter of the radiator, and back on a parallel line. Supply is thin and return thick, so the direction reads without colour. The eight lines run in the gaps between blocks.

A failed pump has a cross and a dashed outline. Its circuit keeps its markers, because the trace says the heat still leaves, and a short note on the map says how it does so is not published. The GPU above it gets no claim about speed. At the shutdown step every circuit is still.

The facility-water box keeps its dotted outline. A short gap with two capped pipe ends at its left replaces the strike, clear of the text.

## Implementation steps
1. Split the radiator's height into four lanes in `_loop()` and return closed point lists.
2. Pass the failed pumps to the map from the scenario step. Leave the rates as they are.
3. Draw the circuits beneath the region labels in `ChassisView.tsx`.
4. Replace the strike line, then accept the golden digest with the reason.

## Acceptance criteria
- No two circuits share a segment and none crosses a label.
- At the fault step exactly one pump, `pump-g3`, has the cross, and `liquidLoopWatts` is unchanged.
- At the shutdown step no circuit has moving markers.
- The words "not connected" are fully legible.
- `e2e/run_check.sh flowpath DellPowerEdgeXE8640` and the smoke run pass.

## Risks
Four separate circuits are the twin's assumption: Dell publishes no loop diagram or pump count, and the real loops may share one. The drawing must stay labelled illustrative, and it must not suggest that a failed pump stops its loop.
