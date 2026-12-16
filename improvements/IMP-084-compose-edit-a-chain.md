# IMP-084 Let a reader change one input of a coupled chain and see what arrives at the far end

- **Category:** Product
- **Visual:** no
- **Priority:** P3
- **Effort:** L (1-2 days)
- **Scope:** `compose/frontend`, `compose/catalog.py`

## Problem
`compose/` can run an edited chain and the page cannot ask for one. `compose/backend/app/main.py` serves `POST /api/run/custom`, its `ChainRequest` docstring says "the page can edit one and post it back", each preset is published with its `defaultChain`, and `compose/frontend/src/api.ts` defines `postChain`. A grep shows `postChain` is never called. `App.tsx` offers the preset list, playback and an iteration slider. The lesson of a coupling, that a change in one engine shows up in another, can only be watched for values someone else chose.

## Proposed change
A "Change an input" panel under the chain picker, with a few controls per chain declared as data: label, path into the chain JSON, minimum, maximum, step and unit. Examples from `presets.py`: facility water temperature in the warm-water event, `demandGbps` in the gray-fabric chain, `ingestTbDay` for storage. Ranges stay inside what each engine's model already validates.

"Run with my values" posts the edited `defaultChain`. The charts then show the result, with the preset's run kept as a dashed context line so the difference is visible, and the panel lists which values differ. "Back to the preset" restores it. A refusal (the 422 an adapter raises, with its sentence) is shown as written. On the static build, where the custom route is deliberately absent, the panel says the controls need the local backend.

## Implementation steps
1. Add `controls` to `ChainInfo` in `compose/catalog.py` for three chains first.
2. Build the panel and call `postChain`.
3. Merge the preset series into `SeamCharts` as `context`.
4. In `compose/tests`, post each control's minimum and maximum and assert a result or a 422 with a message.

## Acceptance criteria
- Every declared path exists in that chain's `defaultChain`.
- Posting an unchanged `defaultChain` returns the same trace as `GET /api/run`.
- Each extreme value yields seams that pass or a stated refusal.
- Editing is unavailable, with its reason, when `isStatic` is true.

## Risks
Some seam identities may not hold at extremes; the page already reports a broken seam, and the test in step 4 finds these before a reader does. Closed-loop chains may hit `max_iter`; show that as non-convergence.
