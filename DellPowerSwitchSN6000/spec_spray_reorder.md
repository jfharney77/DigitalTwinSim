# What per-packet spraying costs the receiver (DCI-293)

What `twinkit/spray.py` and `backend/app/reorder.py` compute, why, what was
read for it, and where it differs from the catalog spec it was built from.
Every table here is produced by `tools/spray_check.py`, which shares no code
with either module; `twinkit/tests/test_spray.py` and
`backend/tests/test_reorder.py` compare them.

    python3 tools/spray_check.py            # every table, about 80 s
    python3 tools/spray_check.py --quick    # the exact tables only

Nothing in this item touches the engine or a trace. It is served on its own
route, `GET /api/spray`, and drawn in the "Reorder wait" panel beside the
telemetry. Its default case (go-back-N, no wait) returns the gray-link trace's
17 Tb/s and 205 ms on every step: that trace is this model's T = 0 limit.

## 1. The setting

Adaptive routing sprays one flow's frames over both spines (NVIDIA's Cumulus
Linux page: the switch "forwards packets to the less loaded path on a per
packet basis"). Frames of one flow then queue behind different traffic and
arrive out of order. A gap in the packet sequence numbers is usually a frame
still in flight on the slower path, so the receiver waits a reorder timeout T
before it treats the gap as a loss. Too short and late frames are resent for
nothing; too long and every real loss costs T more.

The twin's numbers: an 800 Gb/s port, 4,158-byte frames, so one frame time is
τ = 41.58 ns; 122 frames in flight, so a round trip is 5.07 µs; the gray
member loses p = 5.56e-3 of its frames at -1.25 dB (`twinkit.linkphy`; the
catalog spec rounds this to 5.6e-3).

## 2. One path's wait

Each path's bottleneck is taken as a FIFO queue of fixed-size frames with
Poisson arrivals at load ρ (M/D/1). Its mean wait is ρτ / (2(1 - ρ)).

The catalog spec proposed Kingman's heavy-traffic tail,
P(W > t) ≈ ρ exp(-t/m) with m = τ / (2(1 - ρ)), and asked that it be replaced
if it was more than 20 % off at 1e-5. It is, at the lighter loads, so the
module offers both and the twin uses the exact one:

    exact:  P(W > t) ~ C exp(-θ t),   x = θτ the positive root of ρ(e^x - 1) = x,
            C = (1 - ρ) / (ρ e^x - 1)
    heavy:  C = ρ,  1/θ = τ / (2(1 - ρ))

The exact form is the Cramér-Lundberg asymptote of the M/D/1 wait. Against
Crommelin's series (summed in 120-digit decimal arithmetic in the tool) it is
within 2 % at two frame times and within 0.2 % from five.

| Load | 1/θ exact | 1/θ heavy | C exact | C heavy |
|---|---|---|---|---|
| 98 % | 1,032 ns | 1,040 ns | 0.973 | 0.98 |
| 71 % | 64.1 ns | 71.7 ns | 0.804 | 0.71 |
| 41 % | 26.3 ns | 35.2 ns | 0.596 | 0.41 |

A PFC pause of length D arriving λ times a second adds λ · max(0, D - t): a
frame sent at a random moment lands in a pause with probability λD and waits
a uniform share of it.

## 3. The skew between two paths

The skew X = W_slow - W_fast exceeds t when the slow wait exceeds t plus the
fast wait. Averaging the slow tail over the fast wait's distribution gives

    P(X > t) ~ C_s exp(-θ_s t) · E[exp(-θ_s W_fast)]

