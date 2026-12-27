# IMP-098 Make PhysicsCompute's XE9680 and the XE9680 twin agree on losing three supplies

- **Category:** Correctness
- **Visual:** no
- **Priority:** P2
- **Effort:** M (2-6 h)
- **Scope:** `PhysicsCompute/backend`, `DellPowerEdgeXE9680` (reference only)

## Problem
The XE9680 twin's PSU description (`DellPowerEdgeXE9680/backend/app/anatomy.py`, around line 465) says that losing a feed of three leaves 8.4 kW and that Dell's 3+3 mode runs on with reduced GPU performance.

PhysicsCompute models the same machine with `PSU_COUNT["xe9680"] = 6`, pools all surviving supplies, and powers off when draw exceeds 1.05 times capacity for 30 s (`engine.py`, `constants.py`). It has no throttle for short supply. The comment on `psu_capacity_w` says "N+N", which the engine does not implement.

Run at full GPU and CPU load, killing supplies at t=60 s:

| Supplies lost | DC draw | Capacity | Result |
|---|---|---|---|
| 1 | 11,430 W | 14,000 W | runs |
| 2 | 11,430 W | 11,200 W | runs, at 102 % |
| 3 | 11,430 W | 8,400 W | whole server off |

So one twin teaches "slower" and the other "dark" for the same event.

## Proposed change
When the surviving capacity is below demand on an XE9680, clamp GPU power so that draw fits capacity, set the throttled flag, and log "Supply short: GPUs capped to fit N supplies". Keep the trip for the case where even floor power does not fit. Cap at capacity rather than 105 %. Fix the `N+N` comment, and leave XE7745 behaviour alone until its own supply policy is sourced.

## Implementation steps
1. Add the clamp in `simulate()` before the trip check, XE9680 only.
2. Add a guided note or log entry that names the three-supply case.
3. Test 0 to 5 lost supplies.
4. Accept the golden digest and re-check any lab or `Learn/course.js` figure that uses a PSU kill.

## Acceptance criteria
- Three kills leave the server powered with `dcPowerW` at or under 8,400.
- One kill changes nothing in the trace.
- A test fails if the two twins' capacity figure for three supplies differs.
- `pytest PhysicsCompute Learn` passes.

## Risks
The 3+3 behaviour rests on the narrative twin's text. Confirm it in that twin's `sources.json` documents before changing the engine; the cap level Dell applies is to confirm and must be labelled an estimate.
