# IMP-171 DellProMaxGB10: draw the cable as two lanes, out and back, clear of the adapter names

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** S
- **Scope:** `DellProMaxGB10/frontend/src/components/PairView.tsx`, `App.tsx`

## Problem
The decode step is titled "every token crosses the cable and comes back". The map draws one dashed line with no direction. In `e2e/artifacts/DellProMaxGB10/step-10.png` it starts at the middle of the first GPU, runs down inside the GPU box, turns through the "ConnectX-7" name on one side, and does the same on the other. `trafficPath()` in `PairView.tsx` (line 305) uses the centre line of each network block and a vertical run 1.5 units inside its edge, so it crosses both names whenever there is traffic.

The prefill step uses the same drawing, although there the prompt goes one way, through the first box and then the second. The one difference in direction between the two steps is not shown.

## Proposed change
Show traffic as lanes between block edges. A short stub joins the bottom of each GPU (y 30) to the top of its network block (y 34). Between the two network blocks, over the cable (x 44 to 56), there are two thin parallel lanes with arrowheads: one left to right, one right to left.

Prefill lights only the outward lane. Decode and the steady state light both. The weights step keeps its single heavy line, with an arrowhead, starting from the edge of the drive. Nothing is drawn inside a network block, so its name stays clear.

## Implementation steps
1. Split the `tokens` value of `CableTraffic` into `prefill` and `decode` in `trafficOf()` in `App.tsx`, from the step's `phase`.
2. Rewrite `trafficPath()` to use region edges and lanes 1 unit apart around the cable.
3. Keep `outage.cableDown` as the state that hides both lanes.
4. Recapture steps 8, 9 and 10.

## Acceptance criteria
- No traffic line crosses a region label.
- Prefill shows one arrow, decode and steady show two in opposite directions.
- Steps before the link trains show no lane.
- The peer-lost scenario shows no traffic after the cable or unit is down.
- `scripts/smoke.sh DellProMaxGB10` passes; no golden changes.

## Risks
The cable is 1 unit tall, so the lanes sit on its upper and lower edges and need their own colour contrast against it. Moving dots are optional; if added they must use the shared flow styles that stop under reduced motion. DCI-266's turn strip sits under the map and is unaffected.
