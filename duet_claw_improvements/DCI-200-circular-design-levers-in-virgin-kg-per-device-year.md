# DCI-200 Rank the levers in DellCircularDesign by virgin material per device-year: repair (4 to 7 years) cuts it 43 %, a three-year second life for the 3,100 refurbished laptops 32 %, and the recycled share rising from 34 % to 46 % 18 %, and derive that 46 % from the cohort's own 3,350 reclaimed kilograms instead of typing it (it needs 54 % of them to come back as usable feedstock)

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-10

## Summary

The twin's docstring says "service-life extension — not recycling — is
the largest lever in the whole arithmetic", but the trace never does that
arithmetic. It also types the second pass's recycled share
(`SECOND_PASS_RECYCLED_PERCENT = 46`) as a constant, though the cohort's
own flows decide it. This item adds one metric, virgin kilograms per
device-year of service, computes each lever's effect on it from the
twin's constants, and replaces the typed 46 % with a mass balance that
exposes the one assumption it hides: how much reclaimed mass is usable
again.

## The model

Virgin material per device-year:

  v = M · (1 − s) / (D · L₁ + D_r · L₂)

with cohort mass M = 10,000 kg, recycled input share s, D = 5,000
devices, first-life years L₁, refurbished devices D_r = reused kg / 2 kg
= 3,100, second-life years L₂.

Second-pass recycled share, if the next cohort of the same mass takes
the reclaimed mass R = 3,350 kg at feedstock yield y and fills the rest
from the market at the first-pass share s₁ = 34 %:

  s₂ = (R·y + s₁ · (M − R·y)) / M

## Worked case (twin constants; L₂ = 3 years and y are estimates)

| Case | s | L₁ | Second life | v (kg per device-year) | Change |
|---|---|---|---|---|---|
| No repair, no reuse | 34 % | 4 | none | 0.330 | baseline |
| Repair alone | 34 % | 7 | none | 0.189 | −42.9 % |
| Reuse alone | 34 % | 4 | 3,100 × 3 y | 0.225 | −31.7 % |
| Recycled share alone | 46 % | 4 | none | 0.270 | −18.2 % |
| Repair + reuse | 34 % | 7 | 3,100 × 3 y | 0.149 | −54.9 % |
| All three (the trace) | 46 % | 7 | 3,100 × 3 y | 0.122 | −63.1 % |

- The twin's ranking holds: repair, then reuse, then recycling.
- **The 46 %:** with y = 1, s₂ = 56.1 %. The typed 46 % needs
  y = 0.12 / (0.66 × 0.335) = **0.543**, that is, only 54 % of the
  reclaimed 3,350 kg returning as usable feedstock. That is plausible
  (alloys and plastics downcycle) but it is an assumption the trace
  should state, not hide.
- Carry-over: with y = 0.543, 18.2 % of the next cohort is this cohort's
  matter, and 3.3 % of the cohort after that.

## Motivation

A circular-design twin is strongest when it ranks levers with numbers a
buyer can check. Deriving the second-pass share also makes the
`recycledInputPercent` field a consequence of the mass ledger the twin is
built around, in the spirit of its "mass in equals mass out" invariant.

## Current state

- `DellCircularDesign/backend/app/engine.py`: `COHORT_DEVICES = 5_000`,
  `COHORT_MASS_KG = 10_000`, `FIRST_PASS_RECYCLED_PERCENT = 34`,
  `SECOND_PASS_RECYCLED_PERCENT = 46` (typed), `UNREPAIRED_SERVICE_YEARS
  = 4`, `REPAIRED_SERVICE_YEARS = 7`, `REUSED_KG = 6_200`,
  `RECLAIMED_KG = 3_350`, `LOST_KG = 450`; the trace's last step shows
  `recycledInputPercent` 46.
- `components.json` marks the twin partial; no `CustomerSetup` page yet.

## Proposed design

- `backend/app/levers.py` (pure): `virgin_per_device_year(...)`,
  `second_pass_share(reclaimed_kg, yield_, first_share, mass)`,
  `levers_table(...)`.
- Engine: `SECOND_PASS_RECYCLED_PERCENT` computed as
  `round(100 · second_pass_share(RECLAIMED_KG, FEEDSTOCK_YIELD, 0.34,
  COHORT_MASS_KG))` with `FEEDSTOCK_YIELD = 0.543` labelled an estimate,
  so the trace still shows 46 and a test proves it is derived.
- `GET /api/levers` and a `LeversPanel`: three sliders (years, second
  life, yield) and the six-row table, sorted by effect.

## Implementation steps

1. Write `levers.py`; tests pin the six rows to three decimals, s₂ = 0.561
   at y = 1 and 0.46 at y = 0.543, and the carry-over figures.
2. Replace the typed constant with the derived one; the golden digest
   must be unchanged because the value stays 46.
3. Add the endpoint and panel; copy marks L₂ and y as estimates.
4. Look for a Dell or industry figure for second-life length of
   refurbished business laptops and for usable yield of shredded laptop
   fractions; cite or keep the estimates labelled.

## Acceptance criteria

- `recycledInputPercent` at the reborn step is still 46, now derived.
- The mass ledger invariant and every existing test unchanged.
- The panel ranks the levers from the formula, not a fixed order.

## Effort estimate with reasoning

M: two small pure functions, one constant made derived, one endpoint and
one panel. About 4 hours.

## Risks

- Reuse here assumes a refurbished laptop displaces a new one; if it
  serves a buyer who would not have bought new, its credit is smaller.
- Per-device mass is the cohort average (2 kg); devices differ.

## Status history

- 2026-12-10: Proposed (20:00 ET slot). Constants and trace values from
  the unchanged engine on `add-ai-factory-twins` 5a22ed8; table computed
  by hand and checked with a scratch script. First item for
  DellCircularDesign.
- 2026-12-10: Approved. John wrote "Approve all" in the channel at 03:25
  UTC on 2026-12-11, covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
