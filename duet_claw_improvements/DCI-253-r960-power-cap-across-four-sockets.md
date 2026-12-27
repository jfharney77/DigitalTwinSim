# DCI-253 Where DellPowerEdgeR960's watts go under a power cap: with even load an equal split is optimal and a 29 % cut in processor power costs about 8 % of throughput, but with one hot socket an even cap throttles the socket that sets the pace, and a per-socket split holds full service down to about 700 W, 22 % better than the even cap there (estimates)

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** XL, **Deep reasoning** (~300k to 600k tokens)
- **Added:** 2026-12-12

## Summary

The R960 twin runs the same in-memory database twice, interleaved and
NUMA-aware, and shows placement deciding latency and bandwidth. It has no
power model: four processors simply run. In practice a four-socket box is
often power-capped (a rack budget, a facility limit, a supply lost), and
the question an operator faces is not "how much slower" but "which socket
gives up the watts".

This item works that out from a small, explicit model and adds it to the
twin. Its three results (all estimates, from the model below; the
scratch computation is reproduced in the spec's tables):

1. **Even load: split evenly, and the cap is cheap.** Throughput is a
   concave function of a socket's watts, so an equal split maximises the
   total. Cutting the processors' budget from 1,400 to 1,000 W (29 %)
   costs 7.7 % of throughput NUMA-aware and 6.3 % interleaved; halving it
   to 700 W costs 18.2 % and 15.3 %.
2. **Placement changes the price, not the winner.** Interleaved queries
   spend more of their time waiting on remote memory, so the clock matters
   less and the cap hurts them less in percent; NUMA-aware is still
   faster in absolute terms at every cap (0.923 vs 0.759 of NUMA-aware's
   full-clock rate at 1,000 W).
3. **One hot socket: split by load, not evenly.** If socket 4 holds a hot
   shard with twice the queries (NUMA-aware, so it serves them alone), the
   mix is paced by socket 4. An even cap slows socket 4 along with the
   rest; a per-socket split keeps socket 4 at full clock and parks the
   other three at their clock floor. That holds full service (0.5 of a
   socket's full rate per unit of load) at any cap down to 698 W, where an
   even cap gives 0.462 at 1,000 W (8.4 % worse) and 0.409 at 700 W
   (22.2 % worse).

## Motivation

- It answers a real operator question with a result that is not obvious
  (the even split is right in one case and clearly wrong in the other).
- It extends the twin's own lesson: placement decides not just latency
  but which socket matters, and therefore where watts are worth spending.
- It is the four-socket counterpart of DCI-084 (a cap through the clock
  in PhysicsAIFactory) and DCI-198 (Grace cap-or-count), and it should
  share their clock model in `twinkit/dvfs.py` rather than add a third.

## Current state

On `add-ai-factory-twins` (`5f368ec`):

- `DellPowerEdgeR960/backend/app/engine.py`: `SOCKETS = 4`,
  `CORES_PER_SOCKET = 60`, `REMOTE_RATIO_MILLI = 1700`,
  `local_per_10k`, `latency_milli` (1.525 interleaved, 1.07 NUMA-aware),
  `bandwidth_mbs`, `OFFLINE_SOCKET = 4`; no watts, clock or cap.
- `anatomy.py` and `catalog.py`: "Dell publishes no power figure for a
  build"; redundancy mode and build wattage not stated.
- DCI-084's `app/dvfs.py` and DCI-198's work are not committed (see the
  `15ddf9c5` status note), so there is no shared clock model yet.

## Model

Per socket i, with clock fraction x_i = f_i / f_max in [x_min, 1]:

- **Power.** P_i = P_s + D·x_i³ (static plus dynamic, voltage tracking
  frequency). Estimates: P_s = 100 W, D = 250 W, so 350 W at full clock
  and 116 W at x_min = 0.4. Budget: Σ P_i ≤ C (processors only; the rest
  of the box is outside the cap here).
- **Query time.** t(x) = a / x + m, normalised so t(1) = 1 for a
  NUMA-aware query: a = 0.45 (compute share at full clock, estimate),
  m = 0.55. For an interleaved query the memory term scales by the twin's
  own latency ratio, m' = 0.55 × 1.525 / 1.07 = 0.784, so t'(1) = 1.234.
- **Rate.** r(x) = 1 / t(x) = x / (a + m x).

**Concavity.** dr/dx = a / (a + m x)² > 0 and d²r/dx² = −2 a m /
(a + m x)³ < 0; and x = ((P − P_s)/D)^{1/3} is increasing and concave in
P. A concave increasing function of a concave function is concave, so
r(P) is concave. By Jensen, for identical sockets with independent
queues, Σ r(P_i) under Σ P_i = C is maximised at P_i = C / 4.

**Interleaved.** Every query touches all four sockets' memory, so the
system rate is min_i r_i with equal shares; the max-min with identical
r is also the equal split.

**Hot shard (NUMA-aware).** Loads L = (1, 1, 1, 2). Queries arrive in
that mix, so the system's service level is s = min_i r_i / L_i.
Maximise s subject to Σ P_i ≤ C:

1. For a target s, each socket needs r_i ≥ s·L_i, i.e.
   x_i(s) = clamp(a / (1/(s L_i) − m), x_min, 1); infeasible if any
   x_i > 1 or 1/(s L_i) ≤ m.
2. Σ P_i(x_i(s)) is non-decreasing in s, so bisection on s finds the
   largest feasible s (water-filling); sockets whose need is below the
   floor sit at x_min and are over-served.

## Results (estimates)

Even load, equal split:

| Cap on processors | Clock fraction | NUMA-aware rate | Interleaved rate (of its own full clock) |
|---|---|---|---|
| 1,400 W | 1.000 | 100.0 % | 100.0 % |
| 1,200 W | 0.928 | 96.6 % | 97.3 % |
| 1,000 W | 0.843 | 92.3 % | 93.7 % |
| 800 W | 0.737 | 86.2 % | 88.5 % |
| 700 W | 0.669 | 81.8 % | 84.7 % |

Hot shard on socket 4 (service level = rate per unit load, 1 socket at
full clock = 1.0):

| Cap | Even split | Per-socket split | Per-socket watts (1, 2, 3, 4) | Gain |
|---|---|---|---|---|
| 1,400 W | 0.500 | 0.500 | 116, 116, 116, 350 (698 used) | 0 % |
| 1,200 W | 0.483 | 0.500 | 116, 116, 116, 350 | 3.5 % |
| 1,000 W | 0.462 | 0.500 | 116, 116, 116, 350 | 8.4 % |
| 800 W | 0.431 | 0.500 | 116, 116, 116, 350 | 16.1 % |
| 700 W | 0.409 | 0.500 | 116, 116, 116, 350 | 22.2 % |
| 600 W | 0.379 | 0.463 | 116, 116, 116, 252 | 22.0 % |

At 1,400 W the per-socket plan also *saves* 702 W at no loss.

## Data model

- `CapPolicy`: `even` or `by-load`.
- `SocketCap`: `socket`, `loadShare`, `clockFraction`, `watts`,
  `rate`, `service`, `atFloor`.
- `CapState` (new trace, `GET /api/cap`): `capWatts`, `policy`,
  `placement`, `sockets: SocketCap[]`, `serviceLevel`, `wattsUsed`,
  `wattsUnused`, plus `assumptions` listing P_s, D, x_min, a, m with
  `estimate` tags.

## Implementation steps

1. Write `DellPowerEdgeR960/spec_cap.md`: the model, the concavity
   proof, the interleaved argument, the bisection with its monotonicity
   proof, and the tables above.
2. Write an independent `tools/r960_cap_tables.py` that regenerates both
   tables, and pin them in tests to 0.001.
3. Move the clock and power law into `twinkit/dvfs.py` shared with
   DCI-084 (whichever lands first creates it); write
   `DellPowerEdgeR960/backend/app/powercap.py` on top.
4. Add `/api/cap` with steps: no cap; 1,000 W even (even load); 1,000 W
   even (hot shard); 1,000 W by-load (hot shard); 700 W both policies.
   `/api/placement` and its golden are unchanged.
5. Frontend: a "Power cap" panel with a cap slider and policy toggle,
   and on `NodeView` each socket's clock and watts as a small bar.
6. Sensitivity: sweep a in [0.2, 0.7] and D/P_s in [1.5, 4] with the
   DCI-050 harness and record where the even-load cost of a 29 % cut
   crosses 5 % and 15 %.

## Acceptance criteria

- The model's assumptions are listed in the API response and on the
  page, each tagged estimate.
- Tests: equal split optimal for identical loads (perturbation test);
  service level non-decreasing in cap for both policies; by-load never
  below even; both tables reproduced.
- The existing placement trace and golden digest are unchanged.

## Effort estimate with reasoning

XL, Deep reasoning (about 3 to 4 days, ~300k to 600k tokens): the
proofs, an independent table generator, the sensitivity sweep and the
shared DVFS module need careful verification passes; the code itself is
small.

## Risks

- Every constant is an estimate; Dell and Intel publish no per-socket
  power-versus-clock curve for this build. The lesson (concave rate,
  bottleneck socket) is robust; the percentages are not, hence step 6.
- Real capping is enforced by firmware (node manager or iDRAC), which may
  not allow per-socket targets; the twin must present by-load as a
  policy question, not a Dell feature.
- Memory and uncore power are outside the cap here; including them
  shrinks the dynamic share and the savings.

## Status history

- 2026-12-12: Proposed (16:00 ET slot). Socket count, latency ratios and
  current fields read from `DellPowerEdgeR960` on `add-ai-factory-twins`
  (`5f368ec`); the model, proofs and tables are this item's own work, from
  a deterministic scratch computation; every power and timing constant is
  an estimate.
- 2026-12-13: Approved. John wrote "Approve all improvements that
  haven't been approved so far" in the channel at 17:40 UTC on
  2026-12-13, covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
