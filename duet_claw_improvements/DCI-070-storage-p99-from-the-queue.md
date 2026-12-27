# DCI-070 p99 from the queue in PhysicsStorage: the slowest 1 % grows faster than the mean near the knee, so the "3 × mean" guess goes

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-06

## Summary

PhysicsStorage computes mean latency from the queueing knee,
`service / (1 − ρ)`, and then sets p99 latency to a flat **3 × the mean**
(`p99_multiplier`, flagged as an estimate, "heavy-tail proxy"). A fixed
ratio hides the thing tail latency is famous for: near saturation the slow
requests get slower *faster* than the average does. This item computes p99
from the same queue, using the Pollaczek–Khinchine mean wait and an
exponential waiting-time tail matched to it, with one new per-product
constant, the service-time variability `c_s²`. The closed form is exact for
M/M/1 (where p99 is ln 100 ≈ 4.61 × the mean at every load), conservative
for near-constant flash service times, and lets the twin say: "at 50 %
busy, p99 is about 3.3 × the mean; at 90 % it is 4.3 ×".

## Motivation

One of the twin's graded labs grades peak p99 (the PowerMax SRDF lab holds
p99 at 2 ms). With a constant ratio, p99 and the mean can never disagree, so
a reader cannot see the classic lesson that keeping average latency
"acceptable" still lets the tail blow through a service-level target as
utilisation climbs. The current constant is also the only queueing number in
the twin with no derivation.

## Current state

- `PhysicsStorage/backend/app/engine.py` (`add-ai-factory-twins`,
  `8a5be8a`), around line 316: `rho = demand_k / cap_k`,
  `rho_c = min(rho, rho_clamp)`, `lat = service / (1 − rho_c)`; line ~525:
  `p99_ms = lat × C("p99_multiplier")`.
- `constants.py`: `rho_clamp` 0.98 ("M/M/1 divergence guard"),
  `p99_multiplier` 3.0 ("estimate — heavy-tail proxy").
- `labs.py` grades `peakP99Ms` in one lab (the SRDF lab's `p99 ≤ 2 ms`
  criterion).
- No percentile computation from a distribution exists in this twin.

## Proposed design

### The model

For a single-server queue with Poisson arrivals at utilisation `ρ`, mean
service `s` and service squared coefficient of variation `c²`:

- **Mean wait (Pollaczek–Khinchine, exact for M/G/1):**
  `E[W] = s · ρ(1 + c²) / (2(1 − ρ))`, so the mean response is
  `s + E[W]`. With `c² = 1` this is `s/(1 − ρ)`, today's formula, so the
  mean is unchanged when `c² = 1`.
- **Waiting-time tail:** `P(W > t) ≈ ρ · exp(−t ρ / E[W])`: the probability of
  waiting at all is `ρ` (exact for M/G/1), and the conditional wait is
  exponential with the mean that makes `E[W]` right. This is exact for M/M/1.
- **Response percentile** `T = S + W`: for near-deterministic service
  (`c² → 0`) the 99th percentile has a closed form,
  `p99 = s + (E[W]/ρ) · ln(100ρ)` for `ρ > 0.01`, else `s`. For general `c²`,
  take `S ~ Gamma(1/c², s c²)` and solve `P(S + W > t) = 0.01` by bisection
  on the closed-form convolution (Gamma CDF plus an exponential tilt), which
  needs no simulation at runtime.

So `p99/mean` is no longer a constant: for `c² = 0`,

    p99 / s = 1 + ((1 + c²)/(2(1 − ρ))) · ln(100ρ).

### Worked check against a seeded simulation (computed while writing this spec)

Lindley recursion, 2,000,000 requests, seed 7, `s = 1`.

