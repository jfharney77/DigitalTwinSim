# When SHARP pays, and who gets a tree (DCI-358)

What `backend/app/collective.py` computes, why, and what would show it wrong.
`tools/collective_tables.py` is a second implementation that shares no code
with it; `backend/tests/test_collective.py` runs both and compares.

Nothing here feeds the fabric trace. `/api/fabric` still serves the typed
1,600 and 2,900 Gb/s, byte for byte. The model is served on `GET /api/collective`
and drawn on the `#collective` page.

## The model

One all-reduce: p endpoints each hold n bytes, and each must end with the sum.
One 800 Gb/s port per endpoint. Costs are latency plus a per-byte term, the
α–β–γ form of Thakur, Rabenseifner and Gropp (2005; cited from memory, not
re-read for this work).

| Symbol | Value | Basis |
|---|---|---|
| Line rate B | 800 Gb/s = 100,000 bytes/µs | NVIDIA's Quantum-X800 page, read 2026-12-18 |
| Ports on a Q3400 | 144 | the same page |
| Ports facing down on a leaf | 72 | assumption: half, a fat tree that does not block |
| Payload share η | 0.95 | estimate |
| β = 1/(ηB) | 1/95,000 µs per byte | from the two above |
| α_e, endpoint cost per message | 2.0 µs | estimate |
| α_h, one switch | 0.5 µs | estimate |
| α_r, reduction pipeline per switch level | 0.3 µs | estimate |
| γ, the GPU's add | 1/3,000,000 µs per byte (3 TB/s) | estimate |

h(p) is the switches a message crosses: 1 for p ≤ 72, else 3 (leaf, spine,
leaf). d(p) is the depth of the aggregation tree: the smallest d with
72^d ≥ p. The model covers 2 ≤ p ≤ 5,184, a two-level tree. Write
a = α_e + h(p)·α_h and c(p) = ((p − 1)/p)·(2β + γ).

- **Ring** (reduce-scatter, then all-gather): 2(p − 1) rounds, each a message
  of n/p. T_ring = 2(p − 1)·a + c(p)·n.
- **Recursive halving-doubling** (RHD; p a power of two): log2 p exchanges of
  n/2, n/4, …, n/p, then the same back. The bytes sum to n(p − 1)/p each way.
  T_rhd = 2·log2(p)·a + c(p)·n.
- **SHARP, streaming aggregation**: each endpoint sends n up and receives the
  sum down on the same full-duplex port while the switches add.
  T_sharp = α_e + 2d·α_h + d·α_r + n·β.

The selector returns the cheapest algorithm it is allowed (the ring on a tie
with RHD, which happens only at p = 2).

### Lemma 1: the large-message limit

T_ring/T_sharp and T_rhd/T_sharp both tend to c(p)/β = ((p − 1)/p)·(2 + γ/β)
as n grows.

Proof. Each quotient is (L + c·n)/(L_s + β·n) with constant latencies L and
L_s. Divide through by n: (L/n + c)/(L_s/n + β) → c/β. ∎

γ/β = 0.95 × 100/3,000 = 0.0317, so the limit is 1.7777 at p = 8, 1.9999 at
64, 2.0277 at 512 and 2.0312 at 4,096, and it is below 2.0317 for every p.
SHARP removes the second pass over the wire and the endpoint's add. It cannot
remove the first pass. None of the estimated latencies appears in the limit;
η and γ appear only through γ/β.

The approach is slow for the ring: at p = 4,096 the quotient is still 0.13%
above the limit at 1 TB.

### Lemma 2: half-bandwidth sizes

The message at which an algorithm's latency equals its per-byte cost is
n½ = L/(per-byte cost). Below it the algorithm is mostly waiting.

| p | Ring, L/c(p) | Ring, the spec's p·a/β | RHD | SHARP |
|---|---|---|---|---|
| 8 | 1.78 MiB | 1.81 MiB | 782.8 KiB | 306.2 KiB |
| 64 | 14.27 MiB | 14.50 MiB | 1.36 MiB | 306.2 KiB |
| 512 | 159.8 MiB | 162.4 MiB | 2.81 MiB | 426.8 KiB |
| 4,096 | 1.249 GiB | 1.268 GiB | 3.75 MiB | 426.8 KiB |

p·a/β is what L/c(p) becomes with γ left out; it reads 1 + γ/(2β) = 1.0158
times high. SHARP's half size depends on p only through d(p): 313,500 bytes
for one level and 437,000 for two. RHD's is log2(p)/(p − 1) of the ring's. So
at scale the ring is latency-bound at every bucket size a training job uses
and RHD is the host algorithm to compare SHARP with.

## The table

Reproduced to the spec's printed precision by both implementations
(microseconds; every time is an estimate).

