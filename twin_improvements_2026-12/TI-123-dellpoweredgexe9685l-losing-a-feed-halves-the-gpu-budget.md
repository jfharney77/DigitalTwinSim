# TI-123 DellPowerEdgeXE9685L: in 3+3 a lost feed leaves 9,000 W for a 12,980 W server, which caps each GPU near 500 W
- **Category:** Scenario
- **Priority:** P2
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
The twin pins that full load fits five 3,000 W supplies and not three, matching
"3+3 (may throttle)". It does not say how far. If only the GPUs give way, the
4,980 W of other load leaves 4,020 W for eight GPUs, about 502 W each, half of
their 1,000 W. The liquid share then drops to about 57%. For twelve servers on two
feeds, this decides whether a feed loss is a slowdown or half the rack's compute.

## Current state
- `DellPowerEdgeXE9685L/backend/app/engine.py`: `_LOADS` by region (step 7 totals
  12,980 W), `heat_ledger()`; no supply capacity in the engine and no scenario.
- `tests` compare full load with 5 and 3 supplies.
- `sweep.py` (DCI-209) walks GPU load for the liquid share; it has no supply limit.

## Proposed design
- Constants `PSU_W = 3000`, `PSU_COUNT = 6`; pure `gpu_cap_watts(live, load)`.
- Scenario `feed-lost`: `load -> feed-lost -> capped -> feed-restored`, with a mode
  control 5+1 or 3+3. In 5+1 (feeds three and three) show that losing a feed also
  leaves three supplies.
- Rack line: 12 servers, 108 kW capped against 156 kW.
- Map: three supplies dark, GPU tiles show their cap.
- `GET /api/poweron?scenario=feed-lost`, `/api/scenarios`; default unchanged.

## Implementation steps
1. Read Dell's technical guide or manual for what 3+3 does on a feed loss (power
   brake to a fixed level, or a managed cap) and replace the proportional cap if
   it says otherwise.
2. Scenario and digests, UI, tests, smoke entry.

## Acceptance criteria
- Capped draw <= 9,000 W; GPU cap 502 W; liquid + air == draw on every step.
- Liquid share in `capped` computed by `heat_ledger`, about 56.9%.
- Default trace and `/api/sweep` digests unchanged.
- The cap is labelled as the twin's arithmetic unless Dell states one.

## Sources to confirm
3,000 W, six, and the 5+1 / 3+3 modes come second-hand (reseller datasheet). Every
region wattage is illustrative, so the 502 W is too. No performance figure for a
capped GPU is to be quoted.

## Risks
Real power-brake behaviour drops GPUs much lower than an even cap. Present the
even cap as the best case, "no more than 502 W".
