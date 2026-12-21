# Spare trays in the NVLink domain (DCI-263)

The panel "How many trays to hold back as spares" under the assembly trace,
served by `GET /api/spares`. Code: `backend/app/spares.py` (the chain, the
goodput, the crossovers, the prose), `tools/nvl72_spares_tables.py` (the same
results by other methods, sharing only the constants),
`backend/tests/test_spares.py` (the two compared, two event simulations
against both, the catalog item's tables pinned).

Every rate below is an estimate. NVIDIA says the rack has shipped (its
results of 17 November 2026, as `status_watch.json` records them) and has
published no failure rate and no repair time for it. The result is given as
crossover repair times a reader can move, not as one recommended layout.

## The question

The trace ends with the tray returned to service. NVIDIA says "the compute
tray must be taken offline during maintenance" (developer blog, January 5,
2026; `VERIFICATION.md`). The 72 GPUs of one rack are joined by NVLink on the
rack's spine, and that domain ends at the rack. A job laid out across it
cannot replace a missing tray with one from the next rack. So:

- a job on all 18 trays stops for the whole repair;
- a job on 17 restarts from its checkpoint on the idle tray within minutes,
  and gives up one eighteenth of the rack all the time.

## What is sourced and what is not

| Input | Value | Standing |
|---|---|---|
| Compute trays in the rack, GPUs per tray | 18, 4 | NVIDIA (72 GPUs in 18 trays), as `catalog.py` states it |
| Unexpected interruptions, window, GPUs | 419 in 54 days on up to 16K H100 GPUs | Meta, "The Llama 3 Herd of Models", arXiv 2407.21783, section 3.3.4 and Table 5, PDF read 2026-12-19. The paper also gives 466 interruptions in all (47 planned) and attributes about 78% of the unexpected ones to hardware |
| Tray failure rate `λ` | 419 / 54 / 16,384 × 4 = 1.8944 × 10⁻³ per day (one in 528 days) | **derived, for another machine**: an estimate for this tray. "16K" is taken as 16,384 |
| Harsher case | 3 × `λ` | **estimate** |
| Mean time to return a tray `T` | 4, 8, 24, 72, 168 h | **estimate** |
| Crews `r` | 1, with 2 shown | **estimate** |
| Checkpoint write `C` | 5 min | **estimate** |
| Restart `R` | 15 min | **estimate** |

Two things make `λ` a high anchor for repairs. It counts software
interruptions (54 of the 419 were software bugs), and it counts every
interruption as a tray that must be pulled, when many clear with a restart.
A lower repair rate lengthens every crossover in inverse proportion (below).

The trace's hands-on times (40 s for a bay swap, illustrative) are a small
part of any `T` here. `T` is fault to tray back in the job: drain, diagnosis,
the swap, the whole-tray test, and above all any wait for a part.

## The chain

`n = 18` trays. Each fails at rate `λ` while powered, idle ones included.
Repair is exponential with mean `T`; at most `r` trays are in repair at once.
The number of trays down, `j`, is a birth-death chain:

    j → j + 1 at rate (n − j) λ
    j → j − 1 at rate min(j, r) / T

A birth-death chain satisfies detailed balance, `π_j (n − j) λ =
π_{j+1} min(j + 1, r) / T`, so

    π_j = π_0 ∏_{i=0}^{j−1} (n − i) λ T / min(i + 1, r),   Σ π_j = 1.

With one crew, `π_j = π_0 · n!/(n − j)! · ρ^j`, `ρ = λT`. With a crew per
tray the trays are independent and `π_0 = (1/(1 + ρ))^n`, which a test checks.

## The job

A job on `m ≤ n` trays can run while at least `m` are up:

    A(m) = Σ_{j=0}^{n−m} π_j.

While it runs, a failure of any of its `m` trays interrupts it, at rate
`Λ = mλ`. A failure of an idle tray does not. Each interruption costs the
restart `R` and on average half a checkpoint interval of work; each interval
`τ` costs one checkpoint `C`. To first order in `Λτ` the wasted share is

    W(τ) = C/τ + Λ (τ/2 + R),

minimised at Young's interval `τ* = √(2C/Λ)`, where `W = √(2CΛ) + ΛR`.

Goodput, as a share of the whole rack:

    G(m) = (m/n) · A(m) · (1 − W(m)).

If a failure leaves fewer than `m` trays up, the job waits. That wait is in
`A(m)` and is not counted again in `W`.

## Two approximations, and how each was checked

**The waste is first order.** For exponential interruptions the expected time
to finish one segment (`τ` of work, then a checkpoint) is exact:

    E = (1/Λ + R) (e^{Λ(τ + C)} − 1),

because each attempt either completes or is cut short, a restart can itself
be interrupted, and the attempts are independent. The exact useful share is
`τ/E`. The tool maximises it by golden-section search. Young's waste is
higher than the exact minimum by 0.007 to 0.027 points in every row shown,
the best interval is within 1% of `τ*`, and no crossover moves by 0.1 h.

