# DCI-293 The price of per-packet spraying in DellPowerSwitchSN6000: the receiver cannot tell a lost frame from a late one, so it waits a reorder timeout that the slowest path's queue sets (about 0.4 µs when the fabric is balanced, about 12 µs while spine 1's link sits at 98 %, and at least one PFC pause), and that wait, not the loss rate alone, decides whether the gray link costs 0.6 % or 60 %

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** XL, **Deep reasoning** (~400k to 700k tokens)
- **Added:** 2026-12-14

## Summary

DellPowerSwitchSN6000 says, correctly, that adaptive routing "sprays the
job's packets" across every equal-cost uplink, and its gray-link trace
charges the whole fabric the go-back-N goodput of the sick member: 17 Tb/s
instead of 29, an all-reduce of 205 ms instead of 120. Its README adds that
"under selective repeat the same loss would cost about 0.6 %, not 40 %".

Both numbers assume the receiver knows at once that a frame is lost. With
per-packet spraying it cannot. Frames of one flow take different spines
and queue behind different traffic, so they arrive out of order all the
time; a gap in the packet sequence numbers (PSNs) is normally just a frame
still in flight on a slower path. The receiving NIC must wait a **reorder
timeout** `T` before it treats a gap as a loss. Set `T` too short and late
frames trigger spurious retransmissions; set it long and every real loss
costs `T` more, and the sender needs window (and the receiver needs PSN
tracking) to cover it.

This item builds that model from queueing first principles, on the twin's
own numbers, and shows three results the trace cannot show today:

1. **The fabric's own congestion sets `T`.** On the balanced steps the
   path skew is sub-microsecond (`T ≈ 0.4 µs` keeps spurious retransmits
   under 1 in 1,000 frames). While spine 1's downlink is at 98 % it is
   about **7 µs at 1 in 1,000 and 12 µs at 1 in 100,000**, and any PFC
   pause on the slow path adds its whole duration.
2. **Go-back-N with spraying is worse than the twin says.** With a 12 µs
   timeout the gray link's goodput falls from the twin's 0.59 to **about
   0.30**.
3. **Selective repeat is only "0.6 %" if the window covers the wait.**
   At the twin's 122 frames in flight, a selective-repeat sender with a
   244-frame window keeps 96 % of the link at `T = 0.25 µs`, but 38 % at
   `T = 12 µs`; it needs about 530 frames of window, and the receiver a
   67-byte PSN bitmap per queue pair, to get back to 99.4 %.

The lesson for the twin is that **spraying, reorder tolerance, loss
recovery and congestion are one design, not four features**: the timeout
that makes spraying safe under congestion is the same timeout that makes a
gray link expensive.

## Motivation

- The twin's current coupling (README, "Counts from margins") is honest
  that it is an approximation; this item replaces the approximation with a
  model and keeps the old number as its `T → 0` limit.
- It answers a question an operator really asks about Spectrum-X-style
  fabrics: why do NICs that support out-of-order placement still ship with
  a reorder or loss-detection timer, and what should it be?
- No item in this catalog covers it. DCI-048 models ECMP collisions (flows
  pinned, no reordering); DCI-038 models DCQCN and PFC as fluid queues;
  DCI-033 models the gray link's physics up to the frame loss ratio; DCI-109
  decides drain-or-keep on goodput. None models what happens between a
  frame's loss and its recovery under spraying. `future_enhancements/` and
  `TWIN_IMPROVEMENTS.md` have no reorder, PSN or loss-detection item.

## Current state (add-ai-factory-twins, head `5f368ec`)

- `DellPowerSwitchSN6000/backend/app/engine.py`: four leaves, two spines,
  `HOT_LINK = "leaf-l2:spine-s1"`; steps 6 to 7 go 98 % at 24 Tb/s to 71 %
  at 31 Tb/s with 40 PFC pauses a second on step 6.
- `DellPowerSwitchSN6000/backend/app/scenarios.py` (gray link): margins
  +1.5, +0.5 and −1.25 dB; at −1.25 dB the frame loss ratio is about
  5.6e-3, about 124,000 uncorrectable codewords a second, and the blind
  steps' fabric is `round(29 × goodput_gbn(−1.25 dB))` = 17 Tb/s. The port
  is eight 100 Gb/s lanes, 4,158-byte frames, 122 frames in flight. This
  module imports `twinkit.linkphy`, which is missing from `15ddf9c5`
  (DCI-109, DCI-234), so the gray trace does not run on the branch today.