and the last factor is the fast queue's Laplace transform at θ_s, closed form
by Pollaczek-Khinchine: (1 - ρ_f) s τ / (s τ - ρ_f (1 - e^{-sτ})). (The heavy
model uses the spec's bracket, an atom at zero plus an exponential.) The frame
time between two sends is ignored and the slow path's pause term is added
whole; both err long.

The timeout that keeps late frames below a target, in µs. Exact rows are the
tool's numeric convolution of two Crommelin distributions; `twinkit.spray`
agrees to three figures.

| Step | Slow / fast load | 1e-3 | 1e-4 | 1e-5 | 1e-6 | heavy 1e-5 (spec) | heavy / exact |
|---|---|---|---|---|---|---|---|
| congestion | 98 % / 44 % | 7.10 | 9.48 | 11.86 | 14.24 | 11.93 | 1.006 |
| reroute | 71 % / 71 % | 0.396 | 0.544 | 0.691 | 0.838 | 0.77 | 1.11 |
| steady | 68 % / 64 % | 0.357 | 0.489 | 0.621 | 0.752 | 0.70 | 1.13 |
| gray blind | 41 % / 41 % | 0.160 | 0.221 | 0.282 | 0.342 | 0.37 | 1.30 |

A seeded event simulation (two Lindley queues, a probe sampling both, seed
293, 40 million frames at 98 % and 6 million elsewhere) gives, for the share
of probes later than 1e-2 / 1e-3 / 1e-4:

| Step | Simulated, µs | Exact, 1e-3 |
|---|---|---|
| congestion | 4.70 / 7.30 / 10.04 | 7.10 |
| reroute | 0.250 / 0.401 / 0.561 | 0.396 |
| steady | 0.225 / 0.358 / 0.490 | 0.357 |
| gray blind | 0.100 / 0.160 / 0.221 | 0.160 |

**Independence.** The two queues are taken as independent. Dealing one
Poisson stream to the two queues in turn ties them together, and the same
simulation then gives 0.056 / 0.092 / 0.127 µs at 71 % / 71 %: about a
quarter of the independent figure. Independence errs long, which is the safe
direction for a timeout.

**Pauses.** With 40 pauses a second on the slow path at 98 % / 44 %, the 1e-5
timeout is 11.86 µs for a 2 µs or 5 µs pause (the queue's own tail is already
longer), 19.75 µs for a 20 µs pause and 41.65 µs for the longest pause one
frame can ask for (65,535 quanta of 512 bit times, 41.94 µs at 800 Gb/s). The
rule is T ≥ D - target/λ once D outlasts the queue's tail. The spec's
sentence "a fabric that relies on PFC must set T > D" holds for a pause longer
than the queue tail, not for every pause.

## 4. The best timeout

With n frames a second on the pair, half on the slow path, L true losses a
second and a spurious resend costing c_s,

    J(T) = (n/2) C' exp(-T/m) c_s + L (T + RTT),     T* = m ln(n C' c_s / (2 m L))

where C' and m are the skew tail's prefactor and decay. c_s is the window
(122 frame times) under go-back-N and one frame under selective repeat. On the
gray blind steps T* is 0.25 µs (go-back-N) and 0.13 µs (selective repeat). On
a clean link L is about 1e-21 a second and T* runs to tens of microseconds:
with nothing lost, nothing weighs against waiting. The tests check the closed
form against a golden-section search.

## 5. What a loss then costs

**Go-back-N.** The receiver discards what follows a gap and holds its NAK for
T, so a loss wastes the window and the wait:

    goodput = (1 - p) / (1 + p (W + T/τ))

A slot-by-slot sender in the tool agrees to three figures.

**Selective repeat.** A lost frame stays unacknowledged for R = 2W + T/τ
frame times, so the sender needs W + (T + RTT)/τ frames of window to keep
sending. With a cap W_max it stalls E = W + (T + RTT)/τ - W_max frame times.
The catalog spec charges every loss that stall, (1 - p)/(1 + pE). That is
right only when losses are further apart than a window. Here they are not
(p W_max is 1.4 at 244 frames), and one stall covers every loss in the W_max
frames behind the one that caused it: frame j + W_max may not leave before
frame j's send time plus R, and a stall inserted for j already delays every
frame after it. Stalls are a renewal process with a cycle of W_max + 1/p
frames:

    goodput = 1 / (1/(1 - p) + p E / (1 + p W_max))

