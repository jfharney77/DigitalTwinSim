# DCI-195 How long to keep the old row powered in DellPowerEdgeR9825: the way back costs 3,250 W an hour, the chance of needing it fades, and a square-off of the two puts the best hold near 278 hours in the worked case, against the trace's 168 and against retiring on day one, which costs ten times more

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-10

## Summary

The R9825 trace moves all 104 workloads at step 6 and keeps the thirteen
old servers powered, empty, as "the way back" until step 8: from 384 h to
552 h of elapsed time, 168 hours at 3,250 W (13 × 250 W idle). The twin
states the soak as a fact of the plan. This item makes it a decision with
a closed-form answer: keep the old row while the expected cost of needing
it and not having it exceeds what it costs to keep it.

## The model

- Keeping the row costs c_h per hour: c_h = P_idle · price · PUE, with
  P_idle = 3.25 kW from the engine (`OLD_IDLE_W × OLD_SERVERS`).
- A latent problem that forces a rollback is found at hazard
  λ(t) = (π / θ) · e^{−t/θ} after the move, so π is the chance of ever
  needing it and θ the time scale over which problems surface.
- If the row is gone when a rollback is needed, it costs L (rebuild and
  outage); if it is still there, rollback is cheap (taken as 0 here).

Expected cost of a hold of T hours:

  J(T) = c_h · T + L · π · e^{−T/θ}.

J is convex; setting J′(T) = 0 gives

  **T* = θ · ln(L π / (θ c_h))**, valid when L π > θ c_h (otherwise T* = 0),

and J(T*) = c_h (T* + θ).

## Worked case (all but P_idle are estimates)

c_h = 3.25 kW × $0.12/kWh × 1.5 = $0.585/h; L = $40,000; π = 5 %.

| θ (problems surface over) | T* | J(T*) | J(168 h), the trace | J(0), retire on day one |
|---|---|---|---|---|
| 24 h | 119.0 h | $83.7 | $100.1 | $2,000 |
| 72 h | 277.9 h | $204.7 | $292.2 | $2,000 |
| 168 h | 506.2 h | $394.4 | $834.0 | $2,000 |

Reading: at these figures, retiring the old row the moment the move ends
costs about ten times more in expectation than any sensible hold, and the
trace's one-week soak is close to right when problems surface within a
few days. The electricity is cheap next to the rollback it insures; the
logarithm makes T* insensitive to the price of power (doubling c_h moves
T* at θ = 72 h by 72 · ln 2 = 50 h).

A second lever the trace already separates: step 8 powers the row off and
step 9 pulls it 6 hours later. A cold hold (off but racked) costs rack
space, not watts, and makes a rollback slower but still possible; with
its own L_cold and space cost per hour the same formula gives a second,
longer hold. The panel shows both clocks.

## Motivation

Consolidation projects routinely argue about the soak period by habit
("keep it a week"). The twin can show the reasoning in one line and one
curve, using its own idle watts, and it complements DCI-191, which draws
the empty-but-powered row on the map.

## Current state

- `DellPowerEdgeR9825/backend/app/engine.py`: `OLD_IDLE_W = 250`,
  `OLD_LOADED_W = 400`, `plans()` with the soak between `migrate` and
  `retire`; `elapsedHours` 384 at step 6, 552 at step 7.
- No cost or risk model; `arithmetic()` covers cores, fit and headroom.

## Proposed design

- `backend/app/fallback.py` (pure): `HoldInputs(idle_kw, price_per_kwh,
  pue, rollback_cost, p_need, theta_h)`; `cost(T, inputs)`;
  `best_hold(inputs) -> (t_star_h, j_star)`; `cold_hold(...)` for the
  racked-but-off case.
- `idle_kw` defaults to `OLD_IDLE_W * OLD_SERVERS / 1000` so the twin's
  own constant drives it.
- `GET /api/fallback` and a `FallbackPanel`: J(T) curve, T* marker, the
  trace's 168 h marker, sliders for π, θ, L and price.

## Implementation steps

1. Write `fallback.py` with tests: the three-row table pinned to $0.1;
   `best_hold` matches a numerical minimum on a 0.1 h grid; T* = 0 when
   L π ≤ θ c_h; J(T*) = c_h (T* + θ).
2. Endpoint and panel; copy marks every input except idle watts as "your
   project's number, illustrative default".
3. Tour copy at the soak step links to the panel.

## Acceptance criteria

- Table pinned; default trace and golden digest unchanged.
- The panel's T* marker moves with θ as the formula says.

## Effort estimate with reasoning

M: one closed-form module with a numerical cross-check, one endpoint and
one panel. About 3 to 4 hours.

## Risks

- An exponential discovery law is a modelling choice; a heavy-tailed law
  (rare late problems) lengthens T*. The spec should show one alternative.
- L dominates the answer; the copy must not present $40,000 as typical.

## Status history

- 2026-12-10: Proposed (16:00 ET slot). Idle watts and soak hours from the
  unchanged engine on `add-ai-factory-twins` 5a22ed8; price, PUE, π, θ and
  L are illustrative.
- 2026-12-10: Approved. John wrote "Approve all" in the channel at 03:25
  UTC on 2026-12-11, covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
