# DCI-183 "Days to full" with an honest error bar in DellCloudIQ: capacity as drifted Brownian motion, the first-passage law, the slope you don't know as the biggest error, an order-by alert rule that runs out 2.7 % of the time where the plain days-to-full line runs out 48 %, and a change detector for a new workload

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** XL, **Deep reasoning** (~400k to 700k tokens)
- **Added:** 2026-12-10

## Summary

DellCloudIQ's architecture names capacity forecasting as one of the ML
engine's jobs, but the twin never forecasts anything. This item adds a
capacity forecast that is honest about its uncertainty and turns it into
the one decision an operator makes from it: **when to order**, given the
lead time L between ordering capacity and having it installed.

Three results carry the item:

1. **Used capacity as drifted Brownian motion.** Daily growth ΔX ~ N(μ, σ²)
   makes the time T to reach the remaining headroom d a first-passage time
   with the inverse Gaussian law, mean d/μ and variance dσ²/μ³.
2. **The slope you don't know is usually the biggest error.** With n days
   of history the drift estimate has standard error σ/√n. At μ = 0.5 TB/day,
   σ = 1.5 TB/√day and n = 90 that is 0.158 TB/day, **32 % of the slope**,
   while the noise of the path itself, at d = 200 TB, gives T a standard
   deviation of 60 days on a 400-day mean (15 %). The forecast must carry
   both.
3. **Order when P(full within L) reaches α**, using the predictive law
   (path noise and slope uncertainty together). In a seeded simulation with
   a 45-day lead time this rule at α = 0.05 runs out 2.7 % of the time and
   keeps a median 44 days of spare. The plain rule "order when days to full
   (d / μ̂) reaches L" runs out **48 %** of the time, because it orders at
   the median.

A one-sided CUSUM on the daily increments catches a step change in growth
(a new workload) and restarts the slope estimate; in a seeded case where
growth triples, it cuts the run-out rate from 76 % to 33 %.

## Model and math

**State.** x_t is used capacity (TB) on day t, C the usable capacity,
d_t = C − x_t the headroom. Increments are independent,
Δ_t = x_t − x_{t−1} ~ N(μ, σ²). (Deletes, snapshot expiry and data
reduction changes all live inside Δ; σ is their combined daily spread.)

**First passage with known μ, σ.** For Brownian motion with drift μ and
diffusion σ starting at 0, the first time it reaches level d > 0 satisfies,
for any real μ,

  P(T ≤ t) = Φ((μt − d)/(σ√t)) + exp(2μd/σ²) · Φ((−d − μt)/(σ√t)).

For μ > 0 this is the inverse Gaussian with mean d/μ and shape d²/σ², so
Var T = dσ²/μ³. For μ ≤ 0 the formula still holds and P(T < ∞) =
exp(2μd/σ²) < 1: a shrinking array may never fill. (The second term
overflows in floating point for large 2μd/σ²; compute it as
exp(2μd/σ² + log Φ(·)) with `log_ndtr`.)

**Slope uncertainty.** The drift estimate from a window of n increments is
μ̂ = (x_t − x_{t−n})/n, with Var μ̂ = σ²/n exactly (the increments are
i.i.d.); σ̂ is the sample standard deviation of the same increments. The
predictive probability integrates the first-passage law over the slope:

  P̃(T ≤ L) = ∫ P(T ≤ L | d_t, μ, σ̂) · N(μ; μ̂, σ̂²/n) dμ,

evaluated by 20-point Gauss–Hermite quadrature. (A flat prior on μ gives
this as the posterior for μ when σ is known; using σ̂ in place of σ is the
plug-in approximation, adequate for n ≥ 30. A Student-t over μ would be
the exact posterior with unknown σ and is a stated refinement.)

**Effect of the window, one day's numbers** (μ̂ = 0.5, σ = 1.5, L = 45):