- `PhysicsFabric/MODEL.md` documents `goodput_gbn` as
  `(1 − p) / (1 + p·W)`: at p = 5.6e-3 and W = 122 that is 0.591.
- No field, constant or test mentions reordering, PSNs or a loss-detection
  timeout anywhere on either branch.

## Model

### Notation (all from the twin unless marked)

| Symbol | Meaning | Value |
|---|---|---|
| C | port rate | 800 Gb/s |
| F | frame | 4,158 B |
| τ = 8F/C | frame time | 41.58 ns |
| W | frames in flight (BDP) | 122, so RTT = W·τ = 5.07 µs |
| p | frame loss on the gray member | 5.6e-3 at −1.25 dB |
| ρ_k | load on path k's bottleneck queue | from the trace (and DCI-291's per-link split) |
| λ_P, D | PFC pause rate and duration on a path | 40 /s on step 6 (twin); D estimate, ≤ 41.9 µs (65,535 quanta × 512 bit times at 800 Gb/s) |
| W_max | sender's selective-repeat window | estimate, 244 and 512 frames shown |

### 1. The path delay distribution

Each spine path adds a fixed part (cables, two switch traversals, FEC
latency; equal on both spines and cancelling in the skew) and a waiting
time at its bottleneck queue. For a work-conserving queue of fixed-size
frames with Poisson-like arrivals (M/D/1), the mean wait is

```
E[W_k] = ρ_k τ / (2 (1 − ρ_k))
```

and in heavy traffic the waiting time is well approximated by an atom at
zero of mass 1 − ρ_k and an exponential tail:

```
P(W_k > t) ≈ ρ_k · exp(−t / m_k),     m_k = E[W_k] / ρ_k = τ / (2 (1 − ρ_k))
```

