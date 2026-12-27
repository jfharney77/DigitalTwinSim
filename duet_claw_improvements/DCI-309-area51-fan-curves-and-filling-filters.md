# DCI-309 What DellAlienwareArea51's fans can really push: give each intake bank a fan curve and its filter a resistance, so full speed makes about 6.8 Pa and 313 CFM instead of the twin's 16 Pa and 480 CFM, the 770 W exhaust rise is about 4.3 K rather than 2.8 K, and loaded filters take it to about 7 K while the case stays positive in both layouts (estimates)

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-14

## Summary

The Area-51 twin balances seven intake fans against passive rear openings
with an orifice law, Q = K·sqrt(ΔP), K = 120 CFM/sqrt(Pa). It treats each
fan as a fixed flow: at full speed 480 CFM goes in whatever the pressure,
so the case reaches (480 / 120)² = 16 Pa. A real fan delivers less as the
pressure it works against rises, and its filter adds resistance that grows
as dust collects. Sixteen pascals is close to what a 180 mm case fan makes
with no flow at all.

Solving the same balance with a straight-line fan curve per bank,
Q = Q_free·(1 - ΔP / P_max), and a filter drop R·Q², gives (estimates
below):

| Case | Twin today | With fan curves | Filters loaded (60 Pa at free flow) |
|---|---|---|---|
| Full speed: case pressure | 16 Pa | 6.8 Pa | 2.5 Pa |
| Full speed: intake | 480 CFM | 313 CFM | 191 CFM |
| Front / bottom / top banks | 220 / 140 / 120 | 145 / 102 / 66 | 88 / 61 / 42 |
| Exhaust rise at 770 W | 2.8 K | 4.3 K | 7.1 K |
| 30 % speed: pressure, intake | 1.4 Pa, 144 CFM | 0.61 Pa, 94 CFM | 0.23 Pa, 57 CFM |
| With a 55 CFM rear exhaust fan added, full speed | positive | 5.5 Pa | 1.4 Pa (0.85 Pa at 100 Pa loading) |

The twin's lesson survives: with every fan an intake the case cannot go
negative, and even the reviewer's added rear fan leaves it positive. What
changes is the size of the numbers, and a new lesson appears: the filters
that keep the case clean are what the fans spend their pressure on, so a
dirty filter costs cooling before it costs pressure.

## Motivation

- 16 Pa from case fans is not physical; a reader who knows fans will doubt
  the twin at its first number.
- Positive pressure is sold as a dust feature. The same filters set how
  much air the GPU gets; the twin should say how much, and when to clean.

## Current state

On `add-ai-factory-twins` (`5f368ec`), `DellAlienwareArea51/backend/app/engine.py`:

- `FANS`: front 2 x 110 CFM, bottom 2 x 70, top 3 x 40 (illustrative
  installed flows), each with a `filter_id`; `FULL_SPEED_CFM = 480`.
- `VENT_K = 120.0`, `pressure(net_cfm) = (net / K)²` signed;
  `airflow(fan_in, fan_out)`; `AIR_W_PER_CFM_K ≈ 0.569`;
  `PEAK_HEAT_W = 770` (120 W TDP + 575 W GPU + 75 W rest); `REAR_FAN_CFM = 55`.
- `LAYOUTS`: as built, plus a rear fan, and flipped (top and bottom
  exhausting).
- DCI-181 (Approved) draws the pressure on `TowerView` from today's
  numbers; this item changes what it would draw, so it goes first or
  together.

## Proposed design

- `FanBank` gains `p_max_pa` (estimates: front 20, bottom 25, top 15 Pa,
  the last lower because the radiator sits in front of the fans) and
  `filter_r` (Pa per CFM², set so a clean filter drops about 10 Pa at the
  bank's free flow times a loading factor).
- Fan affinity: at speed s, Q_free·s and P_max·s².
- `solve_case(speed, loading, layout) -> CaseBalance`: bisection on case
  pressure p such that Σ intake Q_i(p) = Σ exhaust Q_e(p) + K·sign(p)·sqrt|p|,
  each intake Q_i solved from Q = Q_free·s·(1 - (p + R·Q²) / (P_max·s²)) by
  an inner bisection; an exhaust fan's Q_e = Q_free·s·(1 + p / (P_max·s²)).
- `CaseBalance` reports per-bank flow, pressure, passive out, unfiltered
  in, exhaust rise.
- The trace keeps its steps; its CFM and Pa figures come from `solve_case`,
  and a `filters` table runs loading 0, 1, 3, 6, 10.

## Implementation steps

1. Look for published P-Q curves of 180, 140 and 120 mm fans of the class
   Dell ships (or Dell's own figures) and replace the three P_max
   estimates where a source exists; label the rest.
2. Add `solve_case` and the `filters` table; pin the table above within
   2 % with the stated estimates.
3. Regenerate the goldens with a regression note naming every changed
   figure (16 to 6.8 Pa, 480 to 313 CFM, 2.8 to 4.3 K).
4. Update the tour text and DCI-181's spec numbers.

## Acceptance criteria

- `solve_case(1.0, 0, as-built)` gives 6.8 Pa and 313 CFM; with loading 6,
  2.5 Pa and 191 CFM; at 30 % speed, 0.61 Pa and 94 CFM.
- Pressure is positive for the as-built and rear-fan layouts at every
  loading in the table, and negative for the flipped layout.
- The balance closes on every step (in = out within 0.5 CFM), and
  `exhaustFans` and `unfilteredIntakeCfm` stay 0 as built.

## Effort estimate

M (about 4 to 5 hours): a nested bisection on an existing balance, one new
table, golden regeneration with notes, and text updates.

## Risks

- Fan P_max and filter resistance are estimates until step 1; the
  direction of every change is robust, the sizes are not.
- A straight-line fan curve is a simplification near stall; the operating
  points here sit in the middle of the curve, where it holds best.

## Status history

- 2026-12-14: Proposed (catalog run, sixty-second batch). Figures computed
  for this spec from the twin's constants on `5f368ec` with the stated
  estimates.
- 2026-12-15: Approved by John. He wrote "approve all DCI that has not
  been implemented yet" in the channel at 02:27 UTC on 2026-12-16 (21:27 ET
  on 2026-12-15), covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
