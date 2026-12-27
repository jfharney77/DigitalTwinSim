# The slowest fragment sets a wide read (DCI-138)

As built on 2026-12-10. Code: `backend/app/readtail.py` (pure), the
`get-wide` trace step in `backend/app/engine.py`, `GET /api/readtail`, the
panel `frontend/src/components/ReadTailPanel.tsx`. Independent check:
`scripts/hedge_tables.py`. Tests: `backend/tests/test_readtail.py`.

Hedging is presented as **a design option the erasure code allows, not
documented ObjectScale behaviour**. The plain read stays the product's
default in the copy.

## Model

Time unit: one fragment's mean service time `T_s` (a 128 / 12 = 10.67 MB
fragment). `T_s` is an estimate: 60 ms on a disk node (about 200 MB/s plus a
seek), 4 ms on an NVMe node (about 3 GB/s). Dell publishes no per-node read
figure. Nothing in the lessons depends on `T_s`; it only converts the
answers to milliseconds.

**One node.** An M/M/1 server at utilisation `rho`: a read's sojourn time is
exponential with rate `theta = 1 - rho` (in units of `1 / T_s`). Slowness
that is not load is a mixture: with probability `s` a node read is `m` times
slower,

    F(t) = (1 - s)(1 - e^(-theta t)) + s(1 - e^(-theta t / m)).

The trace step uses a named slow node instead (every read on node 7 is `m`
times slower), so the slow node is a real node on the map.

**k of n.** A read that needs `k` of `n` issued fragments finishes at the
k-th order statistic. For identical fragments

    P(T_(k:n) <= t) = sum_{j=k..n} C(n, j) F(t)^j (1 - F(t))^(n - j),

and for a mix (a named slow node, or parity reads that start later) the
same tail is the Poisson-binomial, computed by dynamic programming
(`at_least`). Quantiles are found by bisection with a doubling bracket.

**The mean, s = 0.** With exponential reads the gaps between successive
completions are exponential with rates `n theta`, `(n - 1) theta`, ... (when
`j` reads are still out, the first of them to finish does so at rate
`j theta`, and memorylessness restarts the clock). The k-th completion is the
sum of the first `k` gaps:

    E[T_(k:n)] = (1 / theta) * sum_{i = n-k+1..n} 1 / i.

For `k = n = 12` at `rho = 0.5` that is `2 H_12 = 6.2064 T_s`; the test also
integrates the survival function numerically and gets the same to 1e-5.

**Width.** The code is maximum-distance separable: any 12 of the 16
fragments rebuild the chunk, and rebuilding any data fragment that was not
read needs 12. So a read that touches `w` data fragments and wants to ride
out `r` slow nodes must issue `12 + r` reads, and its load factor is
`(12 + r) / w`, not `(w + r) / w`. It is infeasible when
`rho (12 + r) / w >= 1`.

**Load.** An eager hedge issues `12 + r` reads, no cancellation (the safe
side), so `rho' = rho (12 + r) / w`. A delayed hedge issues the 12 plain
reads and, if any is still out at `t_h` (the single-read 95th percentile at
the loaded rate), `r` parity reads. Its extra load is `r / 12` times the
share of reads still open at `t_h`. Every time in the model scales with
`1 / theta`, so that share is the same at every load: `1 - 0.95^12 = 0.46`
with healthy or uniformly slow nodes, `0.85` with node 7 slow. The spec's
fixed point for the load therefore converges on its first iteration, and
the twin writes it in closed form: `rho' = rho (1 + r * open / 12)`.

The delayed hedge's tail is exact, not simulated: the r parity reads have
the CDF `F(t - t_h)` after `t_h`, and a read already complete at `t_h` counts
12 whether or not they are sent, so the Poisson-binomial over the 12 plain
reads plus the r shifted ones is the whole answer. The seeded simulation in
`scripts/hedge_tables.py` checks it.

## The three tables

Computed by `readtail.py`; re-computed by `scripts/hedge_tables.py` (eager
and width rows by the regularized incomplete beta `I_p(k, n - k + 1)`
inverted for `p` then for `t`, agreeing to 1e-6; delayed rows by a seeded
60,000-read simulation, agreeing to sampling error).

p99 of a 12-wide read in `T_s`, eager hedge, no cancellation:

| rho | s | r = 0 | r = 1 | r = 2 | r = 3 | r = 4 | best r |
|---|---|---|---|---|---|---|---|
| 0.3 | 0 | 10.12 | 6.57 | 5.25 | 4.52 | 4.05 | 4 |
| 0.5 | 0 | 14.17 | 9.68 | 8.18 | 7.53 | 7.30 | 4 |
| 0.7 | 0 | 23.62 | 18.36 | 18.60 | 22.59 | 36.48 | 1 |
| 0.8 | 0 | 35.43 | 33.28 | 51.14 | unstable | unstable | 1 |
| 0.85 | 0 | 47.24 | 56.05 | 409.14 | unstable | unstable | 0 |
| 0.3 | 0.02 | 45.34 | 9.68 | 6.02 | 4.94 | 4.34 | 4 |
| 0.5 | 0.02 | 63.47 | 14.26 | 9.40 | 8.23 | 7.82 | 4 |
| 0.7 | 0.02 | 105.78 | 27.05 | 21.36 | 24.70 | 39.08 | 2 |
| 0.8 | 0.02 | 158.67 | 49.02 | 58.73 | unstable | unstable | 1 |
| 0.85 | 0.02 | 211.56 | 82.56 | 469.83 | unstable | unstable | 1 |