**`A(m)` and `1 − W(m)` are multiplied.** That treats "can run" and "is
wasting time" as independent. The tool's second simulation does not: it plays
the job (work, checkpoint, interruption, restart, waiting for a tray) on the
simulated chain and measures the work kept. At baseline and 72 h it gives
88.44%, 92.10% and 87.50% for 18, 17 and 16 trays against the closed form's
88.42%, 92.09% and 87.49% (20,000 simulated years, seed in the tool). At
three times the rate and 168 h, where the job is down two thirds of the time,
the gap is at most 0.17 points and the order of the rows is the same.

## Why the crossovers land where they do

Holding one more tray back (going from `k` spares to `k + 1`) gives up
`1/(n − k)` of the job. It wins back the time exactly `k + 1` trays are down,
which for small `ρ` is about

    π_{k+1} ≈ n!/(n − k − 1)! · ρ^{k+1} / ∏_{i=1}^{k+1} min(i, r).

Setting the two equal:

- First spare, any crew count: `nρ = 1/n`, so `T = 1/(n²λ)` = 39.1 h at
  baseline. Exact: 41.1 h.
- Second spare, one crew: `n(n − 1)ρ² = 1/(n − 1)`, so `T` = 175.7 h. Exact:
  204.9 h. With two crews the left side halves and `T` = 248.4 h; exact 305.4 h.

The rule of thumb is always short, because it ignores `π_0 < 1` and the
higher states. It shows the scaling: `ρ = λT` is what matters, so **every
crossover moves as `1/λ`**. Three times the rate gives 13.6 h and 68.1 h,
ratios of 3.02 and 3.01 (not exactly 3, because `W` also depends on `λ`). A
repair rate half the baseline would put the first crossover near 82 h.

## Results

Everything between the markers is written by
`tools/nvl72_spares_tables.py --write` and checked by `--check` and by
`test_the_spec_documents_tables_are_the_tools`.

<!-- tables:begin -->
Share of time a job on m trays can run, A(m), one crew:

| Rate | T (h) | m = 18 | m = 17 | m = 16 | m = 15 |
|---|---|---|---|---|---|
| baseline | 4 | 0.9943 | 1.0000 | 1.0000 | 1.0000 |
| baseline | 8 | 0.9886 | 0.9999 | 1.0000 | 1.0000 |
| baseline | 24 | 0.9660 | 0.9989 | 1.0000 | 1.0000 |
| baseline | 72 | 0.8983 | 0.9902 | 0.9991 | 0.9999 |
| baseline | 168 | 0.7653 | 0.9480 | 0.9891 | 0.9979 |
| three-times | 4 | 0.9830 | 0.9997 | 1.0000 | 1.0000 |
| three-times | 8 | 0.9660 | 0.9989 | 1.0000 | 1.0000 |
| three-times | 24 | 0.8983 | 0.9902 | 0.9991 | 0.9999 |
| three-times | 72 | 0.7002 | 0.9151 | 0.9773 | 0.9943 |
| three-times | 168 | 0.3459 | 0.5936 | 0.7611 | 0.8677 |

Goodput G(m), percent of the rack, 1 crew (best in bold):

| Rate | T (h) | m = 18 | m = 17 | m = 16 | m = 15 |
|---|---|---|---|---|---|
| baseline | 4 | **97.87** | 93.00 | 87.57 | 82.14 |
| baseline | 8 | **97.31** | 92.99 | 87.57 | 82.14 |
| baseline | 24 | **95.08** | 92.90 | 87.57 | 82.14 |
| baseline | 72 | 88.42 | **92.09** | 87.49 | 82.13 |
| baseline | 168 | 75.32 | **88.16** | 86.62 | 81.96 |
| three-times | 4 | **95.57** | 91.88 | 86.57 | 81.23 |
| three-times | 8 | **93.92** | 91.80 | 86.57 | 81.23 |
| three-times | 24 | 87.34 | **91.01** | 86.49 | 81.23 |
| three-times | 72 | 68.08 | 84.10 | **84.61** | 80.77 |
| three-times | 168 | 33.63 | 54.55 | 65.89 | **70.49** |

Goodput G(m), percent of the rack, 2 crews (best in bold):

| Rate | T (h) | m = 18 | m = 17 | m = 16 | m = 15 |
|---|---|---|---|---|---|
| baseline | 4 | **97.87** | 93.00 | 87.57 | 82.14 |
| baseline | 8 | **97.31** | 92.99 | 87.57 | 82.14 |
| baseline | 24 | **95.13** | 92.95 | 87.57 | 82.14 |
| baseline | 72 | 88.87 | **92.57** | 87.55 | 82.14 |
| baseline | 168 | 77.58 | **90.80** | 87.35 | 82.12 |
| three-times | 4 | **95.59** | 91.89 | 86.57 | 81.23 |
| three-times | 8 | **93.97** | 91.85 | 86.57 | 81.23 |
| three-times | 24 | 87.79 | **91.47** | 86.55 | 81.23 |
| three-times | 72 | 71.58 | **88.42** | 86.13 | 81.18 |
| three-times | 168 | 47.04 | 76.31 | **82.02** | 79.99 |

