# IMP-163 PhysicsLifecycle: show only the blocks the chosen product uses, so half the map is no longer a row of zeros

- **Category:** Visual
- **Visual:** yes
- **Priority:** P1
- **Effort:** M
- **Scope:** `PhysicsLifecycle/backend/app/anatomy.py`, `PhysicsLifecycle/frontend/src/components/LifecycleView.tsx`, `regionPaint.ts`

## Problem
The app has two personalities, telecom sites and a circular-design laptop, and both serve the same ten regions. In `e2e/artifacts/PhysicsLifecycle/root.png`, a laptop run, the top half of the map is four large blocks named Coverage map, Cell sites, Integration ledger and Environment, each reading "0%". `backend/app/engine.py` (lines 377 to 383) hard-codes those to 0 unless the product is telecom. They are not measurements of zero; the laptop has no cell sites. The reverse also holds: a telecom run draws a laptop and its battery.

A second fault shares the cause. `secondlife` is set to 100 when the device gets a second owner, and `circularPaint` in `regionPaint.ts` does not override it, so the best outcome in the app is painted saturated red.

## Proposed change
Each personality draws its own blocks at full size and leaves the others out. The laptop map uses the upper area for the device, battery, materials and second life, with the ledger and grid below. The telecom map keeps its four site blocks and drops the laptop row.

Second life is drawn as a yes or no: an empty dashed box before the event, a solid outline with the words "second owner" after it, never on the load ramp.

## Implementation steps
1. In `anatomy.py`, build the two `MAPS` entries from separate region lists, keeping the ids that remain.
2. Re-lay the laptop regions; keep at least the current size for the ledger, whose drawing depends on its width.
3. Make `LifecycleView.tsx` and the region-load test tolerate ids the map does not contain.
4. Give `secondlife` its own paint in `circularPaint`.
5. Check labs, scenarios and deep links that name a removed region.

## Acceptance criteria
- No region on either map is fed by a value the engine hard-codes to zero for that product.
- The region ids on each map are a subset of today's.
- A second-life run shows no red block at the hand-over.
- `pytest PhysicsLifecycle`, `scripts/test_frontends.sh` and `scripts/smoke.sh PhysicsLifecycle` pass; the golden digest is accepted with the reason.

## Risks
A test may require `region_load` keys to equal the map's ids; narrow it to "every drawn region has a value". `grid` feeds both personalities, so check which telecom numbers use it before removing it there.
