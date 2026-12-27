# TI-007 DellAlienwareArea51: a clogged filter in a positive-pressure case costs airflow, not cleanliness, and the case stays "positive" while it does

- **Category:** Scenario
- **Priority:** P2
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
Every fan blows in through a removable filter, so the owner's one maintenance job is the filters. The twin has no way to show what skipping it does. Half-block the bottom filter and the counters that "exist to be zero" stay zero while the graphics card's supply of floor air halves.

## Current state
- `DellAlienwareArea51/backend/app/engine.py`: `FANS` gives each bank a fixed installed flow (220, 140 and 120 CFM at full speed); `airflow()` solves pressure as `(net / 120)^2`.
- `layouts()` compares fan arrangements. There is no filter state.
- The README's "Not modelled" list names filter loading and fan impedance. DCI-181 draws the pressure and seams; DCI-100 covers claims as tests.

## Proposed design
- A `clog` factor per filter (share of that bank's flow lost, an estimate), applied in `bank_cfm`. Default 0.
- Scenario `clogged-bottom-filter` with the same loads as the default session: clean, 25% lost, 50% lost, then cleaned.
- At the peak step (60% fan): clean 132 + 84 + 72 = 288 CFM, 5.8 Pa, 4.7 K exhaust rise. Bottom half lost: 246 CFM, 4.2 Pa, 5.5 K, and floor air to the card falls from 84 to 42 CFM.
- A fourth phase: the fans speed up to recover the total. With the bottom at 50%, 288 CFM needs about 70% speed instead of 60%. The total recovers; the card's floor share does not (49 CFM against 84).
- Symptoms table: pressure lower, unfiltered intake still 0, exhaust fans still 0, noise up, card warmer.
- UI: the clogged filter is hatched and the bank's arrow thins; `#scenario=clogged-bottom-filter`.

## Implementation steps
1. Add the factor to `airflow` inputs and `_state` with a default of zero.
2. `scenarios` support: `?scenario=` on `GET /api/airflow`, `GET /api/scenarios`, 404 on unknown.
3. Script the steps and prose.
4. Reuse `airGlyphs.ts` arrows; add the hatch.

## Acceptance criteria
- Default trace byte-identical.
- `intakeCfm == exhaustCfm` and `unfilteredIntakeCfm == 0` on every scenario step.
- Pressure equals `(intake / 120)^2` on every step.
- The 50% step reports 42 CFM bottom and 5.5 K.
- At the raised speed the total is 288 within rounding and bottom flow is below the clean value.
- The cleaned step equals the default peak step.

## Sources to confirm
- Dell's owner's manual for any filter cleaning interval (the README says none was found).
- The flow lost per degree of clogging is an estimate; real loss follows the fan's pressure curve against filter resistance, which Dell does not publish.

## Risks
- A linear flow-loss factor is crude. Label it and show the ratios.
- The twin has no GPU temperature. Report floor airflow and do not convert it to degrees.