| p | n | Ring | RHD | SHARP | Ring/SHARP | RHD/SHARP |
|---|---|---|---|---|---|---|
| 8 | 64 KiB | 36.2 | 16.2 | 4.0 | 9.08 | 4.07 |
| 8 | 64 MiB | 1,290.8 | 1,270.8 | 709.7 | 1.82 | 1.79 |
| 8 | 1 GiB | 20,127.6 | 20,107.6 | 11,305.8 | 1.78 | 1.78 |
| 64 | 1 MiB | 337.1 | 52.1 | 14.3 | 23.51 | 3.63 |
| 64 | 1 GiB | 22,919.2 | 22,634.2 | 11,305.8 | 2.03 | 2.00 |
| 512 | 64 KiB | 3,578.4 | 64.4 | 5.3 | 676.46 | 12.17 |
| 512 | 64 MiB | 5,009.4 | 1,495.4 | 711.0 | 7.05 | 2.10 |
| 4,096 | 64 KiB | 28,666.4 | 85.4 | 5.3 | 5,419.13 | 16.14 |
| 4,096 | 1 GiB | 51,622.4 | 23,041.4 | 11,307.1 | 4.57 | 2.04 |

## Reading the trace's 1,600 and 2,900

The trace's ratio is 2,900/1,600 = 1.8125. Host time over SHARP time falls
steadily in n from L/L_s to Lemma 1's limit, so for each p there is one n that
gives 1.8125 or none: n = (L − 1.8125·L_s)/(1.8125·β − c(p)).

| p | Against | n | Ports needed to reach 1,600 Gb/s |
|---|---|---|---|
| 3 | ring | 813.9 KiB | 5.25 |
| 4 | ring | 2.83 MiB | 4.22 |
| 4 | RHD | 1.26 MiB | 4.72 |
| 5 | ring | 6.79 MiB | 3.98 |
| 6 | ring | 14.43 MiB | 3.89 |
| 7 | ring | 30.62 MiB | 3.85 |
| 8 | ring | 75.6 MiB | 3.83 |
| 8 | RHD | 23.5 MiB | 3.86 |
| 9 | ring | 468.8 MiB | 3.82 |

From p = 10 the limit is 1.8285 or more, so the ratio is never reached. The
trace's pair therefore describes a small job (3 to 9 endpoints) with large
messages.

The unit: one port can finish at most ηB = 760 Gb/s of payload, so neither
1,600 nor 2,900 is a per-port rate. Every fit needs about four ports in
parallel. NVIDIA's NCCL plugin page says NCCL runs one streaming flow per HCA
rail, so the page reads the pair as a sum over a node's rails and adopts
8 endpoints, 64 MiB buckets and 4 ports (the 4 is an estimate). For that the
model gives 1,664 Gb/s by ring and 3,026 by SHARP, 4% above the typed pair,
and the strict rise holds. The trace is not changed.

## Allocating the trees

Switches S with capacity c_s (aggregation trees held at once). Jobs J, each
with a footprint F_j ⊆ S (every leaf over its endpoints, plus the spine if
its tree has two levels), k_j all-reduces per training step, and saving
w_j = k_j·(min(T_ring, T_rhd) − T_sharp). Choose x_j ∈ {0, 1} to maximise
Σ w_j·x_j subject to Σ_{j: s ∈ F_j} x_j ≤ c_s for every s. This is a 0/1
knapsack with one constraint per switch. The backend tries all 2^J subsets
(J ≤ 16); the tool searches depth-first with a bound.

| Example | Jobs (endpoints, per step, footprint) | Biggest saving first | Most per slot first | Exact |
|---|---|---|---|---|
| `biggest-first-fails`: four leaves holding 1, spine holding 2 | A (256, 16, all four leaves and the spine) 12.39 ms; B (128, 12, leaves 1–2 and the spine) 9.14 ms; C (128, 12, leaves 3–4 and the spine) 9.14 ms | A, 12.39 ms | B and C, 18.29 ms | B and C, 18.29 ms (47.6% more) |
| `per-slot-fails`: two leaves holding 1, spine holding 2 | X (64, 8, leaf 1) 5.86 ms; Y (128, 12, both leaves and the spine) 9.14 ms | Y, 9.14 ms | X, 5.86 ms | Y, 9.14 ms (55.9% more) |

All buckets are 64 MiB. Per slot: A 2.48 ms, B and C 3.05 ms, X 5.86 ms,
Y 3.05 ms.

**The capacities are teaching values.** NVIDIA's SHARP 3.16.0 manual gives
the first Quantum switch one active streaming tree per switch (the 1 used for
the leaves) and Quantum-2 one active tree per port. It lists a firmware
version for Quantum-3, the switch in the Q3400, and no capability row.

## The simulation

`tools/collective_tables.py` also moves 4,096-byte chunks event by event:
a port sends whole messages in turn at the line rate, a switch is cut-through
(it starts a chunk out α_h after it starts coming in), an endpoint adds a
chunk once it has all of it, and a reducing switch waits for the whole chunk
from every child. Endpoint cost is jittered ±10% from `random.Random(358)`.
Every message takes h(p) hops, so the simulation checks the algebra and the
pipelining, not where a job's endpoints sit.