(Kingman's heavy-traffic limit; at ρ = 0.98 the conditional mean is
m = 1.04 µs, at 0.71 it is 72 ns, at 0.41 it is 35 ns.) The first build
must check this approximation against an event-driven simulation of the
same queue (step 2 below); if the tail is off by more than 20 % at 1e-5,
replace it with the exact M/D/1 distribution (Crommelin's series).

PFC adds a second component: with pauses of duration D arriving at rate
λ_P, a frame sent at a random time lands in a pause with probability
λ_P·D and then waits a further uniform share of D. So

```
P(W_k > t) ≈ ρ_k e^{−t/m_k} + λ_P · max(0, D − t)            (t ≥ 0)
```

### 2. The skew between two paths

A sprayed flow puts consecutive frames on different paths. Frame j+1 on
the fast path overtakes frame j on the slow path when the skew
X = W_slow − W_fast exceeds the gap between their sending times (one frame
time; ignored, conservative). For independent paths with the tails above,

```
P(X > t) = ρ_s e^{−t/m_s} · [ (1 − ρ_f) + ρ_f / (1 + m_f/m_s) ]  + pause term
```

Without pauses this gives (heavy-traffic tails):

| Step | Slow / fast path load | 1e-3 | 1e-4 | 1e-5 | 1e-6 |
|---|---|---|---|---|---|
| 6 congestion | 98 % / 44 % | 7.14 µs | 9.54 µs | 11.93 µs | 14.32 µs |
| 7 reroute | 71 % / 71 % | 0.44 µs | 0.60 µs | 0.77 µs | 0.93 µs |
| 8 steady | 68 % / 64 % | 0.40 µs | 0.55 µs | 0.70 µs | 0.85 µs |
| gray blind | 41 % / 41 % | 0.20 µs | 0.29 µs | 0.37 µs | 0.45 µs |

With pauses on step 6, the time paused is λ_P·D: 8e-5 for D = 2 µs,
2e-4 for 5 µs, 1.7e-3 at the 41.9 µs maximum. Every one of those is above
1e-5, so **at any tail target below the paused fraction the timeout must
exceed the pause itself**: a fabric that relies on PFC must set `T > D`.

### 3. Choosing the timeout

Let n be a flow's frame rate and half its frames take the slow path. With
an exponential tail the expected cost per second of a timeout T is

```
J(T) = (n/2) · ρ' e^{−T/m} · c_s  +  L · c_L(T)
```

where ρ' is the bracketed tail mass above, c_s the cost of a spurious
retransmission (one frame time τ under selective repeat; the whole window
W·τ under go-back-N), L the true loss rate, and c_L(T) = T + RTT the time a
real loss stays outstanding. Setting dJ/dT = 0:

```
T* = m · ln( n ρ' c_s / (2 m L) )            (if the argument exceeds 1; else T* = 0)
```

so the best timeout grows with the slow path's tail length m (set by its
load), only logarithmically with the traffic, and falls as true losses
become common. In practice a NIC cannot retune per microsecond, so the twin
reports both T* per step and the cost of a fixed T chosen for the worst
step (the operator's real choice).

### 4. What a loss then costs

**Go-back-N.** The receiver discards out-of-order frames, so with spraying
it must also hold off its NAK for T. Each loss then wastes the window plus
the wait:

```
goodput_GBN(T) = (1 − p) / (1 + p (W + T/τ))
```

T = 0 gives the twin's 0.591. With T = 0.25 µs (enough on the gray steps)
it is 0.579; with T = 12 µs (needed if the same NIC must also ride out step
6's skew) it is **0.301**; with T = 42 µs (one maximal pause) 0.135.

**Selective repeat.** Only the lost frame is resent, but it stays
unacknowledged for about T + RTT, so the sender's window must stretch from
W to W + (T + RTT)/τ to keep the link busy. With a window cap W_max,

```
goodput_SR(T) = (1 − p) / (1 + p · max(0, W + (T + RTT)/τ − W_max))
```

| T | Window needed | PSN bitmap | GBN | SR, W_max 244 | SR, 512 | SR, 1,024 |
|---|---|---|---|---|---|---|
| 0.25 µs | 250 | 31 B | 0.579 | 0.962 | 0.994 | 0.994 |
| 1.00 µs | 268 | 34 B | 0.547 | 0.876 | 0.994 | 0.994 |
| 7.2 µs | 417 | 52 B | 0.375 | 0.505 | 0.994 | 0.994 |
| 12.0 µs | 533 | 67 B | 0.301 | 0.380 | 0.892 | 0.994 |
| 42 µs | 1,254 | 157 B | 0.135 | 0.149 | 0.193 | 0.435 |

The receiver does not need a byte buffer for this: RDMA writes carry their
target address, so out-of-order frames can be placed directly into memory,
and the NIC only tracks which PSNs have arrived. A 533-frame window is a
67-byte bitmap per queue pair, against 1.6 MB of memory if the same wait had
to be buffered at 800 Gb/s. That is why spraying is practical for RDMA, and
why the window, not the memory, is the limit to show.

### 5. Back to the all-reduce

The twin turns goodput into collective time already (`collectiveMs`). The
model adds the per-step latency of recovery: a collective step that moves k
frames over the gray member contains at least one loss with probability
1 − (1 − p)^k (30 % for 64 frames, 76 % for 256, over 99 % for 1,024), and
each such step waits one recovery of T + RTT. The twin reports both parts,
bandwidth (goodput) and latency (recoveries per step × (T + RTT)), so the
reader sees which one dominates for each policy.

## Data model

New module `twinkit/spray.py` (pure, typed, unit-tested):

```python
@dataclass(frozen=True)
class PathLoad:
    rho: float              # bottleneck load, 0..1
    pause_rate_hz: float = 0.0
    pause_s: float = 0.0

def wait_tail(t_s: float, path: PathLoad, frame_s: float) -> float
def skew_tail(t_s: float, slow: PathLoad, fast: PathLoad, frame_s: float) -> float
def skew_quantile(p: float, slow: PathLoad, fast: PathLoad, frame_s: float) -> float
def best_timeout(n_fps: float, loss_fps: float, slow: PathLoad, fast: PathLoad,
                 frame_s: float, spurious_cost_s: float) -> float
def goodput_gbn(p: float, window: int, timeout_s: float, frame_s: float) -> float
def goodput_sr(p: float, window: int, window_max: int, timeout_s: float,
               rtt_s: float, frame_s: float) -> float
def bitmap_bytes(window_frames: int) -> int
```

`FabricState` (DellPowerSwitchSN6000) gains defaulted fields:
`nic_policy: Literal["gbn", "sr"] = "gbn"`, `reorder_timeout_us: float |
None`, `skew_p1e5_us: float | None`, `spurious_retx_per_sec: int = 0`,
`recovery_us_per_step: float | None`, `sr_window_needed: int | None`. A
`ScenarioOptions` (query string) carries `policy`, `timeout_us` (or
`"auto"` for T*), `window_max` and `pause_us`, with defaults that reproduce
today's numbers exactly (`policy = gbn`, `timeout = 0`).

## Algorithm (per traffic step)

1. Take each spine path's bottleneck load: from DCI-291's
   `link_load_percent` when it lands, else from `peak_link_percent` for
   the hot path and the trace's "room" for the other (documented
   fallback).
2. Build `PathLoad`s; add step 6's 40 pauses/s with `pause_us` on the
   paths into spine 1.
3. Compute `skew_quantile` at 1e-3 and 1e-5; compute `best_timeout` with
   the step's loss rate (0 on healthy steps, the gray link's p × frames/s on
   blind steps); choose T by the option (`auto`, or a fixed value applied
   to every step).
