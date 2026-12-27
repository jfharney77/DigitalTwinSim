# TI-049 DellCloudIQ: a three-sigma baseline over a fleet flags thousands of healthy samples a day
- **Category:** Intelligence
- **Priority:** P2
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
The trace detects one anomaly against a learned baseline and it is real. An operator's problem is
the other alarms. Show how threshold, persistence and fleet size set false alarms and delay.

## Current state
- `DellCloudIQ/backend/app/engine.py`: the `analyze` and `detect` steps compare live performance with
  learned baselines; one risk crosses and the Health Score drops.
- `scenarios.py` uses a 300 s interval. `capacity.py` (DCI-183) covers time to full, not anomaly
  flags. No band, threshold or false alarm is computed anywhere read.

## Proposed design
Page `#alarms`, `GET /api/alarms?systems=&metrics=&sigma=&persist=`.
Exact arithmetic for independent Gaussian samples (stated as the optimistic case):
500 systems x 10 metrics x 288 samples a day = 1,440,000. Two-sided 3 sigma flags 0.27%, about
3,900 a day. Requiring 3 in a row cuts this to about 0.03 a day and adds 10 minutes of delay.
Add correlation between successive samples (AR(1), coefficient rho): computed by a small Markov or
numerical integration, so persistence buys less as rho rises. Add a daily cycle option: a flat
baseline on a seasonal load flags every afternoon.
Show flags per day, delay to catch a 2 sigma shift and a 5 sigma spike, and one drawn series with
its band.

Default pipeline trace unchanged; the detect step links to the page.

## Implementation steps
1. `alarms.py` (pure, deterministic; no sampling, or a fixed seeded sequence committed as data).
2. Endpoint, panel with series drawing, five-level captions.
3. Independent check script with a seeded Monte Carlo in `tools/`.
4. A clear note that Dell does not publish its detector and this is a textbook one.

## Acceptance criteria
- At rho = 0 the flag count equals samples x tail probability^persist within rounding of runs.
- Flags fall as sigma rises; delay to detect rises with persistence.
- At equal settings, rho = 0.8 gives more persisted flags than rho = 0.
- Fleet size scales flags linearly.
- `/api/pipeline` is byte-identical.

## Sources to confirm
- What Dell says about its anomaly detection (seasonality, persistence): read the Dell AIOps pages
  the twin cites and quote only that.
- Systems, metrics, rho and shift sizes are estimates entered by the reader.

## Risks
- Readers may think Dell's product raises thousands of alarms. The heading must say "a plain
  threshold would".
- Real metrics are heavy-tailed, which makes the count worse; say so.
