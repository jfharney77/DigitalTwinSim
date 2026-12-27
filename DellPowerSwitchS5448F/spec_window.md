# The delay-restore and the hour for the leaf upgrade (DCI-378)

The model behind `backend/app/plan.py` and `GET /api/plan`: the inputs, the
derivation with proofs, the worked tables, and where they differ from the
catalog spec. Every number here is pinned in `backend/tests/test_plan.py` and
recomputed by `tools/vlt_window_tables.py`, which shares no code with the
backend: it integrates survival functions where the backend uses closed forms,
and searches the cost where the backend solves the first-order condition.

Units: demand in Tb/s, time in seconds, traffic in terabits (Tb). "Cost" is
terabits that waited plus κ times the terabits dropped.

## What is Dell's, the engine's, and an estimate

Read on 2026-12-18, Dell's SmartFabric OS10 VLT reference architecture article
(https://www.dell.com/en-us/infohub/articles/dell-emc-smartfabric-os10-virtual-link-trunking-reference-architecture-guide-1):

- "The delay-restore timer command has a default value of 90 seconds. After a
  VLTi flap or node reboot, the VLT port-channel is held in a down state in
  the secondary VLT node until the delay-restore time has passed. This
  function allows the MAC and ARP address table synchronization to complete
  between the nodes and the control protocols to converge."
- "In a highly scaled setup, it is recommended that the timer is increased."
  Its own example sets `delay-restore 150`.
- With IGMP snooping on the peers, "ensure the value of the delay-restore
  command is not less than the query interval". That is a floor the model
  does not apply.
- The page gives no permitted range for the timer and no figure for how long
  synchronisation takes. Dell's command reference returned 403 and was not
  worked around, so the range is not stated anywhere in the twin. (A search
  result summarised older Dell manuals as allowing 1 to 1,200 s; that was not
  read and is not used.)

| Input | Value | Basis |
|---|---|---|
| One leaf's spine uplinks, U | 2.4 Tb/s | engine: 6 × 400 GbE (the 6 + 2 split is the twin's) |
| Default timer | 90 s | Dell, read today |
| Half-capacity time besides the timer, T | 335 s | engine: read from the trace (300 s reload + 30 s to re-form the pair + 5 s for the bonds), all illustrative there |
| Mean demand by hour, D(h) | 2.0 + 1.2 cos(2π(h − 15)/24) Tb/s | estimate |
| One-second spread of demand, c | 0.30, lognormal | estimate |
| Readiness time T_s | lognormal, median 40 s, log-sd 0.6 (mean 47.9 s) | estimate; the crux |
| Weight on a dropped bit, κ | 20 | estimate |
| Timer bounds | 5 to 600 s | estimate (an operator's choice) |
| Soak before leaf A | 1 h | estimate |

## The model

While leaf B is out, the rack's north-south traffic has leaf A's uplinks only.
Let R be the one-second demand, lognormal with mean D and coefficient of
variation c: s² = ln(1 + c²), μ = ln D − s²/2.

**Lemma 1 (excess over a cap).** E[(R − a)⁺] = D Φ(d₁) − a Φ(d₁ − s) with
d₁ = (μ + s² − ln a)/s.

Proof. E[(R − a)⁺] = E[R; R > a] − a P(R > a). P(R > a) = Φ((μ − ln a)/s) =
Φ(d₁ − s). For the first term, e^x times the N(μ, s²) density is e^{μ + s²/2}
times the N(μ + s², s²) density, so E[R; R > a] = D · P(N(μ + s², s²) > ln a)
= D Φ(d₁). ∎

**What the upgrade is charged.** With both leaves up the rack already has a
cap, 2U = 4.8 Tb/s, and at a busy hour demand sometimes exceeds it. The
upgrade did not cause that, so the rate charged to it is

E(h) = E[(R − U)⁺] − E[(R − 2U)⁺] ≥ 0.

At 15:00 that is 869.9 − 43.6 = 826.3 Gb/s. Traffic that waited because of the
upgrade: E · (T + d).

**The drop.** Let T_s be the time from rejoin until leaf B's tables are ready,
lognormal with median m and log-sd σ. If the ports open at d < T_s, the half
of the traffic the bonds hash to leaf B is dropped for T_s − d. Expected
dropped traffic: ½ D · E[(T_s − d)⁺], where by Lemma 1 with (ln m, σ)

E[(T_s − d)⁺] = m e^{σ²/2} Φ(b₁) − d Φ(b₁ − σ), b₁ = (ln m + σ² − ln d)/σ.

**Cost.** C(d) = E (T + d) + κ · ½ D · E[(T_s − d)⁺].

**Lemma 2 (the best timer).** C is convex on d > 0, and its minimum over all
d is where P(T_s > d*) = 2E/(κD), that is d* = m · exp(σ · z) with z the upper
2E/(κD) point of the standard normal.

Proof. E[(T_s − d)⁺] = ∫_d^∞ P(T_s > t) dt, so its derivative in d is
−P(T_s > d). Then C′(d) = E − κ ½ D P(T_s > d), which is increasing because
the survival function is decreasing: C″(d) = κ ½ D f_s(d) > 0. C′ = 0 gives the
condition. If 2E/(κD) ≥ 1, C′ > 0 everywhere and the minimum is at d = 0. ∎

**Lemma 3 (bounds).** With the timer confined to [d_min, d_max], the best
timer is d* moved to the nearer bound. This is convexity: a convex function
restricted to an interval is minimised at the projection of its free minimum.

Four readings follow.

1. d* is proportional to the median readiness time and depends on κ, D and E
   only through one number, the tail level 2E/(κD). Halving the median halves
   the timer (64 s, 129 s, 257 s at the peak for medians of 20, 40, 80 s).
2. Since E < D, the level is below 2/κ. For κ = 20 the timer never falls
   below the 90th percentile of readiness (86 s here), at any demand.
3. At a quiet hour E is tiny, the level is tiny, and d* runs out to quantiles
   of the readiness time (one in a million at 03:00) that no estimate of it
   supports. The ceiling is what stops it, and the planner says so. The
   ceiling also stands for a cost the model leaves out: while leaf B is held
   down, a fault on leaf A takes the rack off the network.
4. Dell's 90 s is the balance point only where 2E/(κD) = P(T_s > 90) = 8.83%.
   At the 15:00 peak that needs κ = 5.85, and a smaller κ at every other
   hour. Equally, at κ = 20 it needs a median readiness of 28 s at the peak.
   Under these estimates 90 s is shorter than the best timer at every hour.

## Dell's default, priced

P(T_s > 90 s) = 8.83% and E[(T_s − 90)⁺] = 2.887 s (both implementations; a
stratified Monte Carlo of 100,000 draws agrees within 1%).

## The table

`python3 tools/vlt_window_tables.py` prints all 24 hours. Selected rows:

| Hour | Demand | Charged excess | Best timer | P(not ready) | Waited | Dropped | Cost | Cost at 90 s |
|---|---|---|---|---|---|---|---|---|
| 03:00 | 0.80 Tb/s | 0.009 Gb/s | 600 s (ceiling; balance 685 s) | 0.0003% | 0.008 Tb | 0.0001 Tb | **0.0103** | 23.10 |
| 04:00 | 0.84 | 0.018 | 600 s (ceiling; balance 631 s) | 0.0003% | 0.017 | 0.0001 | 0.0191 | 24.29 |
| 08:00 | 1.69 | 33.2 | 225.7 s | 0.20% | 18.6 | 0.078 | 20.16 | 62.87 |
| 10:00 | 2.31 | 230.4 | **161.6 s** | 1.00% | 114.4 | 0.464 | 123.72 | 164.64 |
| 15:00 | 3.20 | 826.3 | **128.6 s** | 2.58% | 383.1 | 1.518 | **413.40** | 443.57 |

- The best hour is 03:00. Hours 02:00 to 04:00 are held at the ceiling.
- At the peak the worked-out timer is 6.8% cheaper than 90 s; at 10:00, 25%;
  at 03:00, over 99.9% (at a quiet hour the drop is the whole cost of 90 s).
- With 90 s at both hours, 15:00 costs 19.2 times what 03:00 does. With each
  hour's own timer the ratio is about 40,100. The second figure divides by a
  cost that depends on a 3.9-sigma demand excursion and a one-in-300,000
  readiness time, so it means "very large" and no more. The first is robust.

Sensitivity at the peak (the best hour stays 03:00 for every κ):

| κ | 5 | 10 | 20 | 50 | 100 |
|---|---|---|---|---|---|
| Best timer | 85.3 s | 106.3 s | 128.6 s | 160.4 s | 186.4 s |

## The second leaf

Leaf A is priced by the same function (the pair is symmetric). It may start no
sooner than the soak after the hour leaf B was restored in, so at least two
hours later. Two answers, both from trying every ordered pair of hours:

- Same night (starts under 12 h apart): leaf B at 02:00, leaf A at 04:00,
  cost 0.038 for both.
- A day apart: both at 03:00, cost 0.021. No pair can beat twice the cheapest
  hour.

At Dell's 90 s the same two upgrades cost 48.6 and 46.2.

## The checks

- Second implementation: all 24 hours agree on the timer within 0.02 s, on
  which hours are clamped, on each cost within 1 part in 100,000, on the best
  hour and on the same-night pair. It also reproduces the catalog spec's own
  table when run with `--gross`.
- The quantile identity holds to 1e-12 at the 21 hours that are not clamped.
- Convexity: second differences of C on a 5 s grid are non-negative at every
  hour, and C(d* ± 10) > C(d*).
- The derivative of the expected drop equals minus the tail, by finite
  differences.
- Monte Carlo, in tests only: see the deviations table.

## What the model leaves out

- Hashing is per flow, so the dropped share varies around one half.
- Waiting is not loss. κ prices the difference crudely, which is why the
  answer is shown across κ from 5 to 100.
- Demand is treated as constant within the hour of the upgrade (about eight
  to sixteen minutes at half capacity).
- East-west traffic inside the rack is not counted in either cost.
- The exposure to a second fault while one leaf is out is not priced; the
  ceiling stands in for it.
- The 5 s between the timer expiring and the bonds re-adding their members is
  counted as half-capacity time, not as part of the timer.

## Where this differs from the catalog spec

| Spec | Built | Why |
|---|---|---|
| Excess is E[(R − U)⁺]: 870 Gb/s at 15:00, timer 127 s; 161 s at 10:00 | Net of the both-leaves baseline: 826.3 Gb/s, timer 128.6 s; 161.6 s at 10:00 | With both leaves up, 43.6 Gb/s already waits at the peak. The upgrade is charged only for what it adds. The spec's own figures reproduce exactly under its formula (126.9 s and 161.3 s) and are pinned as such. |
| T_r = 300 s (`RELOAD_SECONDS`) | 335 s, read from the trace | The trace is at half capacity for 425 s: reload, 30 s to rejoin, the 90 s timer, 5 s for the bonds. This moves the costs and not the timer. |
| Cost at 15:00: 432 at 90 s, 403 at the best timer (7% lower) | 443.6 and 413.4 (6.8% lower) | The two rows above. Under the spec's formula: 431.7 and 403.1, as stated. |
| "About a 9% chance", 2.9 s expected | 8.83%, 2.887 s | Confirmed. |
| 04:00 instead of 15:00 costs about 20,000 times less | 15:00 against the best hour (03:00): about 40,100; with 90 s at both: 19.2 | The spec's ratio reproduces under its model (21,800 for 04:00). The panel leads with 19.2 and labels the large figure as resting on the tails and the ceiling. |
| At an hour with E = 0 the planner returns d_max | Hours 02:00 to 04:00 return the ceiling with the reason and the balance point (631 to 685 s) | A lognormal excess is never exactly zero. An exact zero is also handled: ceiling, no balance point. |
| Monte Carlo, 10⁵ draws, within 1% | Stratified draws within 1%; plain draws within four standard errors | 100,000 independent draws estimate the 90 s drop to about 1.5%, so a flat 1% would pass or fail on the seed. |
| Golden-section cross-check inside `optimal_delay` | In the second implementation | The cross-check is worth more in code that shares nothing with the closed form. |
| Readiness kept as an estimate with a slider | `kappa`, `median` and `logsd` are query parameters; the panel shows strips for κ and for the median inside one answer | The hosted static build answers `/api/plan` from a snapshot, and a slider would need the engine in the browser. |
| Leaf A: "same call with the soak added" | Two answers, same night and a day apart, by trying every pair | Choosing leaf B's hour first and leaf A's second is not the cheapest pair in one night (it gives 03:00 then 05:00, 0.111; the best is 02:00 and 04:00, 0.038). |
| One tour beat on the rejoin step | A sentence added to the existing delay-restore step, at levels 1, 3 and 5 | The tour is at nine steps and the step already makes the claim; the signature step and every cursor are unchanged. |
| Dell's OS10 guide "already cited for the 90 s" | Now read | It had been read through search excerpts only. Dell's InfoHub article was opened today. |
| `UpgradePlan` with seven fields | Those, plus the clamp, the balance point, the target level and the 90 s parts | Needed to say why a timer is held at a bound and to draw both bars. |
