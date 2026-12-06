# PhysicsFabric: the derived models

Three of this app's behaviours used to be hand-set constants. Each is now
computed from a model whose equations are written out here, with what was
sourced, what is an estimate, and what the model leaves out. The code is in
`backend/app/linkphy.py` (the gray link), `backend/app/rocecc.py` (lossless
Ethernet under overload) and `backend/app/ecmp.py` (hash collisions). All
three are pure modules with no randomness; the Monte Carlo and discrete
simulations that check them live in `backend/tests/`.

## 1. The gray link: from SNR margin to goodput (DCI-033)

Before: a gray-failure event set a 35% goodput penalty on one leaf's share of
the traffic and multiplied the flow-completion-time proxy by 2.4, with "0.1%
silent loss" as the story and no link between the three numbers. Now the
event sets one physical quantity, the sick link's SNR margin, and everything
else follows.

### 1.1 The chain

**Margin.** `μ = SNR − SNR_thr` in dB, where `SNR_thr` is the SNR at which
the pre-FEC bit error ratio equals the figure the FEC is specified for.

**PAM4 in Gaussian noise.** For M equally spaced levels, with SNR defined on
average signal power, a symbol error is a noise excursion past half the level
spacing. Inner levels can err both ways and the two outer levels one way:

    SER = 2 (1 − 1/M) · Q( sqrt( 3 · SNR / (M² − 1) ) )

For M = 4, `SER = 1.5 · Q(sqrt(SNR / 5))`. With Gray coding an error to the
adjacent level flips one of the two bits, so `BER = SER / 2 = 0.75 · Q(√(SNR/5))`.
Inverting at `BER_thr = 2.4e-4` gives `SNR_thr = 17.655 dB`.

**Symbols.** RS(544,514) works on ten-bit symbols. With independent bit
errors a symbol is wrong with probability `p_s = 1 − (1 − BER)^10`.

**Codewords.** The decoder corrects up to `t = (544 − 514)/2 = 15` wrong
symbols. The number wrong in one codeword is `Binomial(544, p_s)`, so

    P_cw = Σ_{i=16}^{544} C(544, i) · p_s^i · (1 − p_s)^(544 − i)

summed in log space, largest term first (the terms reach 1e-55).

**Frames.** A RoCEv2 frame with a 4,096-byte payload carries 62 bytes of
headers and checksums (Ethernet 14, IPv4 20, UDP 8, BTH 12, ICRC 4, FCS 4):
33,264 bits against 5,140 payload bits per codeword, 6.47 codewords. The
model charges it `m = 7` and loses the frame when any of them fails:
`FLR = 1 − (1 − P_cw)^7`.

**Goodput.** With `W` frames in flight, go-back-N resends the lost frame and
the `W` behind it, so each delivered frame costs `1 + FLR·W` transmissions on
average and `G = (1 − FLR) / (1 + FLR·W)`. Selective repeat resends only the
lost frame: `G = 1 − FLR`. `W` is the uplink's bandwidth-delay product over
the payload size: 800 Gb/s × 5 µs = 500 kB = 122 frames (61 at 400 Gb/s).

**Into the engine.** Flows crossing the sick link, a `1 ÷ leaves` share of
the fabric as before, keep the factor `G`. Fabric-wide delivery falls by
`(1 − G) ÷ leaves`, and the FCT proxy, which follows a flow on the sick link,
is divided by `G` (floored at 0.01 so the readout stays finite).

### 1.2 Numbers

Per 100 Gb/s lane (106.25 Gb/s on the wire, 1.95e7 codewords per second).
`tests/test_linkphy.py::test_spec_table` pins every row.

| Margin (dB) | Pre-FEC BER | Mean corrected per codeword | P_cw | FLR | Goodput, go-back-N (W = 122) | Goodput, selective |
|---|---|---|---|---|---|---|
| +2.0 | 6.5e-6 | 0.035 | 2e-37 | 1e-36 | 1.0000 | 1.0000 |
| +1.0 | 4.8e-5 | 0.261 | 1e-23 | 1e-22 | 1.0000 | 1.0000 |
| 0.0 | 2.4e-4 | 1.304 | 8e-13 | 6e-12 | 1.0000 | 1.0000 |
| −0.5 | 4.8e-4 | 2.582 | 1e-8 | 1e-7 | 1.0000 | 1.0000 |
| −1.0 | 8.8e-4 | 4.763 | 4e-5 | 2.5e-4 | 0.9705 | 0.9998 |
| −1.11 | 1.0e-3 | 5.402 | 1.5e-4 | 1.0e-3 | 0.8862 | 0.9990 |
| −1.25 | 1.2e-3 | 6.315 | 8e-4 | 5.6e-3 | 0.5925 | 0.9944 |
| −1.5 | 1.5e-3 | 8.249 | 1e-2 | 6.9e-2 | 0.0988 | 0.9310 |