(`m = 10` throughout.) The optimal eager `r` falls as load rises, and
node-local slowness keeps one hedge worth it almost to saturation.

Delayed hedge at the single-read p95:

| rho | s | r | p99 (exact) | p99 (seeded, 60,000) | load |
|---|---|---|---|---|---|
| 0.5 | 0 | 1 | 10.68 | 10.66 | 0.519 |
| 0.5 | 0.02 | 2 | 11.35 | 11.36 | 0.538 |
| 0.8 | 0 | 1 | 30.32 | 30.25 | 0.831 |
| 0.8 | 0.02 | 2 | 37.77 | 37.82 | 0.861 |

At 80 % load the delayed hedge beats every eager one (30.32 against 33.28
with healthy nodes; 37.77 against 49.02 with slow reads).

Width, `rho = 0.3`, `s = 0.02`, `m = 10`, eager `r = 1`:

| w | plain p99 | hedged load | hedged p99 |
|---|---|---|---|
| 1 | 10.70 | 3.90 | unstable |
| 2 | 19.77 | 1.95 | unstable |
| 4 | 29.65 | 0.975 | 261.45 |
| 8 | 39.55 | 0.4875 | 12.75 |
| 12 | 45.34 | 0.325 | 9.68 |

## The trace step

`get-wide` (step 11): a 128 MB shard touching all 12 data fragments of a
chunk placed on nodes 1 to 16, at an illustrative load of 0.5, with node 7
(where `placement()` puts data fragment 7) ten times slow. Plain p99 92.1
`T_s`; one parity read 14.06; the chosen option is four eager parity reads,
8.27 `T_s` at load 0.67 (about 5.5 s against 0.5 s at the disk estimate).
The GET of the 4 MB frame before it (step 10) touches one fragment and is
read plainly: a hedge would issue 13 reads for it and load every node 6.5
times over.

## Where the build differs from the spec

- **At 0.85 load with healthy nodes the twin hedges.** The spec asks that
  `plan_read(12)` return the plain read there. Every eager hedge does lose
  (56.05 against 47.24), but the delayed hedge with one parity read wins
  (43.72). Nothing beats the plain read from 0.9 on, which is what the test
  pins.
- **The frame is never hedged from 5 % load up, not at any load.** On a
  nearly idle cluster (under 5 %) even a one-fragment read gains from 16
  reads, because every node is still lightly loaded. A two-fragment read
  gains below about 12 % with slow reads. The spec's "never worth it" holds
  at every load the panel offers (10 % to 90 %).
- **The delayed hedge is exact**, where the spec had a seeded simulation in
  the engine; the simulation lives in the independent script. Its numbers
  differ from the spec's by sampling error (10.68 against 10.66).
- **The independent script is `DellObjectScale/scripts/hedge_tables.py`**,
  not `tools/objectscale_hedge_tables.py`, to keep the change inside the
  twin.
- **The trace step uses a named slow node**, the panel offers all three
  settings (none, 2 % of reads, node 7), and the tables use the mixture.
- **The delayed hedge is modelled for full-width reads only.**
- **The GET step's prose was corrected.** It said the 4 MB frame reads all
  12 data fragments; it reads the one it sits in. Its label, prose and lit
  nodes changed, and the tour's matching beat with it. Steps 0 to 9 are
  byte-identical (a test puts step 10's three old fields back and checks the
  pre-DCI-138 digest).
- **No DCI-050 entries.** That sweep covers physics apps with graded labs.
  The twin sweeps its own estimates instead (`rho`, `s`, `m` at x0.8 and
  x1.25 in `test_the_lessons_hold_when_an_estimate_moves`); `T_s` is the
  time unit and moves nothing.

## Risks, checked or stated

- **Shifted exponential.** With a fixed half of `T_s` (seek) and an
  exponential rest whose rate falls with load, the best `r` still falls as
  load rises; the width cut-off is load arithmetic and does not change
  (`test_the_qualitative_results_hold_for_a_shifted_exponential`).
- **Correlated slowness.** On the eight-node cluster, parity fragment 15
  sits on node 7 with data fragment 7, so a hedge that reads it reads the
  slow node again; on sixteen nodes the parity nodes are distinct. Slowness
  correlated by rack or enclosure would lengthen the plain read's tail and
  shrink the hedge's gain. The model assumes independence.
- **Decode cost.** A parity fragment that arrives in place of a data one
  must be decoded. At an estimated 2 to 5 GB/s per core for Reed-Solomon
  decode (Intel ISA-L class; not an ObjectScale figure), rebuilding one
  10.67 MB fragment costs 2 to 5 ms of CPU, under one `T_s` on disk and
  comparable to one on flash: on all-flash nodes decode time would eat part
  of the hedge's gain, and the model does not charge it.

## Sources

Read for this item (Dell Info Hub, both already cited by the twin):

- ObjectScale High Availability Design: parity is read only to re-create a
  missing data fragment; reconstruction is triggered by a drive not
  responding or a failed checksum. Partly read through a summary.
- ObjectScale Technical FAQ: 128 MB chunks of contiguous space; inline
  erasure coding at 128 MB and above; connection limits per node.

Not found: any statement that ObjectScale issues parity reads
speculatively, a read timeout or retry count for a slow (not failed)
fragment, per-node read throughput or latency, or that data fragments are
contiguous slices of the chunk (this twin's reading).
