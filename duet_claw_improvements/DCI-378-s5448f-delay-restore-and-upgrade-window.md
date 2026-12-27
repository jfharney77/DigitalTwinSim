# DCI-378 Choose the delay-restore and the hour for DellPowerSwitchS5448F's leaf upgrade: too short a timer lets traffic onto a leaf whose tables are not ready (Dell's 90 s default leaves about a 9 % chance of a blackhole, about 2.9 s expected), too long a timer keeps the rack on one leaf's 2.4 Tb/s, and the best timer is the one where those two costs balance: about 127 s at a 3 PM peak, longer the quieter the hour, while upgrading at 4 AM instead of 3 PM cuts the expected cost about 20,000-fold (estimates, Deep reasoning)

- **Category:** Intelligence (**Deep reasoning**)
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** XL, **Deep reasoning** (~400k to 700k tokens)
- **Added:** 2026-12-16

## Summary

The S5448F twin traces a VLT pair through an upgrade of leaf B: reload
(300 s, illustrative), rejoin, the 90 s delay-restore that holds leaf B's
server ports down, and every bond whole again. The hero counter
`bonds_down` stays 0 and capacity halves while one leaf is out, "the
honest cost". The twin treats the 90 s as a given (Dell's OS10 default)
and the hour as irrelevant.

Both are decisions, and they trade against each other. Bring the ports
up before the rejoined leaf has learned the MAC, ARP and route state it
needs and the half of the traffic that hashes to it is dropped until it
has (a blackhole, which costs TCP timeouts, not just delay). Hold the
ports down longer and the rack keeps running on one leaf's uplinks,
where any demand above 2.4 Tb/s waits. This item models both costs,
derives the optimal delay-restore in closed form, and turns the result
into a window planner: for a daily demand curve, which hour and which
timer minimise the expected cost of the upgrade.

## The model

Notation (twin constants in **bold** are already in `engine.py`):

- Per-leaf uplink capacity `U = 6 × 400 Gb/s = 2.4 Tb/s`
  (**`UPLINK_PORTS` − `INTERCONNECT_PORTS`**, **`UPLINK_PORT_GBPS`**).
- Reload time `T_r` = **`RELOAD_SECONDS`** = 300 s; delay-restore `d`
  (default **`DELAY_RESTORE_SECONDS`** = 90 s).
- Rack north-south demand at hour `h`: mean `D̄(h)`; the one-second rate
  `R` is lognormal with mean `D̄(h)` and coefficient of variation `c`.
- Table-readiness time after rejoin `T_s`: lognormal, median `m_s`,
  log-sd `σ_s` (MAC/ARP sync over the interconnect, route install,
  hardware table programming).
- Blackhole weight `κ`: one byte dropped into a blackhole costs κ bytes
  of delay (TCP's minimum retransmission timeout is 200 ms to 1 s,
  against sub-millisecond queueing, so κ ≫ 1).

**Congestion while one leaf carries the rack.** The excess rate is
`E(h) = E[(R − U)⁺]`. For a lognormal with parameters μ, s
(s² = ln(1 + c²), μ = ln D̄ − s²/2) it has the closed form

    E = D̄ Φ(d₁) − U Φ(d₂),  d₁ = (μ + s² − ln U)/s,  d₂ = d₁ − s.

Deferred bits over the single-leaf interval: `E(h) (T_r + d)`.

**Blackhole after the ports come up.** If `T_s > d`, half the rack's
traffic (the half the bonds hash to leaf B) is dropped for `T_s − d`
seconds. Expected dropped bits: `½ D̄(h) E[(T_s − d)⁺]`, where for the
lognormal

    E[(T_s − d)⁺] = e^{μ_s + σ_s²/2} Φ(b₁) − d Φ(b₂),
    b₁ = (μ_s + σ_s² − ln d)/σ_s,  b₂ = b₁ − σ_s.

**Cost and the optimal timer.**

    C(h, d) = E(h)(T_r + d) + κ · ½ D̄(h) · E[(T_s − d)⁺]

Since `d/dd E[(T_s − d)⁺] = −P(T_s > d)`, the first-order condition is

    P(T_s > d*) = 2 E(h) / (κ D̄(h)),

so the optimal delay-restore is the upper quantile of the readiness time
at level `2E/(κD̄)`: `d* = F_s⁻¹(1 − 2E/(κD̄))`. C is convex in d (the
second derivative is `κ ½ D̄ f_s(d) ≥ 0`), so d* is the unique minimum.
Two readings fall straight out:

1. When the remaining leaf has headroom (`E ≈ 0`, quiet hours), d* runs
   to the far tail: wait as long as the operator tolerates, it costs
   nothing.
2. At busy hours d* is shorter, but never below the quantile set by
   `2E/(κD̄)`; Dell's fixed 90 s is right only where that quantile lands
   at 90 s.

**Choosing the hour.** With `d*(h)` in hand the planner minimises
`C(h, d*(h))` over the allowed hours, and the second leaf (A) is
scheduled by the same rule after B is restored and a soak period has
passed.

## Results (scratch prototype, every constant an estimate)

Constants: `D̄(h) = 2.0 + 1.2 cos(2π(h − 15)/24)` Tb/s (peak 3.2 at
15:00, trough 0.8 at 03:00), `c = 0.30`, `m_s = 40 s`, `σ_s = 0.6`,
`κ = 20`, `T_r = 300 s`, sweep of d from 5 to 600 s.

- Dell's default: `P(T_s > 90 s) = 8.8 %`, expected blackhole
  `E[(T_s − 90)⁺] = 2.9 s`.
