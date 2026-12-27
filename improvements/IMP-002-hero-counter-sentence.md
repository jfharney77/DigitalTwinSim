# IMP-002 Fix the hero counter's doubled sentence: "would mean Above zero would mean..."

- **Category:** Visual
- **Visual:** yes
- **Priority:** P1
- **Effort:** S
- **Scope:** packages/twin-ui/src/components/herocounter, 15 components' backend/app/viz.py

## Problem
`HeroCounter.tsx` renders the foot line as `Anything but ${expected} would mean ${props.meaning}.`. It expects `meaning` to be a lower-case clause with no full stop. An AST scan found 76 literal `meaning` strings in `HeroCounterSpec` calls, 16 of which (15 components) are full sentences, most starting "Above zero would mean". `e2e/artifacts/DellAlienwareArea51/viz-page.png` shows the result: "Anything but 0 CFM would mean Above zero would mean the case was pulling room air in through its gaps, past the filters.." Affected components include DellPowerEdgeR770, DellPERC13, DellPowerEdgeXE9785L, DellSafeBIOS, DellPowerSwitchS5448F and DellPro14Premium. The same template feeds the accessible name in `heroLogic.ts` (`heroAccessibleName`).

## Proposed change
Every hero tile reads as one clean sentence, for example "Anything but 0 CFM would mean the case was pulling room air in past the filters." The contract (a clause: starts lower-case or with a proper noun, no final stop) is written in `twinkit/viz.py` and enforced there, so a new twin cannot repeat it.

## Implementation steps
1. Rewrite the 16 strings in their `viz.py` files to the clause form. `DellPowerEdgeR760xa` ("Above zero, the front cards...") needs rewording, not trimming.
2. Add a validator to `HeroCounterSpec` in `twinkit/viz.py`: reject a trailing full stop and a leading "Above ", "Anything " or "Below ".
3. Add a negative case to the twinkit tests, as the repo's mutation rule requires.
4. Add a `packages/twin-ui/test/herocounter.test.ts` case that renders both templates.
5. Accept the changed goldens and rebuild the affected frontends.

## Acceptance criteria
- No served `viz` response contains "would mean Above" or ".." after templating.
- The validator rejects the old Area-51 string.
- Root `pytest` passes, including `Learn` (check whether any quoted string is pinned).

## Risks
The wording change is served data, so goldens move. Proper nouns at the start of a clause make a "must be lower-case" rule too strict, so the validator checks only the listed openers.