4. Compute goodput by policy and window; multiply into `fabric_tbps` the
   same way the gray trace does now; compute recoveries per collective step
   and add them to `collectiveMs`.
5. Emit the fields; the healthy trace with default options is unchanged
   (hash test).

## Implementation steps

1. Read: Kingman's heavy-traffic approximation and the M/D/1 waiting-time
   distribution (a queueing text); IEEE 802.1Qbb for the pause quanta;
   the InfiniBand/RoCE specification's PSN and NAK rules; NVIDIA's
   Spectrum-X and ConnectX-8/BlueField-3 material on adaptive routing and
   out-of-order placement (what is public about the reorder timer); one
   paper on packet spraying with RDMA (for example on IRN, "Revisiting
   Network Support for RDMA", SIGCOMM 2018). Record each in
   `PhysicsFabric/MODEL.md` or the twin's `sources.json`. Every NIC value
   not found stays an estimate.
2. Write `twinkit/spray.py` and a seeded event-driven check
   (`tools/spray_check.py`, two FIFO queues of fixed frames with Poisson
   arrivals and a sprayed flow) that compares simulated skew quantiles to
   `skew_quantile` at the four load pairs above; pin the agreement.
3. Pin the tables in this spec in tests (skew table within 5 %, goodput
   table within 0.005, T* closed form against a numerical minimiser).
4. Commit the missing `twinkit/linkphy.py` (DCI-109) so the gray trace
   runs, then add the fields and options to both SN6000 traces, with the
   hash test on defaults.
5. Add a counters row ("reorder wait") and a small panel: skew tail on a
   log axis with T marked, and the GBN/SR goodput curves against T for the
   current window.
6. Update the README's "Counts from margins" paragraph: the 0.6 % and 40 %
   become the T → 0 limits, and the new defaults say which T the trace
   assumes.

## Acceptance criteria

- With default options both SN6000 traces are byte-identical to today's
  (the gray one once `linkphy.py` is committed).
- `skew_quantile(1e-5)` on step 6 (98 % / 44 %) is 11.9 ± 0.6 µs, and on
  step 7 0.77 ± 0.05 µs; the event simulation agrees within 20 %.
- `goodput_gbn(5.6e-3, 122, 12 µs)` is 0.301 ± 0.005; `goodput_sr` with
  W_max 244 at 12 µs is 0.38 ± 0.01 and with W_max 1,024 is 0.994.
- With `pause_us = 5` on step 6 the 1e-5 timeout is at least 5 µs.
- The panel shows the user which of bandwidth or recovery latency
  dominates `collectiveMs` for the chosen policy.

## Effort estimate

**XL, 3 to 5 days, Deep reasoning (~400k to 700k tokens).** The closed
forms are short, but each rests on an approximation that must be checked
(heavy-traffic tails, independence of the two paths, the pause term, the
window rule), the event simulation must be written and validated, and the
NIC behaviour has to be read carefully from sparse public material. The
gray trace's missing module is a prerequisite.

## Risks

- **NIC internals are not public.** The reorder or loss-detection timer,
  window caps and whether a NIC uses go-back-N or selective repeat under
  spraying vary by product and firmware. Everything NIC-side must be an
  option with the uncertainty shown, not a claim about ConnectX-8.
- **Independence.** The two paths share senders, so their queues are
  correlated; the event simulation is there to measure how much that
  matters.
- **The trace is illustrative.** The loads are the trace's own chosen
  numbers; the model makes them consistent, not measured.
- **Scope creep into PhysicsFabric.** The same model fits PhysicsFabric's
  gray link; port it there only as a follow-up item.

## Status history

- 2026-12-14: Proposed (00:00 ET slot). Numbers computed with a scratch
  script from the closed forms above and the twin's constants (800 Gb/s,
  4,158-byte frames, 122 frames in flight, p = 5.6e-3); loads from the
  SN6000 trace and DCI-291's per-link split (estimates).
- 2026-12-15: Approved by John. He wrote "approve all DCI that has not
  been implemented yet" in the channel at 02:27 UTC on 2026-12-16 (21:27 ET
  on 2026-12-15), covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
