# TI-048 PhysicsLifecycle: a 50% chance of a second life is drawn as a certainty, which halves carbon per year with one checkbox
- **Category:** Correctness
- **Priority:** P1
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
Refurbishment odds are compared with 0.5: at 35% the device never gets a second life, at 50% it
always does. The headline then jumps on a single design choice for a reason that is not physical.

## Current state
- `PhysicsLifecycle/backend/app/engine.py`: `refurb_success()` = 0.35 + 0.15 per modular choice;
  at hand-off `if refurb_success(cfg) >= 0.5` sets `second_life`, else recycles.
- Run of the default 2,920-day circular scenario (read only, this session):

| Modular choices | total kgCO2e | useful years | kg per useful year |
|---|---|---|---|
| none | 823.3 | 4 | 205.8 |
| battery only | 919.3 | 8 | 114.9 |
| RAM only | 915.3 | 8 | 114.4 |
| all three | 440.5 | 8 | 55.1 |

With one choice the total carbon goes up and the per-year figure falls 44%.
- `breakeven.py`'s second-life line already uses the odds as a fraction (`odds * e`), so the app
  treats the same number two ways.

## Proposed design
Report the expectation over the two branches: simulate (or compute) both, weight by the odds p, and
give `expected total / expected useful years`. Expected years = 4 + 4p when the first owner keeps
it 4: 5.4 at p = 0.35, 6 at p = 0.5.
The trace keeps one path for animation, chosen by a `secondLifeOutcome` config value
(`likely` default = today's rule, `yes`, `no`), and the summary adds `expectedCarbonPerUsefulYear`,
`expectedUsefulYears` and both branches. The UI labels the path "one possible outcome" and prints
the expectation as the headline. Trace states stay byte-identical; the summary gains fields.

## Implementation steps
1. Factor the hand-off branch so it can be forced.
2. Compute the two branches and the weighted summary.
3. Update the ledger panel, the guided scenarios' questions and `MODEL.md`.
4. Re-check graded labs: any criterion on carbon per year must use the expectation, and reference
   solutions re-run.

## Acceptance criteria
- Expected carbon per year equals `(p*C_yes + (1-p)*C_no) / (p*Y_yes + (1-p)*Y_no)`.
- It is continuous and non-increasing in p for fixed part events.
- Adding one modular choice changes it by less than the branch gap.
- `yes` and `no` reproduce the two traces exactly.
- Default trace digests unchanged.

## Sources to confirm
- Both refurbishment constants are already estimates. No new figure is introduced.
- Ratio of expectations, not expectation of ratios, is the chosen metric; state it in `MODEL.md`.

## Risks
- Labs may become easier or harder to pass; rerun the gaming attempts.
- Fleet readers may prefer "of 100 devices, 35 get a second life"; offer that wording.
