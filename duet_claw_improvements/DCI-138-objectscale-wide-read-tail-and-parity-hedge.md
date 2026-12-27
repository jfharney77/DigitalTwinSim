# DCI-138 The slowest fragment sets a wide read in DellObjectScale: order statistics for a read across a chunk's twelve data fragments, the parity hedge that turns "all 12 of 12" into "any 12 of 13", what its extra load costs, and the width below which hedging is a loss

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** XL, **Deep reasoning** (~400k to 700k tokens)
- **Added:** 2026-12-08

## Summary

ObjectScale stores a sealed 128 MB chunk as 12 data and 4 coding
fragments on different nodes (the twin's `DATA_FRAGMENTS`,
`CODING_FRAGMENTS`, `CHUNK_MB`, `placement()`). A GET that spans the
chunk's data waits for every data fragment it touches, so its latency is
the **maximum** of the per-node read times, and one slow node (a disk in
retry, a node busy rebalancing, a garbage-collection pause) sets the read.
The twin today has no read latency at all: its only time constant is
`PAGE_MS = 40` for listings.

Because the code is maximum-distance separable, **any 12 of the 16
fragments** rebuild the chunk. A client (or the node serving the GET) can
send 12 + r fragment reads, r ≤ 4, and finish on the twelfth reply,
decoding if a parity fragment arrived in place of a data one. That trades
extra disk load and decode work for a shorter tail. This item works out
when the trade pays, builds it as a pure model in the twin, and teaches
three results the eye would not guess:

1. **The tail of a 12-wide read is long even when every node is healthy:**
   at 50 % load its p99 is 14.2 service times, against 9.2 for one
   fragment, because p99 of a maximum of 12 sits at each node's 99.92nd
   percentile.
2. **Hedging pays most when slowness is node-local, and least when it is
   load:** with 2 % of node reads ten times slow, one extra parity read
   cuts p99 from 63.5 to 14.3 service times (4.4 times) at 50 % load. With
   no slow nodes it cuts 14.2 to 9.7. At 80 % load the best eager hedge is
   r = 1 and r = 2 is already worse than no hedge (51.1 against 35.4),
   because the extra reads load every node.
3. **Width decides:** rebuilding one missing data fragment needs 12
   fragments, so hedging a read that touches only w data fragments costs
   13 − w extra reads per hedge, not one. The twin's own 4 MB camera frame
   touches one or two fragments: hedging it would read 13 fragments to
   get one, which is never worth it. A 128 MB training shard touching all
   12 is the case hedging exists for.

## Motivation

- "Why is my read slow when the cluster is idle?" is the most common
  object-store performance question, and the answer (order statistics
  and a slow node) is a mental model the twin can show exactly.
- The twin already holds the structure (12 + 4, placement, 16 nodes,
  128 MB chunks, the rebalance of DCI-124). Adding time to it is a
  physically grounded performance model, not a new subsystem.
- It is the read-side complement of DCI-124 (rebalance order) and DCI-070
  (p99 of one queue in PhysicsStorage). No item models a fan-out read; the
  repo's `TWIN_IMPROVEMENTS.md` and `future_enhancements/` do not mention
  hedged or parity reads.
- Honesty: Dell's ObjectScale papers read for the twin describe the
  12 + 4 layout but not whether the read path issues parity reads
  speculatively. The twin presents hedging as a **design option the code
  allows**, labelled "not documented as ObjectScale behaviour", and keeps
  the plain read as the product's default.

## Current state

Read on `add-ai-factory-twins` at `8a5be8a`.

- `DellObjectScale/backend/app/engine.py`: `OBJECT_MB = 4`
  (illustrative), `CHUNK_MB = 128`, `DATA_FRAGMENTS = 12`,
  `CODING_FRAGMENTS = 4`, `placement(chunk, nodes)` dealing fragments
  round the nodes, `node_losses_tolerated`, `fragments_moved`; the GET at
  `T_GET` is narrated, not timed.
- `PAGE_MS = 40` is the only latency in the twin.
- `future_enhancements/assets/visual_adoption.json` records the trace as
  counts with "no rate along a hop".

## Proposed design

### 1. Model

Time unit: one fragment's mean service time T_s (a 128 / 12 ≈ 10.7 MB
fragment; T_s is an **estimate** per node type, for example tens of ms on
disk nodes and a few ms on all-flash nodes, flagged in `constants.py`).