Crossover repair times, hours (Young's waste, then the exact renewal waste):

| Rate | Crews | 18 to 17 | 17 to 16 | 18 to 17, exact | 17 to 16, exact |
|---|---|---|---|---|---|
| baseline | 1 | 41.1 | 204.9 | 41.1 | 204.9 |
| baseline | 2 | 41.1 | 305.4 | 41.1 | 305.4 |
| three-times | 1 | 13.6 | 68.1 | 13.6 | 68.1 |
| three-times | 2 | 13.6 | 101.4 | 13.6 | 101.4 |

Checkpoint interval and waste (Young, then exact):

| Rate | m | Young interval (h) | Young waste | best interval (h) | exact waste | difference (points) |
|---|---|---|---|---|---|---|
| baseline | 18 | 10.83 | 1.57% | 10.78 | 1.57% | +0.008 |
| baseline | 17 | 11.14 | 1.53% | 11.09 | 1.52% | +0.008 |
| baseline | 16 | 11.49 | 1.48% | 11.43 | 1.47% | +0.007 |
| baseline | 15 | 11.86 | 1.43% | 11.81 | 1.43% | +0.007 |
| three-times | 18 | 6.25 | 2.77% | 6.20 | 2.75% | +0.027 |
| three-times | 17 | 6.43 | 2.69% | 6.38 | 2.67% | +0.025 |
| three-times | 16 | 6.63 | 2.61% | 6.58 | 2.58% | +0.023 |
| three-times | 15 | 6.85 | 2.52% | 6.79 | 2.50% | +0.022 |

Trays down at the baseline rate and 72 h, one crew: 0 down 0.8983, 1 down 0.0919, 2 down 0.0089, 3 down 0.0008.
<!-- tables:end -->

Reading them:

- At the baseline rate, no spare is best up to a day of repair time, and one
  spare from 72 hours on. A second spare never wins inside a week.
- At three times the rate and a week, three spares win and the rack delivers
  70%. A second crew with two spares delivers 82%: there the crew is worth
  more than any spare.
- The checkpoint interval moves from 10.8 to 11.9 hours across the four
  layouts and the waste from 1.57% to 1.43%. The spare decision is about
  repair time, not checkpoint tuning.
- A job that must use 16 trays (64 GPUs) for its layout pays 4.6 points
  against 17 at baseline and 72 h.

## Differences from the catalog item

| Catalog item | Here | Why |
|---|---|---|
| `λ` typed as 1.894 × 10⁻³ per day | computed from 419, 54, 16,384 and 4: 1.89435 × 10⁻³ | The typed value moves five cells of the item's own goodput table by 0.01 to 0.02 points; the computed one reproduces every cell |
| Goodput table omits 3 × at 4 h | 95.57, 91.88, 86.57, 81.23 | Filled in |
| Rule of thumb for the second spare: 176 h | 175.7 h, and 248.4 h with two crews | The same formula, with the crews' factor added |
| Monte Carlo over 10⁵ simulated years, marked slow | 20,000 years in the test, 10⁵ by `--simulate` | 20,000 holds the item's 0.002 tolerance in about half a second; no slow marker is registered in this repo |
| Monte Carlo checks `A(m)` only | also a job simulation that measures goodput | `A(m)` was already exact; the product `A · (1 − W)` was the untested step |
| Young's formula taken as given | compared with the exact renewal formula | See above; within 0.03 points |
| `/api/spares` with the inputs as query parameters | the whole grid in one answer, and `custom` for query parameters | A static build can only snapshot answers it can enumerate (`docs/STATIC_HOSTING.md`); the panel reads the grid |
| A leveled tour question | the question and its answer are in the panel, leveled at 1, 3 and 5; the tour is unchanged | The tour already asks its one question, on the beat before the signature step, and `tests/test_tour.py` holds it to one. This question is answered by the table, so it sits beside it |
| "Look for any NVIDIA or Dell figure for tray failure or service time" | none used | None was found in the pages this twin has read; no wider search was made |
| `SpareInputs` as a dataclass | a `NamedTuple` | As `app/wear.py` |

## Not modelled

- Correlated failures: a cooling or power fault that takes several trays.
- What the other 17 trays do while one is out. NVIDIA says the tray is taken
  offline and does not say whether the NVLink switch trays keep the rest of
  the domain running. The model assumes they do.
- Failures of the nine NVLink switch trays, the power shelves or the rack's
  coolant loop, which stop the job whatever the spares.
- A job that shrinks and keeps running on fewer trays.
- The cost of the idle tray's power, or of the capital it represents.