| Headroom d | Naive days to full | P(full in 45 d), μ known | n = 365 | n = 90 | n = 30 |
|---|---|---|---|---|---|
| 20 TB | 40 | 0.685 | 0.676 | 0.655 | 0.622 |
| 35 TB | 70 | 0.138 | 0.152 | 0.187 | 0.244 |
| 50 TB | 100 | 0.0044 | 0.0067 | 0.016 | 0.048 |
| 75 TB | 150 | 0.0000 | 0.0000 | 0.0000 | 0.0006 |

The slope uncertainty matters exactly where the decision is made: at
50 TB of headroom it multiplies the 45-day risk by 3.7 (n = 90) and 11
(n = 30), and at 35 TB by 1.35 and 1.77.

**Decision rule.** Order on the first day P̃(T ≤ L) ≥ α. The order
arrives at t + L; the run-out event is T < t + L. With a calibrated
predictive law, α is close to the run-out rate, so α is a business
choice: what share of orders may arrive late.

## Worked check (scratch script, seed 181)

C = 500 TB, start 300 TB with a 90-day (or 30-day) history window,
μ = 0.5 TB/day, σ = 1.5 TB/√day, L = 45 days, 600 paths per row. "Spare"
is the time from the capacity arriving to the array filling.

| Rule | Window | P(run out) | Median spare days | Median order day |
|---|---|---|---|---|
| predictive α = 0.01 | 90 | 0.003 | 62 | 295 |
| predictive α = 0.05 | 90 | **0.027** | 44 | 310 |
| predictive α = 0.10 | 90 | 0.052 | 36 | 319 |
| predictive α = 0.25 | 90 | 0.198 | 21 | 333 |
| predictive α = 0.50 | 90 | 0.435 | 4 | 350 |
| days to full ≤ L | 90 | **0.482** | 1 | 352 |
| days to full ≤ 2L | 90 | 0.038 | 55 | 304 |
| predictive α = 0.05 | 30 | 0.002 | 73 | 276 |
| days to full ≤ L | 30 | 0.213 | 19 | 330 |

Two readings: the predictive rule's run-out rate tracks α (0.027 at 0.05,
0.052 at 0.10), which is what calibration means; and a short window does
not make the rule riskier, it makes it *earlier* (73 against 44 days of
spare), because the wider slope uncertainty is in the law. The common
"double the lead time" habit lands near α = 0.05 here by luck of these
numbers, not by design.

**Growth step.** Growth jumps from 0.5 to 1.5 TB/day on day 200 (about
100 TB of headroom left, so the array fills about 67 days later); 400 paths:

| Rule | P(run out) | Median order day |
|---|---|---|
| days to full ≤ L, rolling 90 | 0.978 | 240 |
| predictive α = 0.05, rolling 90 | 0.755 | 229 |
| predictive α = 0.05 + CUSUM restart | **0.328** | 217 |

CUSUM: S_t = max(0, S_{t−1} + (Δ_t − μ̂₀)/σ̂ − k), k = 0.333 (half the
jump in σ units), alarm at h = 5; on alarm the window restarts from the
last 19 days. Siegmund's approximation gives an expected detection delay
near (h + 1.166)/(δ/σ − k) ≈ 18.5 days for δ = 1 TB/day. The remaining
33 % is the honest limit: a workload that triples growth with 67 days of
headroom and a 45-day lead time leaves about three weeks to notice.

## Data model

```python
@dataclass(frozen=True)
class CapacitySeries:
    system_id: str; capacity_tb: float
    used_tb: tuple[float, ...]        # one point a day, oldest first
@dataclass(frozen=True)
class Forecast:
    mu_hat: float; sigma_hat: float; window_days: int
    days_to_full_median: float        # predictive median of T
    days_to_full_p10: float; days_to_full_p90: float
    p_full_within_lead: float
    order_now: bool; regime_change_day: int | None
```

## Algorithm

1. Increments over the active window (default 90 days, restarted by the
   CUSUM alarm, never shorter than 15).
2. μ̂, σ̂; predictive CDF by quadrature over μ of the first-passage law.
3. Median and 10th / 90th percentiles of T by bisection on the predictive
   CDF (with an "≥ horizon" flag when P(T < horizon) < the quantile).
