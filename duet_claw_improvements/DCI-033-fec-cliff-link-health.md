# DCI-033 The FEC cliff: a physical link-health model that predicts the gray link before it bites

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented
- **Effort:** XL, **Deep reasoning** (~400k to 700k tokens)
- **Added:** 2026-12-04

## Summary

Replace the illustrative error counts in the repo's gray-link stories with a
physically grounded chain, from a lane's signal-to-noise margin to the frames
the NIC has to resend, and add a failure-prediction feature on top of it.
The chain: SNR margin → PAM4 symbol error rate → pre-FEC bit error rate →
RS(544,514) codeword failure → frame loss ratio → goodput under go-back-N
and selective retransmission. The prediction reads the FEC's per-codeword
correction histogram, estimates the margin from it, fits the margin's trend
and says how many days remain before the link crosses the cliff, so an
operator can drain it on a schedule instead of after the job slows.

The central fact the model makes visible: on this code, the frame loss ratio
goes from 1e-12 to 1e-3 across only about 1.2 dB of electrical SNR. Above
that band a link is perfect; below it, it is useless. A link that is "up"
and losing frames lives entirely inside that narrow band.

## Motivation

- `DellPowerSwitchSN6000/backend/app/scenarios.py` tells the gray-link story
  well, and says itself that "rates, times and error counts are
  illustrative". Its symbol-error counter climbs from 0 to 40 per second
  ("FEC corrects everything") and then to 9,000 per second ("errors outrun
  correction"). Worked through the chain below, an 800 Gb/s port on eight
  200 Gb/s lanes carries about 1.7e11 RS symbols per second, so 40 per second
  is a pre-FEC BER near 2e-11 and 9,000 per second near 5e-9. Both are deep
  inside the region where RS(544,514) corrects everything; neither is a link
  outrunning its FEC. A healthy PAM4 lane at 1 dB of margin corrects
  millions of symbol errors per second (table below). The scenario's lesson
  is right; its numbers point the reader at the wrong instrument.
- `PhysicsFabric` has a gray-failure toggle with "0.1 % silent loss"
  (`PhysicsFabric/README.md`). The model says where that number sits: a
  frame loss ratio of 1e-3 is about 1.1 dB below the design threshold, so the
  toggle becomes a margin dial instead of a magic constant.
- Nothing on either branch models FEC, PAM4 error rates or link margin
  (searched for `pre-FEC`, `BER`, `PAM4`, `RS(544`: only prose mentions in
  the SN6000 and S5448F twins). No catalog item or `future_enhancements`
  spec covers it; DCI-021 (Quantum-X800 credit ledger) is about flow control,
  not errors.
- It is a real operational skill: reading FEC histograms and pre-FEC BER is
  how fabric teams find marginal optics before NCCL jobs slow, which is the
  hunt the SN6000 scenario's NVIDIA source describes.

## Current state

- `DellPowerSwitchSN6000/backend/app/scenarios.py`: the gray link, with
  `symbol_errors_per_sec=40` and `=9000` set by hand on two steps.
- `PhysicsFabric/backend/app/engine.py` and `constants.py`: flow-level fluid
  engine; gray failure is a loss fraction applied to one link.
- `NvidiaConnectX8/`, `DellQuantumX800/` and `NvidiaQuantumXPhotonics/` carry
  link speeds and optics prose, no error model.
- No shared physics helper for links exists in `twinkit/`.

## The physics

### 1. SNR to symbol and bit errors (PAM4)

For M-level pulse-amplitude modulation with Gaussian noise and the SNR
defined on average signal power, the symbol error rate is

    SER = 2 (1 − 1/M) · Q( sqrt( 3 · SNR / (M² − 1) ) )

For PAM4 (M = 4): `SER = 1.5 · Q( sqrt(SNR / 5) )`. With Gray coding, one
symbol error flips one of its two bits, so `BER ≈ SER / 2`.

The working variable is **margin** `μ = SNR_dB − SNR_thr_dB`, where
`SNR_thr` is the SNR at which BER equals the design threshold the FEC is
built for. This spec uses `BER_thr = 2.4e-4`, the usual design target at the
input of RS(544,514) for 50 and 100 Gb/s PAM4 lanes; **confirm the figure
and its clause in IEEE 802.3 (Clauses 91, 119 and 802.3ck) before building.**
Inverting the formula numerically gives `SNR_thr ≈ 17.66 dB`.

If the receiver is thermal-noise limited, electrical SNR scales with the
square of received optical power, so 1 dB of optical loss costs about 2 dB
of electrical SNR. That is a modelling assumption (shot-noise or
laser-noise limited links behave differently) and is stated in the twin.

### 2. RS(544,514) over GF(2^10)

The Ethernet "KP4" code has n = 544 ten-bit symbols per codeword, k = 514
data symbols, and corrects up to t = (n − k)/2 = 15 symbol errors.

- Symbol error probability from bit errors (independent bits):
  `p_s = 1 − (1 − BER)^10 ≈ 10 · BER`.
- Corrected symbols per codeword are Binomial(544, p_s); the codeword fails
  when more than 15 symbols are wrong:

      P_cw = Σ_{i=16}^{544} C(544, i) · p_s^i · (1 − p_s)^(544 − i)

  computed in log space (the terms reach 1e-55).
- A 4 KiB RoCE frame (4,096 payload bytes plus about 60 bytes of headers,
  33,248 bits) spans 33,248 / 5,140 ≈ 6.5 codewords' payload; the model
  charges the frame `m = 7` codewords. Frame loss ratio
  `FLR = 1 − (1 − P_cw)^m`, computed as `−expm1(m · log1p(−P_cw))`.

### 3. Frame loss to goodput

RoCE recovers lost frames by retransmission. With `W` frames in flight (the
bandwidth-delay product: 800 Gb/s × 5 µs ≈ 500 kB ≈ 122 frames of 4 KiB,
an illustrative default):

- go-back-N: `G_gbn ≈ (1 − FLR) / (1 + FLR · W)`
- selective retransmission: `G_sr ≈ 1 − FLR`

Which one a given NIC generation uses by default must be read from NVIDIA's
ConnectX documentation; the model offers both and the twin says which it
assumes.

### 4. Worked numbers (computed while writing this spec)

Per 100 Gb/s lane (106.25 Gb/s line rate, about 1.06e10 RS symbols and
1.95e7 codewords per second):

| Margin (dB) | Pre-FEC BER | Mean corrected symbols per codeword | P_cw | FLR (4 KiB) | Goodput, go-back-N (W = 122) | Goodput, selective |
|---|---|---|---|---|---|---|
| +2.0 | 6.5e-6 | 0.035 | 2e-37 | 1e-36 | 1.0000 | 1.0000 |
| +1.0 | 4.8e-5 | 0.261 | 1e-23 | 1e-22 | 1.0000 | 1.0000 |
| +0.5 | 1.1e-4 | 0.609 | 8e-18 | 6e-17 | 1.0000 | 1.0000 |
| 0.0 | 2.4e-4 | 1.304 | 8e-13 | 6e-12 | 1.0000 | 1.0000 |
| −0.5 | 4.8e-4 | 2.582 | 1e-8 | 1e-7 | 1.0000 | 1.0000 |
| −1.0 | 8.8e-4 | 4.763 | 4e-5 | 2.5e-4 | 0.9705 | 0.9998 |
| −1.25 | 1.2e-3 | 6.315 | 8e-4 | 5.6e-3 | 0.5925 | 0.9944 |
| −1.5 | 1.5e-3 | 8.249 | 1e-2 | 6.9e-2 | 0.0988 | 0.9310 |

Margins at which FLR crosses: 1e-12 at +0.08 dB, 1e-9 at −0.25 dB, 1e-6 at
−0.64 dB, 1e-3 at −1.11 dB. The whole span from "perfect" to "PhysicsFabric's
0.1 % gray loss" is about 1.2 dB electrical, roughly 0.6 dB optical under the
thermal-noise assumption. Go-back-N turns a 0.56 % frame loss into a 41 %
goodput loss; selective retransmission keeps it at 0.6 %.

Expected codewords per second per lane in each correction bin at +1 dB of
margin: bin 0, 1.5e7; bin 1, 3.9e6; bin 2, 5.1e5; bin 3, 4.4e4; bin 4,
2.9e3; bin 5, 149; bin 6, 6.4; bin 8, 7.6e-3 (one every two minutes);
bin 10, 5.6e-6 (one every two days); bin 15, 1.7e-14; bin 16 (uncorrectable),
2.6e-16. So a healthy lane corrects about 4.5 million symbols per second, and
its health is in how far the histogram's tail reaches toward bin 15, not in
whether the counter is zero.

## Failure prediction

**Estimating margin from the histogram.** Switches commonly expose a count
of codewords per number of corrected symbols (the exact counter names for
Spectrum and ConnectX under Cumulus or SONiC must be confirmed in NVIDIA's
documentation). Given bin counts `n_k` over a window, the maximum-likelihood
estimate under the binomial model is

    p̂_s = Σ k · n_k / (544 · Σ n_k)

With about 2e7 codewords per lane per second, its standard error
`sqrt(p_s / (544 · N))` is tiny (0.04 % relative at p_s = 5e-4 after one
second). Invert `p_s → BER → SNR` to get the margin estimate `μ̂`.

**Burst check.** Equalizer error propagation makes symbol errors arrive in
bursts, which fattens the tail beyond the binomial. Compare observed counts
in bins 8 to 15 with the counts predicted from `p̂_s`; a ratio well above 1
means the margin from step 1 is optimistic, and the predictor reports
"bursty, margin uncertain" instead of a date.

**Trend and time to cliff.** Sample `μ̂` once per interval (one per hour by
default), fit the slope over the last `D` days with the Theil–Sen estimator
(robust to temperature swings and single bad samples), and report

    days_to_drain = (μ̂_now − μ_drain) / (−slope)     if slope < 0

with `μ_drain = 0 dB` by default (FLR about 6e-12, still invisible to the
job). Example: a connector slowly contaminating at −0.05 dB per day from
+1.5 dB reaches 0 dB in 30 days and the 1e-3 gray band about 22 days after
that. A step change (a cable bumped, a laser dying fast) gives no lead time;
the predictor reports the step and its size instead.

**Policy.** Three states per lane: healthy (`μ̂ > μ_watch`, default +0.5 dB),
watch (`μ_drain < μ̂ ≤ μ_watch`, or a negative slope with fewer than 30 days
to drain), drain (`μ̂ ≤ μ_drain`, or burst check failing). Drain means the
SN6000 scenario's own sequence: withdraw routing first, then shut the port.

## Proposed design

Data model (pure, in a new `twinkit/linkphy.py`, so every network twin can
use it):

```python
@dataclass(frozen=True)
class FecCode:          # RS(544,514) over GF(2^10)
    n: int = 544; k: int = 514; t: int = 15; bits_per_symbol: int = 10

@dataclass(frozen=True)
class LanePhy:
    line_rate_gbps: float        # 106.25 for 100G PAM4 (to confirm per standard)
    snr_thr_db: float            # SNR at BER_thr
    ber_thr: float = 2.4e-4      # to confirm

@dataclass(frozen=True)
class LinkHealth:
    margin_db: float
    pre_fec_ber: float
    p_symbol: float
    mean_corrected_per_cw: float
    hist_per_s: tuple[float, ...]     # bins 0..15 and 16 = uncorrectable
    corrected_symbols_per_s: float
    p_cw_fail: float
    flr: float
    goodput_gbn: float
    goodput_sr: float

def link_health(margin_db, lane, code, frame_bytes, window_frames) -> LinkHealth
def estimate_margin(hist_counts, lane, code) -> tuple[float, float]   # μ̂, burst ratio
def theil_sen(ts, ys) -> float
def days_to_drain(samples, mu_drain) -> float | None
```

Use in the twins:

- **SN6000 gray link:** each scenario step gets a margin instead of a
  hand-set count, and its `symbol_errors_per_sec` and a new histogram field
  come from `link_health`. The step that says "FEC corrects everything" is at
  about +0.5 dB; the step that says "errors outrun correction" is at about
  −1.0 to −1.25 dB, where the go-back-N goodput loss matches the scenario's
  "the all-reduce takes nearly twice as long". Add one earlier step, the
  prediction: the margin trending down and a drain date, while every light
  is green.
- **PhysicsFabric:** the gray-failure toggle becomes a margin slider whose
  loss fraction is `flr`; the existing graded lab keeps its criteria, now
  computed from the margin.

## Implementation steps

1. Write `docs/spec_linkphy.md`: the derivation above with sources (IEEE
   802.3 clauses for RS(544,514), the BER threshold and lane rates; NVIDIA
   documentation for histogram counters and retransmission mode), and the
   200 Gb/s-per-lane question (IEEE 802.3dj adds an inner code on some
   optical interfaces, which changes where the threshold sits; settle it or
   restrict the twins to the 100 Gb/s-lane case with a label).
2. Write `twinkit/linkphy.py` and its tests: the table in this spec to three
   significant figures; `P_cw` monotone in margin; `estimate_margin`
   recovering the true margin within 0.01 dB from a histogram sampled from
   the binomial with a fixed seed; Theil–Sen on a synthetic ramp with
   outliers; `days_to_drain` on the 30-day example.
3. A seeded Monte Carlo check script (`scripts/check_linkphy.py`, not part of
   the trace) that draws codewords with independent and with bursty errors
   and confirms the closed form and the burst check.
4. Re-derive the SN6000 gray-link steps from margins; keep the prose,
   replace the counts, add the prediction step; update its tests.
5. Turn PhysicsFabric's toggle into a margin input; re-pin its trace tests and
   lab grades.
6. Leveled explanations (five levels) for "margin", "FEC histogram" and "the
   cliff".

## Acceptance criteria

- `link_health` reproduces the worked table and the four crossing margins in
  this spec to the stated precision.
- `estimate_margin` recovers margin within 0.01 dB on binomial histograms and
  flags a synthetic bursty histogram.
- The SN6000 trace's counts come from margins; no hand-set symbol-error count
  remains; its hero number (all-reduce slowdown) stays consistent with its
  narration.
- PhysicsFabric's gray loss is computed from a margin; its existing invariants
  (lossless Quantum-X800 by construction, status green under gray loss) still
  hold.
- Every standards number in the code carries a source line; anything not
  confirmed is labelled illustrative in the UI.

## Effort estimate with reasoning

**XL, deep reasoning (~400k to 700k tokens).** The arithmetic is short, but
getting it right needs a careful standards pass (KP4 thresholds, lane
rates, interleaving, the 802.3dj inner code), a Monte Carlo cross-check of
the closed form, an estimator with a statistical test, and re-authoring two
twins' traces and prose at five reading levels without breaking their
invariants or labs. Each of those needs reading and verification passes,
which is where the tokens go.

## Risks

- **Gaussian, independent errors are optimistic.** Real PAM4 links with
  decision-feedback equalizers have burst errors and Ethernet interleaves
  codewords across lanes; both move the cliff. The burst check exposes the
  first; the standards pass must settle the second.
- **Wrong threshold for 200 G lanes.** Mitigation in step 1: confine the
  twins to the confirmed case until the 802.3dj arrangement is sourced.
- **Over-precision.** The table has many digits; the twin should show the
  shape (the 1.2 dB cliff) and round the rest.
- **Changing a told story.** The SN6000 scenario's numbers are part of its
  narration and tests. Re-pin them in one commit with the prose.

## Status history

- 2026-12-04: Proposed. PAM4 and RS(544,514) chain, histogram and crossing
  margins computed while writing the spec.
- 2026-12-06 00:00 ET check: **In progress** after John's `8a5be8a` on `add-ai-factory-twins`. Built in PhysicsFabric only (`PhysicsFabric/backend/app/linkphy.py`, `MODEL.md`); the acceptance criterion that `DellPowerSwitchSN6000`'s symbol-error counts come from margins is not met, and the model is not in `twinkit`. Next step: move `linkphy.py` into `twinkit`, then drive the SN6000 trace's counts from margins with its hero number re-checked.
- 2026-12-12 00:00 ET check: still **In progress**. John's `15ddf9c5` touches it but adds no files; still missing twinkit/linkphy.py (the app copy was deleted) and docs/spec_linkphy.md. Next step: commit those files, then finish the rest.
- 2026-12-27: **In progress.** Built on HarneyHome: two opt-in 200 Gb/s lane types. Still missing: the prediction step, which would renumber the links and course stops. From HarneyHome's build reports; the code is not on GitHub.
- 2026-12-29: **Implemented.** Checked against the acceptance criteria: all
  five are met. The SN6000 trace's counts come from margins, and the prediction
  step is served beside the trace on `/api/linkforecast`, so no link or course
  stop is renumbered. The served prose that says eight 200G lanes to a port is
  decision 6 in `MERGE_SUMMARY.md` and was not changed.