**One node.** Each node is an M/M/1 server with service rate μ = 1/T_s
and arrival rate λ, utilisation ρ = λ/μ. A read's sojourn time is
exponential with rate θ = μ(1 − ρ), so F(t) = 1 − e^(−θt). Slowness that
is not load is a mixture: with probability s the node is in a slow state
whose time is m times longer,

    F_s(t) = (1 − s)(1 − e^(−θt)) + s(1 − e^(−θt/m)).

Node times are independent given the load (the load itself is shared;
that is what the feedback below captures).

**A read of k needed out of n issued** finishes at the k-th order
statistic:

    P(T_(k:n) ≤ t) = Σ_{j=k}^{n} C(n, j) F_s(t)^j (1 − F_s(t))^(n−j),

and its q-quantile is found by bisection (the CDF is continuous and
increasing). Plain read: k = n = w. Eager hedge: k = 12, n = 12 + r with
r ≤ 4. For s = 0 the mean has the closed form
E[T_(k:n)] = (1/θ) Σ_{i=n−k+1}^{n} 1/i; for k = n = 12 at ρ = 0.5 that is
2 · H_12 = 6.21 T_s (the script's numerical integral gives 6.21).

**Load feedback.** Hedging adds reads. If every read is a 12-wide read
and r extra fragments are issued without cancellation, each node's
utilisation becomes ρ' = ρ(12 + r)/12, so θ' = μ(1 − ρ'), and the hedge
must be stable: ρ' < 1. Cancelling the stragglers when the twelfth reply
lands lowers ρ' toward ρ; the model reports both bounds and uses the
no-cancellation one by default (it is the safe side).

**Width.** A read touching w data fragments that wants to tolerate r
slow nodes must issue 12 + r reads (to rebuild a missing data fragment it
needs any 12), so its load factor is (12 + r)/w, not (w + r)/w. Hedging is
infeasible when ρ(12 + r)/w ≥ 1 and a loss well before that.

**Delayed hedge.** Send the w = 12 plain reads; if not all are back at
t_h (the single-read p95 at the current load), send r parity reads. The
extra load is r/12 times the fraction of reads still open at t_h, which
for exponential times is 1 − 0.95^12 = 0.46; the load is solved as a
fixed point (five iterations converge to 1e-6 in every case tested).

### 2. Numbers (computed this slot with a scratch script; to be re-computed by `tools/objectscale_hedge_tables.py`)

p99 of a 12-wide read, in units of T_s, eager hedge, no cancellation:

| ρ | s | r = 0 | r = 1 | r = 2 | r = 4 | best r |
|---|---|---|---|---|---|---|
| 0.3 | 0 | 10.12 | 6.57 | 5.25 | 4.05 | 4 |
| 0.5 | 0 | 14.17 | 9.68 | 8.18 | 7.30 | 4 |
| 0.7 | 0 | 23.62 | 18.36 | 18.60 | 36.48 | 1 |
| 0.8 | 0 | 35.43 | 33.28 | 51.14 | unstable | 1 |
| 0.3 | 0.02, m = 10 | 45.34 | 9.68 | 6.02 | 4.34 | 4 |
| 0.5 | 0.02, m = 10 | 63.47 | 14.26 | 9.40 | 7.82 | 4 |
| 0.7 | 0.02, m = 10 | 105.78 | 27.05 | 21.36 | 39.08 | 2 |
| 0.8 | 0.02, m = 10 | 158.67 | 49.02 | 58.73 | unstable | 1 |

At ρ = 0.85 with s = 0 the best is r = 0 (no hedge); with s = 0.02 it is
still r = 1. The rule the table teaches: **the optimal r falls as load
rises, and node-local slowness keeps one hedge worth it almost to
saturation.**

Delayed hedge at the single-read p95 (seeded Monte Carlo, 60,000 reads):

| ρ | s | r | p99 | load after hedging |
|---|---|---|---|---|
| 0.5 | 0 | 1 | 10.66 | 0.519 |
| 0.5 | 0.02 | 2 | 11.36 | 0.538 |
| 0.8 | 0 | 1 | 30.27 | 0.831 |
| 0.8 | 0.02 | 2 | 37.81 | 0.861 |

At 80 % load the delayed hedge beats every eager one (30.3 against the
best eager 33.3 with healthy nodes; 37.8 against 49.0 with slow ones),
because it spends extra reads only on the reads that are already late.

Width, ρ = 0.3, s = 0.02, m = 10, eager r = 1:

| w (data fragments touched) | plain p99 | hedged load | hedged p99 |
|---|---|---|---|
| 1 | 10.70 | 3.90 | unstable |
| 2 | 19.77 | 1.95 | unstable |
| 4 | 29.65 | 0.975 | 261.45 |
| 8 | 39.55 | 0.4875 | 12.75 |
| 12 | 45.34 | 0.325 | 9.68 |

### 3. Algorithm in the twin (`app/readtail.py`, pure)

- `fragment_cdf(t, rho, s, m)`, `k_of_n_cdf(t, k, n, ...)`,
  `quantile(cdf, q)` by bisection with a doubling upper bracket.
- `plan_read(w, rho, s, m, q=0.99)`: evaluates plain, eager r = 1..4 and
  delayed r = 1..4 (the delayed case by a seeded simulation with a fixed
  sample count, so the trace is deterministic), discards unstable
  options, and returns the option with the lowest q-quantile plus every
  option's quantile and load, so the UI can show why it lost.
- Invariants pinned in tests: k_of_n_cdf is a CDF (0 at 0, → 1, monotone);
  E[T_(12:12)] at s = 0 matches 2·H_12; r = 0 equals the plain read;
  eager load equals ρ(12 + r)/w exactly; no option with ρ' ≥ 1 is
  returned; at s = 0 and ρ = 0.85 `plan_read(12)` returns the plain read;
  at w = 1 and ρ = 0.5 it returns the plain read.

### 4. Into the twin

- New engine step `get-wide` after `get`: a 128 MB shard read touching all
  12 data fragments on the trace's 16-node cluster, at an illustrative
  ρ = 0.5, with one node slow (the node `placement()` gives fragment 7,
  so the slow node is a real node on the map).
- Counters: `fragmentsIssued`, `fragmentsNeeded`, `readP99Ts`,
  `readP99PlainTs`, `nodeLoad`, `hedgeChoice`; the existing GET of a 4 MB
  frame gains `fragmentsTouched` (1, or 2 if it straddles a boundary) and
  `hedgeChoice = "plain"` with the reason "13 − w = 12 extra reads".
- A small curve panel: p99 against r for the current ρ, with a load slider
  and the slow-node switch. Labelled "design option, not documented
  ObjectScale behaviour".

## Implementation steps

1. Write `DellObjectScale/spec_readtail.md`: the model, the order-statistic
   formula, the mean closed form with its derivation (memorylessness:
   gaps between successive completions are exponential with rates
   nθ, (n − 1)θ, ...), the width argument (any 12 of 16, so 13 − w), the
   load fixed point and its convergence check, and all three tables.
2. Re-compute every table with `tools/objectscale_hedge_tables.py`, written
   independently of `readtail.py`, and pin agreement to 1e-6 (analytic
   rows) and to the seeded value (simulated rows).
3. Read Dell's ObjectScale and ECS architecture papers for any statement
   about the read path (data-fragment reads, degraded reads, read
   retries) and for per-node read figures that could replace the T_s
   estimate; record what was and was not found.
4. Write `readtail.py` with the invariant tests, then the `get-wide` step,
   counters and panel; update the tour with one stop, "The slowest
   fragment sets the read".
5. Run the twin's tests, golden digest (new step only, earlier steps
   unchanged), sensitivity entries for T_s, s and m (DCI-050's sweep) and
   the frontend build.

## Acceptance criteria

- The three tables are reproduced by both `readtail.py` and the
  independent script.
- The twin states the three results above with its own numbers, and every
  estimated constant (T_s, s, m, ρ) is flagged and swept.
- The 4 MB frame's GET is never hedged; the 12-wide read is hedged at
  ρ = 0.5 and not at ρ = 0.85 with healthy nodes.
- Earlier steps' digests are unchanged.

## Effort estimate

XL, **Deep reasoning** (~400k to 700k tokens). The arithmetic is short, but
the proof work (order statistics under a mixture, the load fixed point,
the width bound), two independent implementations that must agree, the
simulation's determinism, and the honest framing of an undocumented
design option need long verification passes.

## Risks

- M/M/1 per node is a first-order model; disk service is closer to a
  shifted distribution with a seek term. The spec should test that the
  qualitative results (falling optimal r, the width cut-off) hold under a
  shifted exponential too, and say so.
- Node slowness is often correlated (a rack switch, a shared enclosure);
  independence understates the plain read's tail and overstates the
  hedge's benefit when the parity fragments share the slow node's fault
  domain. `placement()` gives the twin the fault domains to test this.
- Decode cost is real CPU on the serving node; the spec should bound it
  with a Reed-Solomon throughput estimate and show when it matters.

## Status history

- 2026-12-08: Proposed (20:00 ET slot).
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing readtail.py and ReadTailPanel.tsx. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