FLR crosses 1e-12 at +0.08 dB, 1e-9 at −0.25 dB, 1e-6 at −0.64 dB and 1e-3
at −1.11 dB: nine decades in 1.19 dB. A lane at +1 dB corrects 5.1 million
symbols a second (DCI-033's text says "about 4.5 million"; its own histogram
sums to 5.1) and reaches correction bin 10 about once every two days.

### 1.3 Reading a histogram backwards

`estimate_margin` takes codeword counts per number of corrected symbols. Under
the binomial model the maximum-likelihood estimate is
`p̂_s = Σ k·n_k / (544 · Σ n_k)` over bins 0 to 15; the uncorrectable bin is
left out because the decoder does not say how many symbols were wrong there.
`p̂_s → BER → SNR → μ̂` inverts the chain. On 400,000 seeded codewords the
estimate is within 0.01 dB at +1.5, +1.0, +0.3 and −0.4 dB.

`burst_check` compares the codewords observed in bins 8 to 15 with the count
the fitted binomial predicts, and flags an excess of more than five Poisson
standard deviations (and at least five codewords). A histogram with the same
mean but one codeword in two thousand taking a ten-symbol burst still
estimates +1 dB and is flagged with a ratio above 100.

`theil_sen` is the median of pairwise slopes; `days_to_drain` divides the
fitted margin now, less the drain line, by the slope. The worked example
(0.05 dB per day from +1.5 dB, hourly samples with a 0.03 dB daily swing,
read on day 10) gives 20 days to the 0 dB drain line and 22 more to the 0.1%
band. `detect_step` reports a level change that stays, so a bumped cable is
reported as a step with its size and not as a date. `lane_state` is the
three-state policy: healthy above +0.5 dB, watch down to 0 dB or with fewer
than 30 days to drain, drain at or below 0 dB or when the burst check fails.

### 1.4 Sourced, estimated, not confirmed

