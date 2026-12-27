# DCI-004 Predictive fan and PSU failure in iDRAC

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented
- **Effort:** L
- **Added:** 2026-12-04

## Summary

Add a third iDRAC scenario, `predictive-failure`, in which a fan bearing and a
PSU wear slowly over weeks of telemetry. iDRAC's trend analysis flags each part
days before it would fail, a replacement is scheduled, and the hard failure
never happens. Beside it, the same wear without prediction ends in the outage
the R760 thermal twin already shows.

## Motivation

The repo teaches the BMC booting itself (`bring-up`) and protecting its firmware
(`firmware-update-rollback`), but not its day job: watching hardware and
warning before it breaks. Hard failures are already modelled in
`DellPowerEdgeR760Thermal` (`kill-fan`, `kill-psu`); what is missing is the slow
drift that precedes them and the intelligence that catches it. This is the
lesson behind iDRAC telemetry streaming and CloudIQ's health scores.

## Current state

- `DellIDRAC/backend/app/scenarios.py`: two scenarios, `bring-up` and
  `firmware-update-rollback`; `engine.py` exposes `simulate_scenario(name)`.
- `DellIDRAC/backend/app/engine.py` mentions that iDRAC owns fan control and
  telemetry streaming once main power is up, but never runs a powered host.
- `DellPowerEdgeR760Thermal/backend/app/engine.py`: fan airflow and fan watts
  (`alive_fans`, cubic fan power), PSU efficiency curve, events `kill-fan`,
  `restore-fan`, `kill-psu`. No gradual degradation.
- `DellCloudIQ/` turns telemetry into insights; its pipeline is a natural
  downstream reference.
- `compose/` shows how one twin's trace becomes another's scenario.

## Proposed design

- **Time base:** one state per day over 60 days, with a few intra-day states
  around alerts.
- **Wear models (pure, seeded):**
  - Fan bearing: RPM needed for target airflow rises and current draw rises
    slowly, then knees upward near end of life (a Weibull-shaped hazard).
  - PSU: efficiency drifts down a fraction of a percent, output ripple and
    internal temperature creep up.
  - Seeded noise on every sensor so the signal must be found, not read off.
- **Detector:** a rolling linear trend plus a threshold on the projected
  crossing date (days to limit). Keep it simple and explainable; show the
  fitted line on the chart.
- **Actions:** warning in the System Event Log, alert out through the
  telemetry stream, a service window scheduled, part swapped before the
  projected failure.
- **Counterfactual:** the same seed with prediction off reaches the hard
  failure; reuse R760Thermal's fan-loss physics through `compose` or by calling
  its pure functions.
- **Invariants:** the predictive branch never reaches the hard-failure state;
  every alert precedes the projected failure date; with noise off, the detector
  reports the exact crossing day; determinism per seed.

## Implementation steps

1. Write the wear and noise models as pure functions in `DellIDRAC/backend/app/`
   (or a shared `twinkit` helper if R760Thermal will reuse them).
2. Add the scenario to `scenarios.py` with sources for iDRAC predictive
   analytics and telemetry streaming from Dell's documentation.
3. Engine states, SEL entries, tests with `twinkit.testing`.
4. Frontend: a sensor chart with the trend line and projected crossing, and the
   counterfactual beside it.
5. Leveling copy and a tour.

## Acceptance criteria

- `simulate_scenario("predictive-failure")` returns a deterministic trace.
- Invariants above pass, plus the shared trace invariants.
- A test sweeps seeds and shows the detector catches at least 95% of failures
  with a lead time of at least 3 days, and false alarms stay under 5%.
- Every claim about what iDRAC does is cited to a Dell document.

## Effort estimate with reasoning

L (1 to 2 days). Two small wear models, a simple detector, one scenario in an
existing twin with an established pattern, and a chart. The seed sweep test and
sourcing take most of the second day.

## Risks

- Overclaiming: iDRAC's real predictive features differ by licence tier and
  generation. Cite exactly what Dell documents and label the detector as the
  twin's own illustration.
- Scope creep into a full ML model. Keep the detector a trend line.

## Status history

- 2026-12-04: Proposed.
- 2026-12-06 00:00 ET check: **Implemented** in John's `8a5be8a` on `add-ai-factory-twins` ("Implement the DCI catalog (DCI-001 to DCI-055)"). Code confirmed at `DellIDRAC/backend/app/prognostics.py`, `MODEL.md`. The commit's record (`duet_claw_improvements/IMPLEMENTATION_2026-12-05.md`) says: Built. Differs from this spec or still missing: Detector is illustrative; a real meter could not resolve the drift it detects. No tour for the scenario.