4. `order_now = P(T ≤ L) ≥ α`.
5. CUSUM on standardized increments, one-sided upward (and optionally
   downward to catch a big cleanup).

## Current state

On `add-ai-factory-twins` (head `5a22ed8`):

- `DellCloudIQ/backend/app/engine.py`: a nine-phase telemetry-to-insight
  trace (`idle → collect → transmit → ingest → analyze → detect → surface →
  assist → notify`); the `analyze` step's text says the ML engine "scores,
  detects, forecasts" and names capacity forecasting, but no forecast is
  computed. Health Score is the hero counter. `scenarios.py` exists.
- No time series, no forecast, no randomness. No catalog item, repo
  improvement list or future-enhancement note covers capacity
  forecasting ("time to full", "capacity forecast" match nothing).

## Proposed design

- `DellCloudIQ/spec_capacity.md`: the derivations above, including the
  first-passage formula for any sign of μ, the Var μ̂ = σ²/n step, the
  quadrature, and the CUSUM delay approximation with its source.
- `tools/cloudiq_capacity_tables.py`: an independent script (no imports
  from the app) that recomputes every table in this spec.
- `DellCloudIQ/backend/app/capacity.py` (pure, seeded): `fp_cdf`,
  `predictive_cdf`, `forecast(series, lead_days, alpha)`, `cusum(...)`,
  `simulate_policy(...)`.
- A `capacity-forecast` scenario: one seeded 400-day series, a fan chart
  of the predictive 10–50–90 band for days to full, the α slider and the
  lead-time input, and the order day marked; a second scenario with the
  growth step showing the CUSUM alarm.
- Copy: every rate is illustrative, and this is the twin's model of the
  trade, not a description of how Dell AIOps computes its forecast.

## Implementation steps

1. Write `spec_capacity.md` with the derivations; check the first-passage
   formula against a 200,000-path Euler simulation for μ ∈ {−0.2, 0, 0.5}
   (agreement within 0.005).
2. Write the independent tables script; pin the one-day table to four
   places and the policy tables to three with seed 181.
3. `capacity.py` with tests: the IG mean and variance; predictive CDF
   reduces to the known-μ law as n → ∞; monotone in d and L; α-calibration
   (run-out within ±0.02 of α for α ∈ {0.05, 0.10} at n = 90); CUSUM delay
   within 20 % of the approximation.
4. Scenarios, panel, README section; Health Score untouched.

## Acceptance criteria

- The default trace and golden digest are unchanged.
- Both tables in this spec are reproduced by the app and by the
  independent script.
- The plain days-to-full rule is shown beside the predictive rule, with
  its run-out rate.
- The panel labels μ, σ, C and L as illustrative.

## Effort estimate with reasoning

XL, deep reasoning. The math is standard but has three places that need
care and proof: the first-passage formula's numerics and its μ ≤ 0 case,
the predictive integral and what it assumes about σ, and the CUSUM
restart's effect on calibration (a restarted window is short, so the rule
becomes earlier, which must be shown not to break the α reading).
Verification needs an independent recomputation and simulations.

## Risks

- **Real growth is not i.i.d.:** weekly cycles and month-end jobs make
  increments correlated; a daily AR(1) or weekly differencing is the
  extension, and the spec should state the effect on Var μ̂ (it grows by
  about (1 + ρ)/(1 − ρ)).
- **Data reduction changes** (a new workload that dedupes poorly) look like
  a growth step and are caught by the same detector, but the cause differs;
  the copy should not claim to know which.
- **Thin-provisioned pools** can fill from writes to existing volumes with
  no visible allocation; the model is of used capacity only.

## Status history

- 2026-12-10: Proposed (08:00 ET slot). All tables from a seeded scratch
  script (seed 181, Gauss–Hermite 20 points); CloudIQ engine read on
  `add-ai-factory-twins`; every rate is an estimate.
- 2026-12-10: Approved. John wrote "Approve all" in the channel at 03:25
  UTC on 2026-12-11, covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
