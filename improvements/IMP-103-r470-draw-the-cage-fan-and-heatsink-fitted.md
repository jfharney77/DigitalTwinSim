# IMP-103 DellPowerEdgeR470: draw the front cage, fans and heat sink that each step actually fits, so the one change that flips the verdict is visible

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** M
- **Scope:** `DellPowerEdgeR470/frontend`

## Problem
Steps 1 and 2 are the twin's argument: the same 250 W processor and the same standard fans pass behind eight E3.S drives and fail behind ten 2.5-inch drives. Nothing on the map changes between them except which blocks are lit. The front cage is one empty block labelled "Front drive cage" on every step, as in `e2e/artifacts/DellPowerEdgeR470/phase-350w.png`, and `ServerView.tsx` receives no build. `cage`, `cageLabel`, `fan`, `heatsink` and `verdict` are all in the trace and appear only as text at the right. The step-4 refusal by the heat sink looks like a highlight, the same as step 6, where the build is supported.

## Proposed change
The cage block draws its drive openings: eight tall narrow ones for `e3s-8`, sixteen for `e3s-16`, ten for `sff-10`, and so on. The cage id carries the count and type. The label becomes the short cage name.

The fan block prints "standard" or "silver", with one chevron in each fan mark for standard and two for silver. The heat sink block is drawn short for `extended`. For `remote` it has a second section joined by a line, labelled as a sketch because this twin does not give its shape.

The part named by `verdict.rule` carries the verdict: a cross and the watts over for `not_supported`, a tick for `supported`, a question mark for `unknown`. At step 2 the cross is on the fans, which shows what the new cage demanded.

## Implementation steps
1. Add a pure table from cage id to opening count and shape, covering every id in `GET /api/options`.
2. Add a map from `verdict.rule` to a region id; rules with no part (`not-listed`, `tables-disagree`, `none`) put the mark on the processor.
3. Pass the step to `ServerView.tsx` and draw the details inside the existing regions.
4. Unit-test both tables against all 11 steps.

## Acceptance criteria
- Steps 1 and 2 differ on the map in the cage drawing and the verdict mark, and in no fitted part other than the cage.
- Every `verdict.status` has its own shape.
- Each of the five cages draws a different front.
- The tour and region geometry are unchanged; `scripts/smoke.sh DellPowerEdgeR470` passes.

## Risks
Openings are a count, not a scale drawing, and the hint under the map should say so. The anatomy and tour pages have no build, so they must keep the plain blocks. "Extended" and "remote" shapes were not checked against a Dell drawing.
