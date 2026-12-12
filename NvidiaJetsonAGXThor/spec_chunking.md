# Deadline or buffer (DCI-203)

The default trace is one design: call the policy every tick and act on the
answer before the next. This file works out the chunked design and records
what was read about how GR00T executes chunks. The arithmetic is in
`backend/app/chunking.py`, served at `GET /api/chunking`, and worked a second
time by `tools/thor_chunk_tables.py`.

## What NVIDIA states (read December 11, 2026)

| Question | What was found | Where |
|---|---|---|
| Latency spread | E2E median 39.9 ms, mean 41.0 ± 1.8 ms, 20 timed calls after 5 warmups | Jetson AI Lab recipe |
| Chunk length | `action_horizon` 40 in the base model; the timed `libero_10` checkpoint's `libero_sim` action indices are 0 to 15, so it returns 16 | policy guide; the checkpoint's `processor_config.json` |
| Executed per call | `--execution-horizon`: 16 is the open-loop evaluation default, 8 is "common for real-time deployment"; the SO100 robot client defaults to 8 | policy guide; `eval_so100.py` |
| Action rate | LIBERO demonstration data is 20 fps; the real-robot guide recommends 30 FPS execution and the SO100 client sleeps 1/30 s per action | `libero_demo/meta/info.json`; deployment guide |
| How a client runs chunks | The guide's pseudo-code and the SO100 client are synchronous: get a chunk, execute it, ask again. The guide says asynchronous inference is supported and recommends it with real-time chunking, which it calls experimental and not wired into the policy client | deployment guide |

The twin keeps one action per 50 ms tick as its main case. It matches the
timed checkpoint's data rate and is an assumption for any other robot. A
chunk of 40 is the base model's; the buffer table also carries 16, and 30
actions a second.

## Model

Period T = 50 ms. W0 = 7.0 ms of non-inference work (tick 0.5, sense 2.0,
ingest 1.5, check 2.0, actuate 1.0). X is the model call, median 39.9 ms,
spread as X·exp(σZ) with Z standard normal (σ is an estimate). A call starts
every h ticks on the newest observation, 4.0 ms into its tick, and returns H
actions one tick apart. The chunk is usable after d = ⌈(4.0 + X + 2.0)/T⌉
ticks, and its first d actions are skipped.

## 1. A synchronous miss rate is a tail probability

A tick is missed when W0 + X > T, that is X > 43.0 ms. With X = m·exp(σZ),

    P(miss) = P(Z > ln(43.0/m)/σ) = 1 − Φ(ln(43.0/m)/σ).

At m = 39.9 and σ = 0.04 this is 3.07% (seed 203, 200,000 draws: 3.04%), one
tick in 33, 0.61 a second. For independent ticks, two in a row has
probability p², about 68 an hour at 20 Hz.

| σ | MAXN, 39.9 ms | 120W if GPU-bound, 45.34 ms |
|---|---|---|
| 0.02 | 0.009% | 99.6% |
| 0.04 | 3.07% | 90.8% |
| 0.08 | 17.5% | 74.6% |

NVIDIA's ± 1.8 ms on a mean of 41.0 would be σ ≈ 0.044. Its mean sits 1.1 ms
above its median, which one log-normal with that σ does not produce, so the
sample is skewed by some slow calls and σ is not measured by it.

### Correlated misses

Let each tick be cool or hot, a stationary two-state Markov chain with hot
share q and lag-1 state correlation r. Miss probabilities are p_c and p_h.
The stationary miss rate is p = (1−q)p_c + q·p_h, independent of r. For two
successive ticks P(hot, hot) = q² + r·q(1−q), so

    P2 = P(miss, miss) = p² + r·q(1−q)(p_h − p_c)².

A run of misses starts where a miss follows a non-miss, with probability
p − P2 per tick, so the mean run length is exactly p/(p − P2). It rises with
r. Positive correlation (a warm module, a cluttered scene) leaves the number
of missed ticks alone and bunches them into longer runs.

With q = 0.1, hot inference 7.5% slower and σ = 0.04 (all illustrative),
p = 7.5%:

| r | mean run, ticks | pairs of misses per hour |
|---|---|---|
| 0 | 1.08 | 407 |
| 0.9 | 1.40 | 1,558 |
| 0.99 | 1.45 | 1,673 |

## 2. The buffer, and when it runs dry

When a call starts, the chunk in use has H − h actions left (its own call
started h ticks earlier). It runs dry if the new chunk is not ready in that
time:

    4.0 + X + 2.0 > (H − h)·T.

At the median, H = 40 and T = 50 ms, this holds for no h ≤ 38 in any power
mode (39 at 39.9 ms). Under a log-normal spread "never" is not exact: the
probability per call is 1 − Φ(ln(((H−h)T − 6)/m)/σ). At 70 W (m = 65.0) and
σ = 0.08 it is about 2 in a million at h = 38, 4.6 standard deviations out,
and more than 42 standard deviations out at h = 2.

So at small h the binding condition is throughput: calls must not overlap,
h·T > 4.0 + X. h = 1 needs X < 46 ms. The GPU-bound 120W reading passes that
at its median by 0.66 ms and fails it on 36% of calls at σ = 0.04.

| chunk, rate | longest h at 39.9 ms | longest h at 70W |
|---|---|---|
| 40, 20/s | 39 | 38 |
| 16, 20/s | 15 | 14 |
| 40, 30/s | 38 | 37 |
| 16, 30/s | 14 | 13 |

### A heavier tail

One log-normal understates stalls. If one call in 1,000 takes 2,000 ms
longer, the buffer runs dry on those calls for any h ≥ 1: the probability
per call is 0.001 where the log-normal said less than 1e-100. The very small
underrun figures are a property of the assumed distribution.

## 3. Power falls as 1/h toward a floor

Over one interval of h ticks, with E_o = 396.5 mJ of non-inference work per
tick, E_x = 4,550.4 mJ per call and 42 W of idle draw for the rest,

    P(h) = [h·E_o + E_x + (h·(T − W0) − X)·42 W] / (h·T)
         = [E_o + (T − W0)·42 W] / T  +  (E_x − X·42 W) / (h·T)
         = 44.05 W + 57.49 W / h.

101.54 W at h = 1, 72.80 at 2, 58.42 at 4, 47.64 at 16. Mean observation age
is d·T + (h−1)·T/2, so each doubling of h adds h·T/2 of age: 25 ms from 1 to
2, 50 ms from 2 to 4, 100 ms from 4 to 8.

## 120W

The default is the twin's cap model, as in the power table: 39.9 ms, because
no stage draws more than 120 W. The second reading scales the two inference
stages by 1,575/1,386 (45.34 ms) and leaves their watts, so its energy and
power (109.4 W at h = 1, 76.7 at h = 2) are upper estimates. At h = 1 the
check and actuate of one tick overlap the next call by 2.3 ms; the formula
takes one idle baseline back out of the overlap.

## Not modelled

The cost of acting on an old observation, blending between chunks (real-time
chunking), sensing and ingest skipped on ticks with no call, and any
closed-loop task success.