| Queue | ρ | Simulated mean | Simulated p99 | p99/mean | Model p99 | Model error |
|---|---|---|---|---|---|---|
| M/D/1 (`c² = 0`) | 0.2 | 1.125 | 2.43 | 2.16 | 2.87 | +18 % |
| M/D/1 | 0.5 | 1.500 | 4.32 | 2.88 | 4.91 | +14 % |
| M/D/1 | 0.8 | 3.00 | 11.31 | 3.77 | 11.96 | +6 % |
| M/D/1 | 0.9 | 5.49 | 23.13 | 4.21 | 23.50 | +2 % |
| M/M/1 (`c² = 1`) | 0.5 | 2.00 | 9.20 | 4.59 | 9.21 | 0 % (exact: ln 100 × mean) |
| M/M/1 | 0.9 | 10.00 | 45.6 | 4.56 | 46.1 | +1 % |

The model is conservative (never low in these cases) and tightest exactly
where the lessons live, near the knee. An alternative tail, the
Cramér–Lundberg decay rate `γ` (root of `λ(M_S(γ) − 1) = γ`) with the same
`ρ` prefactor, came out 1 % to 13 % *low* on the M/D/1 rows; the spec
prefers the conservative, mean-consistent form and records the other as a
rejected option.

### Constants

- `service_scv` per product (`c²`): estimated and flagged. Flash reads are
  close to deterministic at low load (small `c²`); mixed read/write with
  garbage collection is more variable (DCI-023's write-amplification model,
  built, can supply a GC-driven `c²` later). Until sourced, keep `c² = 1`
  everywhere so the **mean is unchanged** and only p99 moves.
- Remove `p99_multiplier`; keep `rho_clamp`.

### Consequence for default traces

With `c² = 1`, p99 becomes `4.61 ×` the mean instead of `3 ×` on every
tick: a 54 % rise in every reported p99. That changes the SRDF lab's
margin. The spec puts the new form behind `queue_tail = "pk"` (default
`"fixed"`) until John decides whether to re-grade the lab or set per-product
`c²` values below 1 that are sourced.

## Implementation steps

1. Write `PhysicsStorage/backend/app/tail.py` (pure): `mean_wait()`,
   `p99_response()` (closed form for `c² = 0`, bisection for `c² > 0`), with
   tests: M/M/1 exactness (`p99 = ln 100 × mean` to 10⁻⁶), the `c² = 1` mean
   equal to today's formula, monotonicity in `ρ` and `c²`, and the seeded
   M/D/1 table to the errors listed (a slow test, marked, re-runs the
   Lindley simulation).
2. Add `service_scv` to the products' constants (flagged) and the
   `queue_tail` switch to the scenario; wire `p99_ms` through `tail.py` when
   the switch is on.
3. Add an Explain entry with the formula and live substitution, and a strip
   chart of `p99/mean` against `ρ`.
4. Run the SRDF lab both ways and record the outcomes for John.

## Acceptance criteria

- With `queue_tail = "fixed"`, every golden digest is unchanged.
- With `"pk"`, `c² = 1`: mean latency identical to today's on every tick;
  p99 = 4.605 × mean; with `c² = 0`, p99 matches the closed form.
- The seeded M/D/1 and M/M/1 rows reproduce within the stated errors.
- The page labels `c²` as an estimate and says the tail model is an
  approximation that errs high.

## Effort estimate with reasoning

**M (3 to 5 hours).** One pure module with known closed forms and a
simulation check, one constant per product, a switch, an Explain entry and
a chart. The lab decision is John's and is not part of the estimate.

## Risks

- Real arrays have many parallel servers (queues per drive and controller);
  an M/G/1 per-controller abstraction overstates the tail for highly parallel
  back ends. The page says the twin keeps its single-knee abstraction.
- Changing p99 can flip lab outcomes; hence the switch and the decision.

## Status history

- 2026-12-06: Proposed. `engine.py`, `constants.py` and `labs.py` read on
  `add-ai-factory-twins` at `8a5be8a`; the M/D/1 and M/M/1 rows simulated
  with a seeded Lindley recursion while writing the spec.
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing app/tail.py, frontend tail.ts and TailPanel.tsx. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
