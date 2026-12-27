# IMP-097 Correct PhysicsCompute's two map sentences that its engine contradicts

- **Category:** Correctness
- **Visual:** no
- **Priority:** P2
- **Effort:** S (<2 h)
- **Scope:** `PhysicsCompute/backend`, `tools/claim_lint_allow.json`

## Problem
`PhysicsCompute/backend/app/anatomy.py` gives every region with `i % 4 == 0` the text "An early seat in the airstream — coolest air, last to throttle." That covers GPU 1 and GPU 5. The engine (`engine.py`, around line 540) sets each XE7745 seat's inlet to room air plus `p * positional_preheat_c` for positions 0 to 7, so GPU 5 is downstream of four cards. A reader clicking GPU 5 is told the opposite of what the trace shows.

The tray-3 region (`anatomy.py`, around line 433) says the bottom trays "throttle first when the loop is stressed". `duet_claw_improvements/IMPLEMENTATION_2026-12-10.md` records both sentences as contradicted by the engine and left unchanged; `tools/claim_lint.py` lists them as known false.

## Proposed change
Key the first sentence on the engine's order: GPU 1 is the coolest seat, GPU 8 the warmest, and the seats between are described by how many cards sit upstream ("breathes air warmed by four cards"). Say that the two drawn rows are one airstream in this model, because the map's second row invites the wrong reading. For tray-3, state what the engine does with parallel coolant feeds (`engine.py`: every tray takes in the supply water) and drop the ordering claim.

## Implementation steps
1. Rewrite the f-string per seat and the tray-3 description, at each reading level that has a variant.
2. Turn the new ordering statements into `Claim`s in `PhysicsCompute/backend/tests/test_claims.py`.
3. Remove the known-false entries from `tools/claim_lint_allow.json`.
4. Accept the golden digest for PhysicsCompute with the reason.
5. Search `Learn/course.js` for both phrases.

## Acceptance criteria
- `python3 tools/claim_lint.py` reports no known-false entry for PhysicsCompute.
- A claim test asserts GPU inlet temperature rises with seat number in a loaded XE7745 run.
- `pytest PhysicsCompute Learn` passes.

## Risks
Whether a real XE7745 puts all eight slots in one airstream is not established in this repo. The text should describe the model and say so, with the physical layout listed as to confirm.
