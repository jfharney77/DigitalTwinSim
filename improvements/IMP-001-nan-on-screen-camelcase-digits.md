# IMP-001 Stop printing "1 in NaN" and "undefined A": digit-suffixed fields miss the UI's names

- **Category:** Correctness
- **Visual:** yes
- **Priority:** P1
- **Effort:** M
- **Scope:** PhysicsME5, PhysicsRackPower, DellPowerEdgeR7725, e2e/smoke.spec.ts

## Problem
`e2e/artifacts/PhysicsME5/scenario-rebuild-20tb.png` shows "chance of loss in 1 year: 1 in NaN" and the same for 5 years. The cause is the camel-case alias: `p_loss_1y` serialises as `pLoss1Y` (capital Y), while `PhysicsME5/frontend/src/types.ts:161-164` and `components/Instruments.tsx:55,59` read `pLoss1y`. I printed the aliases from each backend's own models. The same mismatch exists in `PhysicsRackPower`: `mean_amps_60s` serialises as `meanAmps60S`, and `components/PhaseMeters.tsx:229` reads `s.meanAmps60s?.[p].toFixed(1)`, so the breaker rows should read "60 s mean undefined A, RMS undefined A". `DellPowerEdgeR7725/frontend/src/types.ts:126-127` declares `bindsFraction15w` against a served `bindsFraction15W`; I found no component reading it yet.

## Proposed change
The ME5 durability rows show the odds ("1 in 2,000" style), and the rack-power breaker rows show the 60-second mean and RMS amps. A missing number is never printed: the two formatters return a dash for a non-finite input. The smoke run fails any route whose visible text contains `NaN`, `undefined A` style fragments or `[object Object]`, so this class of bug is caught for every app.

## Implementation steps
1. In the three backends give the affected fields explicit aliases matching the frontends (other twins already do this, for example `camel("maxH70w")` in `NvidiaJetsonAGXThor/backend/app/models.py`).
2. Make `fmtChance` and `fmtYears` in `Instruments.tsx` return a dash for non-finite input.
3. Add a test, in `twinkit` or each component, that every alias of a field matching `_[0-9]+[a-z]` appears in the frontend's `types.ts`.
4. In `e2e/smoke.spec.ts` scan `document.body.innerText` for `\bNaN\b` and `\bundefined\b`, with a per-route allow list for prose.
5. Accept the changed golden digests with a reason.

## Acceptance criteria
- The ME5 rebuild scenario shows no `NaN`; the rack-power breaker rows show numbers.
- The new alias test fails if one alias is reverted.
- The smoke scan passes on every component, or each exception is listed in its `smoke.json`.

## Risks
Saved share links or the hosted static answers may carry the old key names; rebuild the site. Prose may legitimately contain "undefined", hence the allow list.
