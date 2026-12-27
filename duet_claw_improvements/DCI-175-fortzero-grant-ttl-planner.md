# DCI-175 How long a grant should live in DellFortZero: a stolen grant is usable for T/2 on average without revocation and about the detection delay with it, every renewal is a policy decision, and the TTL that the policy engine can carry sets the floor

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-10

## Summary

The Fort Zero twin grants one resource with a bounded lifetime (its trace
issues a 300 s grant at `grant` and shows 120 s left while `monitor`
re-verifies) and lets the grant expire so the breach inherits nothing. It
does not say how long a grant *should* live. Shorter is not free: every
renewal is a decision by the policy engine, and a busy engine is the twin's
own named failure mode ("a slow PDP gets exceptions built around it").

This item adds a small planner, `ttl.py`, that answers the question with
three closed forms and one table:

- **Exposure of a stolen grant.** A grant stolen at a uniformly random
  moment of its life has U ~ Uniform(0, T) left. Without push revocation the
  attacker keeps it until expiry: E[exposure] = T/2. With continuous
  evaluation that revokes D seconds after a signal, exposure is min(U, D):
  E = D − D²/(2T) for T > D, else T/2.
- **Decision load.** S active sessions each renewing every T seconds send
  λ = S/T decisions per second to an engine of capacity μ; as an M/M/1
  queue (an estimate of the engine's service) the mean decision time is
  W = 1/(μ − λ), and the engine saturates at T_min = S/μ.
- **Renewal storms.** If S sessions start together (a morning sign-in), the
  renewals stay synchronised and arrive as one burst every T, draining in
  S/μ seconds. A TTL drawn uniformly from [T(1 − j), T] spreads the k-th
  renewal over k·j·T seconds, so the peak rate falls below ρμ after
  k ≥ S/(ρ μ j T) renewals.

With S = 2,000 sessions, μ = 50 decisions/s and D = 20 s (all estimates):

| TTL T | Decisions/s | Engine load | Mean decision | Exposure, no push | Exposure, push D = 20 s |
|---|---|---|---|---|---|
| 300 s | 6.7 | 13 % | 23 ms | 150 s | 19.3 s |
| 120 s | 16.7 | 33 % | 30 ms | 60 s | 18.3 s |
| 60 s | 33.3 | 67 % | 60 ms | 30 s | 16.7 s |
| 45 s | 44.4 | 89 % | 180 ms | 22.5 s | 15.6 s |
| 40 s | 50.0 | 100 % | unbounded | 20 s | 15.0 s |

The lesson the table carries: **without push revocation the TTL is the
security knob; with it, the detection delay is.** Cutting the TTL from
300 s to 60 s buys 120 s of exposure without push and 2.7 s with it, at five
times the decision load either way. The storm line adds a second one: at
T = 120 s with 10 % jitter and the engine at half load (ρ = 0.5), a
synchronised morning takes 7 renewals, about 14 minutes, to spread out.

## Motivation

Zero-trust material says "short-lived grants" without a number, and the
twin's 300 s and 120 s are illustrative. A reader who runs such a system
has to pick T, and the trade (attacker window against engine load and
decision latency) has a clean, checkable shape. It also connects the
twin's two honest costs, the breach it contains and the slow engine it
warns about, through one parameter.

## Current state

- `DellFortZero/backend/app/engine.py`: phases `idle → request → verify →
  context → decide → grant → monitor → expire → breach → contained`;
  `trust_ttl_seconds` 300 at `grant` and 120 at `monitor`;
  `resources_reachable` 1 while granted, 0 otherwise; the copy names PDP
  latency as the failure mode; hero `implicitTrustGrants` 0 on every step.
- `TWIN_IMPROVEMENTS.md` lists for this twin a perimeter counterfactual and
  a "policy-latency slider" (latency as an input, requests queuing). This
  item is different and complementary: it derives the load and latency
  from the TTL, so the slider's input becomes an output of the TTL choice.
- No catalog item touches Fort Zero (grep, 2026-12-10).

## Proposed design

`DellFortZero/backend/app/ttl.py` (pure):

```python
class TtlInputs(BaseModel):
    sessions: int                 # S
    engine_rate: float            # mu, decisions/s (estimate)
    detect_delay_s: float | None  # D; None = no push revocation
    jitter: float = 0.0           # j in [0, 1)
    target_load: float = 0.5      # rho for the storm rule

def exposure_s(ttl: float, d: float | None) -> float
def decision_rate(ttl: float, s: int) -> float
def mean_decision_s(ttl: float, s: int, mu: float) -> float  # inf at/over saturation
def ttl_floor(s: int, mu: float, rho: float) -> float        # S / (rho * mu)
def storm_renewals(s, mu, rho, j, ttl) -> int                # ceil(S / (rho mu j T))
def table(inp, ttls) -> list[Row]
```

A seeded discrete-event check (`tests/check_ttl.py`, not run by default)
simulates S sessions with uniform theft times and a FIFO engine and must
match the closed forms within 2 % on the table's rows.

UI: a `TtlPanel` beside the trace on the `grant` and `breach` steps, with
sliders for T, S, μ and D (or "no push"), the five columns above and a
sentence naming which knob dominates. The trace itself is unchanged.

## Implementation steps

1. Look for published decision-time figures for policy engines of the kind
   Fort Zero uses and for Dell's own description of session re-evaluation
   and revocation in Fort Zero material; label μ and D as estimates if none
   is found.
2. Write `ttl.py` and `tests/test_ttl.py`: exposure equals T/2 without push
   and D − D²/(2T) with it; exposure is non-decreasing in T; decision time
   is non-increasing in T and infinite at T ≤ S/μ; the table above
   reproduces; `storm_renewals(2000, 50, 0.5, 0.1, 120) == 7`.
3. Run the seeded discrete-event check once and pin its agreement.
4. `TtlPanel` with Vitest cases on the "which knob dominates" sentence;
   golden digest unchanged (the panel reads the planner, not the trace).

## Acceptance criteria

- The five-row table reproduces from `ttl.py` with its stated estimates.
- With push revocation on, the panel says the detection delay dominates
  whenever D < T/2.
- `implicitTrustGrants` stays 0 and the trace digest is unchanged.

## Effort estimate with reasoning

M (3 to 5 hours). Four short closed forms, a small seeded check and one
panel; no change to the engine's trace.

## Risks

- M/M/1 understates tails for a real policy engine with bursty work; the
  panel calls the latency a mean under an estimate, and the storm rule
  covers the worst burst separately.
- Real systems refresh grants before expiry (proactive renewal), which
  shortens effective T for load but not for exposure; the planner exposes
  a refresh fraction if Dell's material describes one.

## Status history

- 2026-12-10: Proposed (00:00 ET slot). Engine phases and TTLs read from
  `add-ai-factory-twins`; table computed from the closed forms; Fort Zero
  had no catalog item before.
- 2026-12-10: Approved. John wrote "Approve all" in the channel at 03:25
  UTC on 2026-12-11, covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