- 15:00 (D̄ = 3.20 Tb/s): excess 870 Gb/s on one leaf. d* = **127 s**,
  where `P(T_s > d*) = 2.7 %` matches the target 2E/(κD̄) = 2.72 %.
  Cost at d = 90: 339 Tb deferred + 4.6 Tb blackholed (total 432
  weighted); at d* : 371 + 1.6 (total 403), **7 % lower**.
- 10:00 (D̄ = 2.31): excess 232 Gb/s, d* = **161 s**, cost 157 → 117
  (26 % lower).
- 04:00 (D̄ = 0.84): excess ≈ 0, d* reaches the sweep's 600 s bound;
  cost 0.02 against 24.3 at the default 90 s (the blackhole is the
  whole cost when nothing congests).
- Over the day: best cost 0.02 at 02:00 to 04:00, 19 at 08:00 and 22:00,
  388 at 14:00 to 16:00. **Upgrading at 04:00 instead of 15:00 costs
  about 20,000 times less**, and the timer choice matters most at the
  quiet hours where the operator would otherwise accept 90 s out of
  habit.

## Data model

```python
class DemandCurve(CamelModel):      # hourly mean north-south demand
    hours: list[float]              # 24 values, Tb/s, labelled estimate
    cv: float                       # one-second variability
class Readiness(CamelModel):        # table-readiness after rejoin
    median_s: float
    log_sd: float
    source: str                     # "estimate" until measured
class UpgradePlan(CamelModel):
    hour: int
    delay_restore_s: float          # d*
    p_blackhole: float              # P(T_s > d*)
    deferred_tb: float
    blackholed_tb: float
    weighted_cost: float
    default_cost: float             # same hour at 90 s
```

## Algorithm

1. `excess_rate(mean, cap, cv)`: closed form above (no sampling).
2. `blackhole_seconds(d, readiness)`: closed form above.
3. `optimal_delay(hour)`: solve the quantile condition directly with
   the lognormal inverse; clamp to `[d_min, d_max]` (operator bounds);
   cross-check with a golden-section search on C (convexity holds).
4. `plan(curve, readiness, kappa, allowed_hours)`: evaluate every
   allowed hour, return the minimum and the full table for the panel.
5. Leaf A: same call with the soak time added and the hour after B's
   restore excluded.

Everything is pure and deterministic; the trace is unchanged and the
planner is an additive `/api/plan`.

## Current state (`add-ai-factory-twins` at `5f368ec`)

- `DellPowerSwitchS5448F/backend/app/engine.py`: `SERVER_PORTS` 48,
  `UPLINK_PORTS` 8 at 400 Gb/s, `INTERCONNECT_PORTS` 2,
  `DELAY_RESTORE_SECONDS` 90, `HEARTBEAT_SECONDS` 30,
  `RELOAD_SECONDS` 300; `uplink_gbps()`, `capacity_percent()`; the
  trace halves capacity during the reload and the delay-restore.
- No model of table readiness, demand, or time of day.
- Related: DCI-161 draws this upgrade (member pips, the 90 s clock) and
  does not choose the timer or the hour; DCI-038 and DCI-139 model
  congestion in PhysicsFabric, not a VLT pair.

## Proposed design

1. `backend/app/plan.py` with the four functions above and a
   `CONSTANTS` table (demand curve, cv, readiness, κ), each marked
   estimated with its reason.
2. `/api/plan?kappa=&median=&logsd=` returning `UpgradePlan` rows for
   24 hours.
3. A "When to upgrade" panel on the use-case page: a 24-hour bar of
   weighted cost, the chosen hour, d* beside Dell's 90 s, and the two
   cost parts for the selected hour.

## Implementation steps

1. Source what OS10 documents about VLT MAC/ARP sync and delay-restore
   (Dell's OS10 guide is already cited for the 90 s) and any published
   convergence times; if none, keep `Readiness` as an estimate with a
   slider.
2. Write `plan.py` with tests pinning, for the constants above:
   P(T_s > 90) = 0.088, E[(T_s − 90)⁺] = 2.89 s, d* = 127 s at 15:00
   and 161 s at 10:00, the quantile identity at d*, and convexity
   (C(d* ± 10) > C(d*)).
3. Golden test: `simulate()` unchanged.
4. Panel and one tour beat on the `rejoin` step.

## Acceptance criteria

- The closed forms match a Monte Carlo check (10⁵ draws, fixed seed,
  in tests only) within 1 %.
- d* satisfies `P(T_s > d*) = 2E/(κD̄)` to 10⁻⁴ wherever it is not
  clamped.
- At an hour with `E = 0` the planner returns `d_max` and says why.
- Every constant that is not Dell's carries "estimate" in the UI.

## Effort estimate

XL, Deep reasoning (~400k to 700k tokens). The code is small; the work
is getting the model right and defensible: the lognormal closed forms
and their derivative, the convexity argument, the choice and sourcing
of κ and the readiness distribution, the Monte Carlo cross-checks, and
copy at five reading levels that explains a quantile condition plainly.

## Risks

- Readiness time is the crux and no public Dell figure exists; the
  result is shown as a function of it, with the default marked.
- Real hashing is per flow, so the blackholed share varies around ½;
  the model uses the mean and says so.
- Congestion is not loss: deferred bits under TCP become longer
  transfers, which κ prices crudely. A sensitivity strip over κ = 5 to
  100 shows how d* moves.

## Status history

- 2026-12-16: Proposed (catalog run, 20:00 ET slot, started from the
  channel). Constants read from `engine.py` on `5f368ec`; every result
  from a scratch prototype of the closed forms above.
- 2026-12-27: Approved by John ("Yes, update the catalog", 11:29 UTC, in answer
  to a question about approving DCI-351 to DCI-406).
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
