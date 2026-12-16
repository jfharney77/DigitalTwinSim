# TI-014 DellProMaxMicro: for rendering alone the 280 W adapter buys a few seconds in ten minutes; it earns its price when the ports are loaded

- **Category:** Intelligence
- **Priority:** P1
- **Status:** Proposed
- **Effort:** S
- **Added:** 2026-12-12

## Summary
The twin shows 35.5 W "given back" on the 180 W what-if, which looks serious. It lasts the 28-second burst. Converted into render time it is small, while the 11 W the card loses with ports loaded lasts the whole job. Put both in seconds, the unit a buyer cares about.

## Current state
- `DellProMaxMicro/backend/app/engine.py` serves six scenarios through `GET /api/render`; steps carry watts and `duration_seconds`.
- Computed: on 280 W the burst runs the processor at 111.5 W (heat-limited); on 180 W at 76.0 W for 28 s; sustained is 65 + 70 W on both. In `ports-loaded` the card gets 59 W instead of 70 for the 572 s sustained step.
- There is `cpu_given_back_wh_total` but no work or time figure.

## Proposed design
- Pure `time_cost(trace, baseline, exponent)`: work rate per chip proportional to `(watts / reference) ** exponent`; extra seconds = work shortfall / baseline rate. Report a range, exponent 1/3 (voltage and frequency scaling) to 1 (upper bound).
- Expected results: `render-180` against `render-280`: about 4 to 15 s of processor time in a 600 s render (under 3%). `ports-loaded`: about 30 to 90 s of card time.
- Say which chip the job depends on: a GPU render loses nothing in `cpu-first` on 180 W; a processor render loses the burst difference. `gpu-first` moves it.
- Panel "What the bigger adapter buys" beside the scenario picker: extra seconds per scenario, with the range.
- API: `GET /api/value`. Traces unchanged.

## Implementation steps
1. `time_cost` with the exponent range as estimated constants.
2. Endpoint and model; only scenarios with the same workload are compared (`ports-loaded` against a 280 W run with the same port load, added as an internal baseline).
3. Panel with range bars.
4. One sentence in the `two-chips-one-brick` material after checking the tour test.

## Acceptance criteria
- A scenario compared with itself costs 0 s.
- At exponent 1 the `render-180` cost is (111.49 - 76) / 65 x 28 = 15.3 s.
- Cost rises with the exponent and is never negative.
- The 280 W run with 27 W of ports shows no card reduction, or the test names why.
- Every figure in the panel is labelled estimate.

## Sources to confirm
- Performance against power for the Core Ultra 5 235 and the RTX PRO 4000 SFF; measured curves would replace the exponent range.
- Whether Dell sells the 180 W adapter with these cards (the twin already labels it a what-if).

## Risks
- Real firmware may share power differently, the twin's three rules being its own. The conclusion holds only for rules that leave sustained loads alone.
- Sustained workloads heavier than PL1 plus 70 W are not in the model.
