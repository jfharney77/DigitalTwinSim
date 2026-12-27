# IMP-036 compose: stop printing "0.04 = 0.01 MW" and draw the two sides against the tolerance

- **Category:** Visual
- **Visual:** yes
- **Priority:** P1
- **Effort:** M (2-6 h)
- **Scope:** compose/frontend

## Problem
`compose/frontend/src/components/ChainStrip.tsx` line 37 always joins the two live values with `=`. In `e2e/artifacts/compose/chain-factory-fed.png` the connectors read "0.04 = 0.01 MW" and "1.14 = 1.15 PUE". The facility-power connector also says "holds" in green while its own note says "outside tolerance - named: gpu_tier_vs_detailed". A reader sees a false equation and a green verdict on a gap.

## Proposed change
Replace the text equation with a small comparison drawing inside each connector:
- Two thin horizontal bars on one shared scale, labelled with the source and target engine names and their values.
- A shaded band around the source value as wide as `seam.tolerance`. A target bar ending inside the band is within tolerance.
- Three verdict states, each with a word and a shape so colour is not the only cue: "matches" (solid tick), "gap, cause named" (amber, hollow diamond, the cause name shown), "broken" (red cross).
- The signed difference printed beside the bars ("+0.03 MW"). No `=` or ≠ sign.
- When both values are zero (tick 0), show "nothing flowing yet" in place of two empty bars.
No animation; bars move only with the cursor. Dark ground as today.

## Implementation steps
1. Add `SeamMatch.tsx` with a pure helper that returns the verdict from lhs, rhs, tolerance and whether a cause is named.
2. Use it in `ChainStrip.tsx` for both the live and over-the-run branches.
3. Check how `compose/seam.py` marks a named gap as holding and pass that flag to the client if it is only in the note text now.
4. Add the helper's test beside the other frontend unit tests (`scripts/test_frontends.sh`).

## Acceptance criteria
- No connector renders the `=` character between two values that differ at the displayed precision.
- The factory-fed facility_mw connector shows the named-gap state, not the plain holds state.
- Each verdict is readable without colour.

## Risks
Some seams compare percentages or counts whose tolerance is per tick; confirm `tolerance` is in the same unit as lhs and rhs for all nine couplings before drawing the band.
