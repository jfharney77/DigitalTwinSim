# 200 Gb/s lanes and the margin forecast (DCI-033, 2026-12-26)

What this pass added to DCI-033: 200 Gb/s-per-lane PAM4 lane classes in
`twinkit/linkphy.py` (opt-in; the 100 Gb/s lane stays the default), the
SN6000 gray link moved onto Spectrum-6's lane rate, and the spec's prediction,
served beside the trace at `GET /api/linkforecast`.

## Sources read 2026-12-26

One NVIDIA manual page, and three IEEE P802.3dj task force documents: motions
and contributions, not the published standard (which is paywalled and was not
read). Every figure below that comes from the task force is labelled as such
in code and UI.

| Document | What it settled |
|---|---|
| [NVIDIA SN6000 hardware manual, specifications](https://networking-docs.nvidia.com/sn6000hw/specifications) | The lane count: 800 Gb/s ports on "4x 200G PAM4" lanes (SN6810-LD), and "8x 200G PAM4" per OSFP cage of two 800 Gb/s ports (SN6600-LD). It states no FEC mode and no BER |
| [Key motions, 16 May 2024](https://www.ieee802.org/3/dj/projdoc/KeyMotions_3dj_240516.pdf) | RS(544,514,10) the only FEC for 200 Gb/s-per-lane copper and backplane PMDs (May 2023 #6); an RS544-only "Bypass Inner FEC" option for the 500 m and 2 km single-wavelength optics (July 2023 #4); 4× RS codeword interleaving for 200GbE and 400GbE on 200G lanes (July 2023 #10); the March 2023 FEC baseline adopted (#5); BCH chosen for the 800G 10 km coherent PMD (July 2023 #5, not modelled) |
| [Patra et al., March 2023](https://www.ieee802.org/3/dj/public/23_03/patra_3dj_01b_2303.pdf) | RS(544,514) outer + Hamming(128,120) inner code; 113.3333 GBd without padding, 113.4375 GBd with 384 pad bits per 3,264 inner codewords; 226.875 Gb/s at the line; pre-FEC BER threshold 4.85E-3 from an AWGN simulation (slide 24) |
| [Bernier et al., October 2023](https://www.ieee802.org/3/dj/public/adhoc/optics/1023_OPTX/bernier_3dj_optx_01b_231019.pdf) | Mode_FECi (with the inner code) at 113.4375 GBd and Mode_FECo (RS only) at 106.25 GBd for 200GBASE-DR1 to 1.6TBASE-DR8. A proposal; whether Mode_FECo is optional or unspecified in the final text was not read |

Two passes read the March 2023 baseline and noted it differently: one recorded
RS(544,514) alone for the DR links and the inner code for FR4 only, the other
the inner code as the baseline with RS-only added later as an option (July
2023 #4). The code and the panel rest on the later motions, and do not say
which mode a given optic runs.

Not read and so not used: the final 802.3dj clause text; any NVIDIA page on
which FEC mode Spectrum-6 ports or LinkX optics run; Spectrum or ConnectX
histogram counter names (the spec asked for these; they remain unconfirmed).

## The lane classes

| Class | Lanes per 800G | Line | Into RS | Line threshold | SNR at threshold |
|---|---|---|---|---|---|
| `LANE_100G` (default) | 8 | 106.25 Gb/s (53.125 GBd) | same | 2.4e-4 | 17.66 dB |
| `LANE_200G` | 4 | 212.5 Gb/s (106.25 GBd) | same | 2.4e-4 | 17.66 dB |
| `LANE_200G_INNER` | 4 | 226.875 Gb/s (113.4375 GBd) | 212.5 Gb/s | 4.85e-3 | 14.90 dB |

212.5 × 128/120 × (3,264·128 + 384)/(3,264·128) = 226.875 exactly, so the
RS stream rate under the inner code follows from the baseline's own
padding.

**RS-only 200G.** Same code, same threshold (2.4e-4 is the KP4 code's
design input; the lane rate does not enter it under independent errors).
Per codeword nothing changes; per second everything doubles. The SN6000's
800 Gb/s port on 4×200G therefore counts exactly what 8×100G counted: every
served count in the gray-link trace is unchanged to the last digit (checked
on all steps, and on 141 margins from −2 to +1.5 dB while building).

**Inner-code 200G.** Modelled by its threshold only: a lane at margin μ over
the concatenated threshold hands the RS decoder the bit error ratio of an
RS-only lane at margin μ. That pins the two points the sources give (line BER
4.85e-3 ↔ RS-input 2.4e-4 at μ = 0) and is the simplest monotone map
through them. A soft-decision inner decoder makes the real curve steeper, so
the inner-code lane's cliff here is wider than the real one: illustrative
past the threshold. The model does not decode Hamming(128,120); a
hard-decision single-error-correcting decoder at a 4.85e-3 input leaves an
output BER of about 2.4e-3 (computed for this note, SEC-DED with odd
patterns of three or more miscorrected), ten times the RS threshold, so the
4.85e-3 figure is a soft-decision result and a hard-decision model would
contradict the source; that is why none was used. On this model the
inner code is worth 2.76 dB of SNR.

**Estimation on the inner-code lane** reads margin against the RS decoder's
own threshold (`LanePhy.rs_ber_thr`), because the switch's histogram counts
the RS decoder's corrections.

## The forecast

`app/linkforecast.py`. A steady week at +1.5 dB, a 20-day straight drift to
+0.5 dB (−0.05 dB/day), a ±0.03 dB daily sine; all illustrative. Hourly
samples are `estimate_margin` of the hour's expected histogram on one
200 Gb/s lane (exact, so the sine is the only scatter); Theil–Sen over a
7-day window; `days_to_drain` to 0 dB and to the trace's −1.25 dB;
`lane_state` with the spec's defaults (watch +0.5 dB, drain 0 dB, 30-day
horizon).

| Day | Margin | Slope (dB/day) | To drain | To gray | State | Corrected/s (port) | Tail bin |
|---|---|---|---|---|---|---|---|
| 0 | +1.500 | 0 | — | — | healthy | 15.8 M | 7 |
| 5 | +1.262 | −0.0419 | 30.1 | 60.0 | healthy | 25.1 M | 8 |
| 6 | +1.198 | −0.0488 | 24.5 | 50.2 | watch | 28.3 M | 8 |
| 20 | +0.500 | −0.0500 | 10.0 | 35.0 | watch | 95.2 M | 12 |

Day 0 and day 20 count what the trace's steady and degrade steps count.

## Deviations from the spec

| Spec | Built | Why |
|---|---|---|
| "an 800 Gb/s port on eight 200 Gb/s lanes" (Motivation) | four 200 Gb/s lanes | 8 × 200 = 1,600; an 800 Gb/s port is 4×200G (NVIDIA's manual). The engine's served prose also says "800 Gb/s per port (8x 200G PAM4)"; left alone because it is golden-pinned prose outside this item; owner to reword |
| "1.7e11 RS symbols per second" on that port | 4 × 2.13e10 = 8.5e10 RS symbols/s (8 × 1.06e10 on 100G lanes) | follows from the corrected lane count; the spec's figure is for 1.6 Tb/s |
| "Add one earlier step, the prediction" | a route and a panel beside the trace | a step at the front renumbers every `#step=` link, tour stop and course stop |
| "settle the 802.3dj inner code or restrict to 100G" | RS-only 200G settled; inner code by threshold only, labelled | the final standard's text was not readable; the inner decoder's transfer curve is not public in the documents read |
| Confirm counter names for Spectrum/ConnectX histograms | not done | the one NVIDIA page read (the hardware manual) names none |

## Second implementation

`tools/linkphy_lanes_check.py` imports nothing from twinkit: Newton on log
BER for the thresholds, exact integer binomials in 50-digit Decimal for the
codeword tail, its own bisection for the crossings, and a seeded PAM4
simulation (400,000 symbols per class) of the threshold BER. Compared in
`twinkit/tests/test_linkphy.py::test_second_implementation_agrees_on_every_lane_class`:
thresholds to 1e-9 dB, counts to 1e-9 relative, crossings to 1e-6 dB, the
simulated BER within 15 % (observed 2.36e-4, 2.30e-4, 4.95e-3).
