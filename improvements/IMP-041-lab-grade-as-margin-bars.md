# IMP-041 Show a lab's grade as measured-against-limit bars, not "measured 464 s (needs <= 0)"

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** M (2-6 h)
- **Scope:** packages/twin-ui, the LabPanel.tsx of each app with labs

## Problem
After grading, each criterion is a line of monospace: "measured 464 s (needs <= 0)", "measured 85.3 °C (needs <= 85)" (`PhysicsCDU/frontend/src/components/LabPanel.tsx` line 174; `e2e/artifacts/PhysicsCDU/lab-full-rack-lean-pumps.png`). A miss by 0.3 degrees and a miss by the whole run look the same: a red cross. Only the optional objective has a bar. The reader learns whether they passed, not how close they are.

## Proposed change
Each criterion row gets a 160 px bar:
- A tick at the threshold, the allowed side lightly filled, and a marker at the measured value.
- The margin in words beside it: "0.3 °C over", "464 s over", "1.1 kW-compute to spare".
- Pass and fail use a tick or cross plus the marker shape (filled or hollow), so colour is not needed.
- After a second grading, the previous attempt stays as a faint ghost marker, so the reader sees which way their change moved each measure.
- The existing expandable explanation and equation stay below.
Failed rows sort first. No animation under reduced motion; otherwise the marker slides once from the ghost position.

## Implementation steps
1. Add `CriterionBar.tsx` in `packages/twin-ui` with a pure layout helper (scale from threshold, measured and op, handling zero thresholds).
2. Use it in each `LabPanel.tsx`, keeping the previous result in component state.
3. Unit-test `<=`, `>=`, a zero threshold and a value far off scale (marker pinned at the end with an arrow).
4. Rebuild and run the labs routes in the smoke test.

## Acceptance criteria
- Every graded criterion shows a bar and a worded margin.
- The raw operator strings `<=` and `>=` no longer appear.
- Regrading shows a ghost at the earlier value.

## Risks
A sensible scale is not given by the data for count-like criteria ("0 errors"); those should show the count only, without a bar. The 17 panels differ from each other, so each needs its own edit.
