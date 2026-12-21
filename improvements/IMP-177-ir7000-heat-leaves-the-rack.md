# IMP-177 DellIR7000: connect the CDU to facility water, so the heat has a way out on the map

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** M
- **Scope:** `DellIR7000/backend/app/anatomy.py`, `DellIR7000/frontend`

## Problem
The twin teaches that heat in equals heat out. On the map the heat does not get out. `anatomy.py` (from line 452) defines a closed coolant loop: supply, four cold-plate branches, and a return that ends inside the CDU. The Facility water block sits 2 units to the right of the CDU with nothing joining them, under a caption that says the heat exits that way (`e2e/artifacts/DellIR7000/thermal.png`, `heat-ledger.png`). The rear door, which takes part of the heat and which the prose places in the same rack loop, has no pipe either.

The loop's two ends are also drawn over text. The supply starts at (6.5, 77) and the return ends at the same height inside the CDU box, so moving dots pass beside the "PowerCool CDU" name.

## Proposed change
Add two flow paths and trim two.

A short facility pair crosses the 2-unit gap between the CDU and Facility water, one line each way, in a different dash from the rack coolant. It is labelled as a separate loop, because the prose says the two liquids never mix. A branch joins the return manifold to the rear door across the gap at x 86 to 88, also one line each way.

The supply and return stop at the CDU's top edge.

## Implementation steps
1. Add the paths in `anatomy.py`. Use `kind="coolant"` for the door branch and its own label for the facility pair.
2. Bind each path to a rate field only if the trace has one; otherwise draw it as a static pipe that is lit by `activeRegions`.
3. End the supply and return at `_R["cdu"].y`.
4. Add a backend test that no path point lies inside a label row.

## Acceptance criteria
- Every block the prose puts in a loop is joined to it on the map.
- No path crosses the CDU or facility name.
- The facility pair shows no moving dots on steps where no heat leaves.
- DCI-246's ribbons and figures are unchanged.
- `e2e/run_check.sh flowpath DellIR7000` and `pytest DellIR7000` pass; the golden digest is accepted with the reason.

## Risks
I did not find a facility-water flow rate in the trace, so no litres-per-minute figure may be printed on the new pair. The door's place in the loop comes from the twin's prose; check its source before choosing which manifold it returns to. `FlowLayer` may require a rate field on every path, in which case the static pipe belongs in the view.