| Algorithm | p | n | Closed form, µs | Simulated, µs | Difference |
|---|---|---|---|---|---|
| ring | 8 | 1 MiB | 54.6 | 55.1 | +0.92% |
| ring | 8 | 64 MiB | 1,290.8 | 1,272.0 | −1.45% |
| ring | 16 | 16 MiB | 411.4 | 407.4 | −0.96% |
| ring | 128 | 4 MiB | 978.0 | 980.8 | +0.29% |
| RHD | 8 | 1 MiB | 34.6 | 34.6 | +0.08% |
| RHD | 64 | 64 MiB | 1,442.8 | 1,421.4 | −1.48% |
| RHD | 128 | 16 MiB | 405.0 | 401.0 | −0.98% |
| SHARP | 8 | 1 MiB | 14.3 | 14.5 | +1.04% |
| SHARP | 64 | 16 MiB | 179.9 | 180.1 | +0.13% |
| SHARP | 144 | 1 MiB | 15.6 | 15.9 | +1.79% |
| SHARP | 144 | 16 MiB | 181.2 | 181.5 | +0.15% |

All within 3%. The host algorithms come out up to 1.5% low on large messages
because an endpoint adds each chunk while the next arrives, where the closed
form charges the add after the message. SHARP comes out high by the chunks a
reducing switch must hold before it can add. Jitter pushes latency-bound
cases up, since a round waits for its slowest message.

## Assumptions

1. Every time constant is an estimate. No port-to-port latency for the Q3400
   and no ConnectX-8 message rate was found on a page that opened.
2. The fabric does not block and nothing else is on it. RHD's long exchanges
   would contend on an oversubscribed spine, and the ring could then win.
3. Every message is charged h(p) hops, including the ones between endpoints
   under one leaf.
4. T_sharp charges the root switch 2·α_h, once on the way up and once on the
   way down, as the spec's formula does. A physical count is 2d − 1 switches.
5. The tree's fan-in is 72 at every level. A spine has 144 ports, so a real
   two-level tree reaches 10,368 endpoints; the model stops at 5,184.
6. Streaming aggregation at every size. NVIDIA's library streams from
   16,384 bytes by default and a single streaming message is at most
   1,073,741,792 bytes, so the table's 1 GiB rows are 32 bytes over and would
   go as two messages. The model ignores the split.
7. Only three algorithms. Real libraries also use double binary trees and
   NVLink-then-network hierarchies.
8. A job needs one tree slot on every switch in its footprint and a switch's
   capacity is a plain count.

## What would falsify it

- A measured large-message gain from streaming aggregation well above
  2 + γ/β on a fabric that does not block. Lemma 1 has no latency in it, so
  no choice of α could explain that.
- A measured all-reduce on a real 8-endpoint, one-port job that finishes more
  than 760 Gb/s of payload per port.
- Small-message timings in which the ring's time does not grow linearly in p,
  or RHD's does not grow with log2 p.
- A published Quantum-3 limit that is not a count per switch or per port (for
  example a shared pool across the subnet). The knapsack's constraint would
  then have a different shape.
- A published Q3400 latency or ConnectX-8 message cost far from 0.5 µs and
  2 µs. The ratios for large messages would stand; the half sizes, the
  small-message gains and every saving in milliseconds would move.

## Where the spec's numbers did not hold

| The spec says | What is true | Pinned |
|---|---|---|
| The model equals 1.8125 against the ring "only at p = 8 and n ≈ 75 MiB" for p from 8 to 64 | At p = 8 it is 75.6 MiB. p = 9 also fits, at 468.8 MiB, inside the 1 KB to 100 GB the spec searched. p = 3 to 7 fit too (below the spec's range). | 3 to 9 endpoints |
| The title's "fits only about 8 endpoints" | Fits 3 to 9; needs about 3.8 ports in parallel at every fit | as above |
| Ring half size p·a/β: 14.5 MiB, 162 MiB, 1.3 GiB | Those are p·a/β. With the adder counted, L/c(p), they are 14.27 MiB, 159.8 MiB and 1.249 GiB | both |
| SHARP half size "about 300 to 430 KiB regardless of p" | 306.2 KiB for one tree level and 426.8 KiB for two; it steps at p = 73 | both |
| Table rows at n = 1 GiB | The arithmetic reproduces, but 1 GiB is 32 bytes over NVIDIA's largest streaming message | flagged `overSatMax` |
| Table ratios 9.1, 4.1, 23.5, 3.6, 676, 12.2, 7.0, 5,419, 16.1, 4.6 | The same to the printed digit; pinned to two places | 9.08, 4.07, 23.51, 3.63, 676.46, 12.17, 7.05, 5,419.13, 16.14, 4.57 |
| "48% more" in the three-job example | 47.6% | 47.6 |
| c_s = 1 per leaf, "an estimate until NVIDIA's figure for the Q3400 is found" | Not found. NVIDIA publishes one per switch for Quantum and one per port for Quantum-2 | teaching value, labelled |
| Step 5: derive `allreduce_gbps` in the trace and add `endpoints`/`bucketBytes` to its header | Not done: the trace is kept byte-identical. The reading is on `/api/collective` | — |
| Module in `docs/spec_collective.md` | This file is `DellQuantumX800/spec_collective.md` | — |