At p = 5.6e-3 (the spec's rounding), spec form / renewal form / simulated
sender (2 million slots, seed 293):

| T | Window needed | GBN | SR, cap 244 | SR, cap 512 | SR, cap 1,024 |
|---|---|---|---|---|---|
| 0.25 µs | 251 | 0.579 | 0.962 / 0.981 / 0.981 | 0.994 | 0.994 |
| 1.0 µs | 269 | 0.547 | 0.876 / 0.941 / 0.940 | 0.994 | 0.994 |
| 7.2 µs | 418 | 0.375 | 0.505 / 0.707 / 0.704 | 0.994 / 0.994 / 0.988 | 0.994 |
| 12.0 µs | 533 | 0.301 | 0.380 / 0.592 / 0.587 | 0.892 / 0.966 / 0.957 | 0.994 |
| 42 µs | 1,255 | 0.135 | 0.149 / 0.294 / 0.292 | 0.193 / 0.481 / 0.473 | 0.435 / 0.835 / 0.821 |

The renewal form is within 0.015 of the simulated sender everywhere; the
remaining gap is retransmissions that are lost again, which the form ignores.

The receiver needs no byte buffer for the wait: an RDMA write carries its
address, so a frame out of order can be placed and only its PSN tracked (the
IRN paper's design keeps such a bitmap). 533 frames is a 67-byte bitmap,
against about 1.7 MB if the same 17 µs had to be buffered at 800 Gb/s.

**One message.** For a message of k frames over the slow member (k = 256, an
estimate) the panel splits the cost in two. Under go-back-N both parts are in
the goodput: kτ p (1 + W)/(1 - p) resending the window and kτ p (T/τ)/(1 - p)
waiting, and whichever is larger is named. Under selective repeat the resent
frames are kτ p/(1 - p), and the wait is the larger of the window stall and
the tail wait, P(any of k lost) × (T + RTT); the part of that wait the
goodput does not already hold is added to the all-reduce time. With no wait
at all, selective repeat keeps 99.4 % of the rate and still takes 36 % longer
over a 256-frame message, because three messages in four lose a frame and
wait a round trip for it.

## 6. On the twin's own steps

`reorder.py` feeds the model the leaf-2 pair from `linkloads.py` (DCI-291) on
the healthy trace, and on the gray trace 68 % / 64 % while the link is clean,
the trace's 41 % peak on both members while it is erring (the gray trace has
no per-link split) and nothing once traffic is steered off: with one uplink
left, nothing can overtake.

| Step | Loads | 1e-5 timeout |
|---|---|---|
| collective | 62 / 34 | 0.52 µs |
| congestion | 98 / 44 | 11.86 µs |
| reroute | 71 / 71 | 0.69 µs |
| steady | 68 / 64 | 0.62 µs |
| gray blind | 41 / 41 | 0.28 µs |

On the gray blind steps, at the engine's p = 5.56e-3:

| Choice | Reorder wait | Share of link | Fabric | All-reduce |
|---|---|---|---|---|
| go-back-N, no wait (the trace) | 0 | 59.2 % | 17 Tb/s | 205 ms |
| go-back-N, best for the step | 0.25 µs | 58.0 % | 17 Tb/s | 205 ms |
| go-back-N, sized for congestion | 11.86 µs | 30.5 % | 9 Tb/s | 387 ms |
| go-back-N, sized for the longest pause | 41.7 µs | 13.6 % | 4 Tb/s | |
| selective, cap 244, sized for congestion | 11.86 µs | 59.6 % | 17 Tb/s | 270 ms |
| selective, cap 512, sized for congestion | 11.86 µs | 97.0 % | 28 Tb/s | 267 ms |
| selective, cap 1,024, sized for congestion | 11.86 µs | 99.4 % | 29 Tb/s | |

## 7. What was read, and what is an estimate

Read on 2026-12-19:

| Source | What it settled |
|---|---|
| Mittal et al., "Revisiting Network Support for RDMA" (arXiv 1806.08159, PDF) | Go-back-N: the receiver discards an out-of-order packet and NACKs; the sender resends everything after the last acknowledged packet. IRN's selective retransmission keeps out-of-order packets, tracks them in a bitmap, and bounds in-flight packets by the bandwidth-delay product |
| NVIDIA Cumulus Linux 5.14, Equal Cost Multipath Load Sharing | Adaptive routing forwards "to the less loaded path on a per packet basis"; the page also says the Spectrum-4 switch does not support adaptive routing on 800G links |
| Wikipedia, M/D/1 queue | Mean wait ρ / (2μ(1 - ρ)) |
| Wikipedia, Pollaczek-Khinchine formula | The waiting-time transform (1 - ρ)s / (s - λ(1 - g(s))) |
| Wikipedia, Ethernet flow control | Pause time is a 16-bit count, 0 to 65,535, of quanta of 512 bit times |

Not read: IEEE 802.1Qbb itself (the pause quantum is quoted from the
Wikipedia page), the InfiniBand specification's PSN and NAK rules (quoted
from the IRN paper's summary), and Kingman's paper.

Not found on any public page read: a reorder or loss-detection timer for a
named NIC, a window cap, or which recovery a shipping NIC uses under
spraying. The page for BlueField-3 RoCE that was tried returned 404. So the
timeout, the window cap (244, 512, 1,024) and the policy are options in the
panel, and nothing here is a claim about ConnectX-8, BlueField-3 or
Spectrum-X.

Estimates: the pause lengths offered (0, 5 µs, the 41.94 µs maximum), the
256-frame message, the per-link loads (DCI-291), the trace's 40 pauses a
second, and the M/D/1 model itself (Poisson arrivals of fixed frames).

## 8. Differences from the catalog spec

| Spec | Built | Why |
|---|---|---|
| Heavy-traffic tail, replace if more than 20 % off at 1e-5 | Exact M/D/1 asymptote is the default; `model="heavy"` kept and pinned | Heavy is 0.6 % long at 98 / 44, 11 % at 71 / 71, 13 % at 68 / 64 and 30 % at 41 / 41 |
| Step 7 timeout 0.77 ± 0.05 µs (acceptance) | 0.691 µs; 0.77 pinned against the heavy model | Same |
| Balanced fabric "about 0.4 µs" at 1 in 1,000 | 0.36 to 0.40 µs | Same |
| Gray blind 0.20 / 0.37 µs | 0.16 / 0.28 µs | Same |
| Selective repeat (1 - p)/(1 + pE): 0.38 at 12 µs and a 244-frame cap, 0.892 at 512 | 0.592 and 0.966 (simulated 0.587 and 0.957); the spec's form kept as `goodput_sr_sparse` and its table pinned | Overlapping losses share one stall (section 5) |
| "38 % at T = 12 µs" in the summary | About 59 % | Same |
| Window needed 250, 268, 417, 533, 1,254; 31-byte bitmap at 0.25 µs | 251, 269, 418, 533, 1,255; 32 bytes | The need is 250.1 frames and a window is whole frames, so it is rounded up |
| p = 5.6e-3 | 5.561e-3 in the twin (5.6e-3 in the tool's tables) | The engine's own frame loss ratio; go-back-N at the congestion timeout is 0.305, the spec's 0.301 is at its rounded p and 12.0 µs |
| 1.6 MB if buffered | 1.7 MB | (12 + 5.07) µs at 800 Gb/s is 1.71 MB |
| With a 5 µs pause the 1e-5 timeout is at least 5 µs | True and vacuous: it is 11.86 µs with or without the pause | The queue's tail is already longer; a pause shows once it outlasts that |
| New fields on `FabricState`, options on `/api/fabric` | A new route, `GET /api/spray`, with the options as preset cases and one optional custom case | Both traces and their goldens stay byte-identical; a hosted copy with no backend serves the presets from snapshots |
| `timeout = 0` default reproduces today's numbers | Yes: "none" is the trace's case, and spurious resends are not counted there | At T = 0 with spraying nearly half of all frames would look lost; the old trace assumed a receiver told at once |
| `"auto"` is T* | Yes, per step and policy; "fixed" is the congestion step's 1e-5 timeout | The spec's "fixed T chosen for the worst step" |
| `fabric_tbps` from the loss goodput alone | From the goodput with spurious resends charged as well | They are a real cost at any T above zero; the two differ by under 1 % at the presets |
| Recoveries per step added to `collectiveMs` | Added under selective repeat only | Under go-back-N the recovery time is the goodput loss, so adding it would count it twice |
| Commit the missing `twinkit/linkphy.py` | Nothing to do | It is in the tree |
| Skew-tail panel and goodput curves | Built, in the Reorder wait panel | |
| README "Counts from margins" paragraph | Updated | |
| Port to PhysicsFabric | Not done | The spec leaves it to a follow-up |