| Item | Status |
|---|---|
| RS(544,514), "KP4", t = 15; Clause 91 (100G), Clause 119 PCS (200G, 400G), Clause 134 (50G) | Read in IEEE 802.3 task-force material (URLs in `constants.py`), not in the standard's normative text |
| Ten-bit symbols, GF(2^10) | Not confirmed on a page read for this build; flagged as an estimate |
| Pre-FEC BER 2.4e-4 | "100G/lane PMDs assume BERin = 2.4E-4 or better" (IEEE P802.3df logic ad hoc, June 2022). A PMD budget figure, not a normative threshold; the same deck says 2.8e-4 still meets the frame-loss target |
| 53.125 GBd PAM4 lane | NVIDIA 400G DR4 transceiver specification; 106.25 Gb/s is that times 2 bits |
| Go-back-N as the default | "current RoCE NICs use a go-back-N loss recovery scheme" (Mittal et al., SIGCOMM 2018, https://arxiv.org/pdf/1806.08159); NVIDIA's DOCA documentation says the same and describes selective repeat on ConnectX-6 Dx and later (https://networking-docs.nvidia.com/doca/archive/3-5-0/enhanced-connection-establishment). NVIDIA's kernel release notes say selective repeat is enabled by default on ConnectX-7 and above from kernel 6.4, so go-back-N is this model's default, not a statement about every NIC |
| Histogram counters | `mlxlink --rx_fec_histogram --show_histogram` and `nv show interface <id> link phy health histogram` exist (NVIDIA MFT and Cumulus Linux documentation). NVIDIA's wording for a bin is "errored bit within FEC protected block"; that a bin is "codewords with k corrected symbols" is this model's reading and was not confirmed |
| 5 µs round trip, hence W = 122 | Estimate |
| Watch at +0.5 dB, drain at 0 dB, 30-day horizon | Policy defaults from the spec, estimates |
| Thermal-noise-limited receiver (1 dB optical = 2 dB electrical) | Stated in the Explain text as an assumption; no code depends on it |

The source pages were read by a research helper during this build, not
re-read line by line by the author of the code.

### 1.5 What the model does not capture

- **Bursts.** Decision-feedback equalisers propagate errors, so real symbol
  errors cluster and the cliff sits at a higher margin than the binomial
  says. `burst_check` detects this; it does not correct the estimate.
- **Lane mixing.** Every lane of the port is at the same margin. One bad lane
  among eight puts only part of each codeword's symbols at the bad error
  rate, which moves the cliff; the symbol distribution across lanes was not
  sourced, so it is not modelled.
- **200 Gb/s lanes.** IEEE P802.3dj (still in ballot in November 2026) adds an
  inner Hamming(128,120) code on some optics. Every port here is 100 Gb/s
  lanes: an 800G port is eight.
- **Miscorrection.** A bounded-distance decoder can, rarely, correct to the
  wrong codeword. Counted as a failure here.
- **Frame alignment and transcoding.** A frame is charged a whole number of
  codewords; 256b/257b transcoding and codeword interleaving are ignored.
- **InfiniBand link-level retransmission** is not modelled; the Quantum-X800
  personality recovers by go-back-N like the others.
- **The affected share.** "One leaf's share" is kept from the original
  engine. One uplink carries `1 ÷ (leaves × spines)` of the flows; a
  synchronous collective waits for its slowest rank, which is the argument
  for the larger share. It is a choice, not a derivation.
- **The campus tree.** 1, 10 and 25 Gb/s NRZ links use other codes or none.
  A gray-failure event on the E3200 personality is logged and not applied.

### 1.6 Numbers that moved (DCI-033)

Only traces with a gray-failure event moved
(`tests/test_trace_digests.py`). At the default margin, 8 leaves, 800G:

| Quantity | Before | After |
|---|---|---|
| Affected-flow goodput penalty | 35% | 11.4% (−1.11 dB); 40.8% at −1.25 dB |
| Fabric-wide penalty, 8 leaves | 4.4% | 1.4%; 5.1% at −1.25 dB |
| FCT factor on gray | × 2.4 | ÷ G: × 1.13 at −1.11 dB, × 1.69 at −1.25 dB |
| Guided `gray-failure`, FCT at t=100 / end | 0.68 / 1.71 ms | 0.68 / 1.21 ms (0.78 ms from t=180 to 399) |
| Guided `gray-failure` events | one, t=180 | t=180 at −1.11 dB, t=400 at −1.25 dB |
| Lab 3 reference: all-reduce, other | 36,800 / 6,100 Gb/s | 38,145.6 / 6,330.1 Gb/s |
| Constants removed | `gray_loss_fraction`, `gray_goodput_penalty` | |

## 2. Lossless Ethernet under overload: ECN, DCQCN and PFC (DCI-038)

Before: past 100% on the hot link, lossless Ethernet reported
`excess × 1000 × 1.5` pauses a second and multiplied latency by 1.5
(`pause_spread_factor`), and the incast pattern's hot link was a fixed 4×
concentration. Pauses appeared at any overload and never depended on the
senders, the buffer or the congestion control. Now the overloaded tick opens
with one synchronized burst whose queue, rate cuts and pauses are solved in
closed form. Code: `backend/app/rocecc.py`; checks: `backend/tests/check_dcqcn.py`
and `tests/test_rocecc.py`.

### 2.1 The episode

N senders start together at line rate C into one port of rate C (DCQCN has
no slow start: "With DCQCN, flows start at line rate"). The egress queue
grows at (N − 1)C. RED/ECN marks with probability 0 below Kmin, linearly to
Pmax at Kmax, and 1 above. Once the queue passes Kmax every packet is marked,
so the receiver sends each flow a CNP every CNP interval τ (it "generates at
most one CNP packet every N microseconds for the flow"). α starts at 1 and
every interval carries a mark, so each CNP halves the flow's rate. The first
cut lands τ* after marking starts. After k cuts the aggregate is N·C·2^−k,
which fits after ⌈log₂ N⌉ cuts. Summing the overflow interval by interval:

    q_peak = (N − 1)·C·τ*  +  Kmax  +  τ·C·Σ_{k≥1, N·2^−k > 1} (N·2^−k − 1)

The queue is piecewise linear with exact breakpoints (`trajectory`); cuts stop
once it falls back under Kmax, where marking is no longer certain, and the
rates are then held while it drains.

The CoNEXT 2016 fluid model averages the halving into R(s) = C·e^(−s/2τ),
which gives the softer `(N − 1)·C·τ* + Kmax + 2τ·C·[(N − 1) − ln N]`. The
engine uses the discrete form because a NIC cuts on each CNP.

**PFC.** The burst enters the receiving leaf through its live spine uplinks,
so the queue is shared over `min(N, spines)` ingress ports. Each lossless
port keeps headroom for what still arrives after it sends XOFF:
`H = 2·C·L/v + 2·MTU + C·t_resp`. With a shared buffer B and P lossless ports
(endpoints plus uplinks on the leaf) the largest static lossless threshold is
`XOFF = (B − P·H)/P`. PFC fires iff a port's share passes XOFF, and the port
stays paused until its share falls to XON = XOFF/2. For other patterns past
100% the episode is ⌈ρ⌉ senders' worth of line-rate traffic on the hot
uplink, entering through as many endpoint ports.

**Into the engine.** Incast on lossless Ethernet: the hot link is the
receiver's port, offered `senders × per-endpoint demand`. With the default 8
senders this equals the old 4× concentration on the presets' 8-leaf, 4-spine
fabric, so worst-link and delivered figures did not move. Delivered is
capacity-limited as before (DCQCN holds the excess at the senders) minus the
paused ports' capacity; `pause_events_s` is paused ports × bursts per second
(one burst per tick); latency adds the burst's peak queue drained at C.
`pause_spread_factor` is deleted. `incast_concentration` stays for the lossy
and InfiniBand personalities, whose traces are byte-identical.

### 2.2 Numbers

C = 400 Gb/s, τ = 50 µs, τ* = 4 µs, Kmax = 200 kB. "Simulated" is
`check_dcqcn.simulate_discrete` (every flow its own rate and CNP clock, fixed
time step); "Euler" integrates the fluid equations with the published
defaults.

| N | Closed form, discrete | Simulated | Closed form, fluid | Euler |
|---|---|---|---|---|
| 2 | 0.40 MB | 0.40 | 1.93 | 1.75 |
| 4 | 3.30 | 3.30 | 8.87 | 8.69 |
| 8 | 11.6 | 11.6 | 26.2 | 26.0 |
| 16 | 30.7 | 30.7 | 64.3 | 64.2 |
| 32 | 71.4 | 71.4 | 144.1 | 144.0 |
| 64 | 155.3 | 155.3 | 307.0 | 307.1 |

Discrete agreement is within 0.1% (the test uses a 1 ns step for N ≤ 4).
Fluid agreement is within 10% for N ≥ 4; at N = 2 the Euler peak is 10.5%
under the closed form, because there the queue spends most of the burst
below Kmax, where marking is probabilistic and the closed form's "every
packet marked" overstates the cuts' timing. That miss is pinned as an
exception, not hidden.

On the SN6000 preset (16 endpoints and 4 spines a leaf, 400G down, 800G up,
64 MB buffer): headroom 138 kB a port at 800 Gb/s, XOFF 3.06 MB, and PFC
fires from **9 senders** a receiver. A CNP interval of 25 µs raises that and
100 µs lowers it; Kmin and Kmax barely matter because Kmax appears once and
τ·C appears once per sender.

### 2.3 Sourced, estimated, left out

| Item | Status |
|---|---|
| Kmin 5 kB, Kmax 200 kB, Pmax 1%, g = 1/256, α timer 55 µs, rate timer 55 µs, byte counter 10 MB, F = 5, R_AI 40 Mb/s, CNP interval 50 µs, flows start at line rate | Read in Zhu et al., SIGCOMM 2015 (https://conferences.sigcomm.org/sigcomm/2015/pdf/papers/p523.pdf), sections 3 and 5 and Table 1 |
| τ* = 4 µs | Estimate (one fabric round trip plus NIC processing). The paper's fluid analysis assumes 50 µs |
| Shared buffer 64 MB | Estimate. Not on the Dell pages read for this twin; the UI says so and teaches senders-until-pause |
| Cable 30 m, PFC response 1 µs, XON = XOFF/2 | Estimates |
| One burst per one-second tick | Modeling choice |
| CoNEXT 2016 fluid equations | Not re-read for this build (the PDF link tried returned 404); the Euler check follows DCI-038's transcription of them |

Left out: hyper increase (the paper's fluid model also ignores it),
staggered starts (they give smaller peaks; the synchronized burst is the
worst case collectives produce), several priorities, dynamic thresholds,
and pauses cascading across more than one hop.

### 2.4 Numbers that moved (DCI-038)

Only lossless-Ethernet traces past 100% moved (`tests/test_trace_digests.py`:
`hash-collision`, `lossless-incast`). Worst link, delivered and FCT did not.

| Quantity | Before | After |
|---|---|---|
| Guided `hash-collision`, first 300 s: pauses | 346.8 /s | 0 (2-sender episode, 0.6 MB peak, under XOFF) |
| same, latency | 200.0 µs | 139.3 µs (hop term 133.3 + burst queue 6.0) |
| Guided `lossless-vs-drop`, senders | (4× constant) | 16 |
| same, pauses | 1,260 /s | 4 /s (4 ports, 716 µs each) |
| same, latency | 200.0 µs | 747.3 µs |
| same, delivered | 6,400 Gb/s | 3,197.7 Gb/s (16 senders a receiver now) |
| Lab `no-damage` | ticks with drops, pauses or stalls | also ticks where DCQCN throttles |
| Constants removed | `pause_spread_factor` | |

## 3. Hash collisions: balls in bins (DCI-048)

Before: the worst link was `fair × (1 + imbalance)` with a guessed imbalance
per pattern (uniform 0.25, all-to-all 0.50, elephant 0.85) and adaptive
routing keeping 15% of it. None depended on the spines or the flows. Now the
imbalance is the exact expected maximum of hashed flows. Code:
`backend/app/ecmp.py`; tests: `tests/test_ecmp.py`.

### 3.1 The model

L leaves, S live spines. Static ECMP hashes each flow once, at its source
leaf, uniformly onto a spine, which fixes both links it crosses: uplink
(a, s) and downlink (s, b). So the fabric is 2L groups of S equal-cost
links: L uplink groups (by source leaf) and L downlink groups (by
destination leaf). With F equal flows per group, a link's load is its flow
count, fair share is F/S, and

    imbalance = E[max over all 2L·S links of the count] ÷ (F/S) − 1

F per group is endpoints per leaf × flows per endpoint. The flows-per-
endpoint dial overrides the pattern's default: uniform and incast 8 (an
illustrative queue-pair count), elephant 1, all-to-all one per remote
endpoint, (L − 1) × endpoints per leaf.

### 3.2 The maximum in one group

The counts are Multinomial(F; 1/S, ..., 1/S). Poissonize: put Poisson(λ)
balls in each bin independently; conditioned on F balls in total the counts
are exactly multinomial. The probability that every bin holds at most k is
`Π P(Pois ≤ k)` unconditioned, and dividing by P(total = F) gives

    P(max ≤ k) = F! / S^F · [x^F] e_k(x)^S,   e_k(x) = Σ_{j≤k} x^j / j!

(the exponential generating function of a bin holding at most k).

**Evaluation.** The coefficient is read with a roots-of-unity filter on the
circle |x| = ρ = F/S with N = S·k_hi + 1 points. e_k(x)^S has degree S·k,
so with N above both S·k_hi − F and F no other coefficient aliases onto
x^F: the filter is exact up to rounding. e_k is scaled by e^−ρ, so every
term is at most one, and the prefactor F!·S^−F·ρ^−F·e^{Sρ} is about
√(2πF). Consecutive k differ by one term of e_k, so the whole CDF costs one
pass. `tests/test_ecmp.py` checks it against the spec's bin-by-bin binomial
dynamic programme, written independently, to 1e-10.

Above 2,048 flows per group the count per link is normal to within the
twin's rounding: mean F/S, variance F(1/S)(1 − 1/S), and the expected maximum
of n = 2L·S such links by quadrature of 1 − Φ(x)^n. At the switch-over the
two agree within 3% (1.2% at S = 4) and the normal one is lower, so the
imbalance still falls with F.

### 3.3 The fabric

The 2L groups are treated as independent:

    E[fabric max] = Σ_{k≥0} (1 − P(max ≤ k)^{2L})

This is exact for the uplink groups. A downlink group shares its flows with
the uplink groups they came from, and it holds exactly F flows only when the
traffic matrix is balanced (every leaf receives what it sends).

### 3.4 Adaptive routing

Modelled as flowlet or per-chunk rebalancing: each flow is split into k = 8
chunks, each placed on the currently least-loaded link. Greedy placement of
equal chunks keeps every link within one chunk of the mean, so
`imbalance ≤ S / (F·k)`; the engine uses that bound, capped at the static
figure. The same mechanism is used for the SN6000 and the Quantum-X800. The
chunk count is an estimate (per-packet spraying would be many more and
closer to zero). The power-of-two-choices variant in the spec was not built.

### 3.5 Numbers

Imbalance at L = 4 (8 groups), equal flows. `test_reproduces_the_spec_table_to_three_decimals`
and `test_engine_reproduces_the_table_on_the_default_fabric` pin every cell.

| S | F = 16 | F = 64 | F = 128 | F = 768 | flowlets k = 8, F = 16 |
|---|---|---|---|---|---|
| 2 | 0.439 | 0.222 | 0.157 | 0.064 | 0.016 |
| 4 | 0.957 | 0.468 | 0.328 | 0.132 | 0.031 |
| 8 | 1.787 | 0.844 | 0.585 | 0.231 | 0.063 |

No collision at all in a group of F = S flows: S!/S^S, 0.5, 0.094 and
0.0024 for S = 2, 4, 8. The spec's Monte Carlo checks (S = 4, F = 4, 8
groups: 1.956; S = 8, F = 32: 1.225) are reproduced.

On the presets (8 leaves, 4 spines, 16 endpoints a leaf, 16 groups):
elephants 1.086 (was 0.85), uniform 0.371 (was 0.25), all-to-all 0.097
(was 0.50), adaptive at most 0.031 (was 15% of static).

### 3.6 Checks and limits

Seeded Monte Carlo of the whole fabric, every flow with a source, a
destination and one spine:

| L, F, S | Balanced destinations | Random destinations |
|---|---|---|
| 4, 16, 4 | −1.2% | +4.0% |
| 4, 64, 4 | −0.4% | +2.3% |
| 8, 16, 4 | −0.6% | +5.7% |
| 4, 4, 8 | −1.8% | +4.9% |
| 4, 16, 8 | −1.2% | +2.0% |

With a balanced traffic matrix (collectives, permutations) the
independence approximation is within 2%, slightly high. With each flow's
destination drawn at random a leaf can receive more than F flows, and the
real worst link is 2 to 6% above the model: there the model is a lower
bound. Both are tests.

Not modelled: real 5-tuple hash functions (an ideal uniform hash is a lower
bound on collisions for a poor one), unequal flow sizes (the spec's
elephants-among-mice case and its `elephant_share` dial were not built), and
the power-of-two-choices adaptive variant.

### 3.7 Numbers that moved (DCI-048)

Every leaf-spine trace re-pinned (`tests/test_trace_digests.py`), except the
three incast traces, whose hot link is the receiver and not a hashed link.

| Trace (first tick) | Worst link before | After | Delivered before | After |
|---|---|---|---|---|
| Default GET (SN6000 adaptive, all-reduce 16,000) | 67.2% | 62.5% | 16,000 | 16,000 |
| Steady adaptive | 32.4% | 31.4% | 8,000 | 8,000 |
| Guided `hash-collision`, static | 130.1% | 146.7% | 13,837.8 | 12,272.3 |
| same, adaptive from t=300 | 79.3% | 72.5% | 18,000 | 18,000 |
| Guided `ib-vs-ethernet` | 200% | 171.4% | 17,066.7 | 23,333.8 |
| Guided `sharp`, before SHARP | 93.8% | 68.6% | 16,000 | 16,000 |
| Lossy elephants, 40,000 | 200% | 200% | 13,837.8 | 12,272.3 |

Labs: all three reference solutions still pass and every gaming attempt
still fails, with two changes. Lab 2's "static hashing" attempt now passes
(1,440 small flows per group hash to an imbalance of 0.16 on six survivors,
worst link about 88%), so it was removed from the attempts: under the
derived model it is a legitimate answer, and the hint says so. Lab 1's
"brute-force spines" attempt now fails the knee as well as the budget
(eight spines put 16 elephants at an imbalance of 2.00, against 1.09 on
four). Lab hints re-quoted: lab 1 imbalance 1.09 → 0.031 adaptive; lab 2
reference worst link 81% → 76%; lab 3's "1.5 × fair share" → about 1.11.
`EQ_ECMP` and the `ecmp` Explain entry now state the model. Constants
removed: `imbalance_uniform`, `imbalance_alltoall`, `imbalance_elephant`,
`adaptive_residual`; added: `flows_per_endpoint_mice` (8, estimate),
`flows_per_endpoint_elephant` (1), `adaptive_chunks` (8, estimate).
