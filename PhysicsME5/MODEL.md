# PhysicsME5 durability model

What `twinkit/durability.py` computes for this app (it lived in
`backend/app/durability.py` until 2026-12-10, when DCI-008 lifted it into
`twinkit/` unchanged so DellPowerScale could share it), where each input comes from, how
it was checked, and what it leaves out. Added for DCI-008 on 2026-12-05.
Every figure this model produces is the simulator's illustration. None is a
Dell durability figure, and the page says so beside the numbers.

## What is computed

For the one RAID group the simulator builds:

- **MTTDL**: the mean time until the group loses data, in years.
- **P(loss in 1 year)** and **P(loss in 5 years)**.
- **The dominant loss path**, in words.
- The same three for the same drives at RAID 5, 6 and 10, with usable capacity.

Two MTTDL figures are always shown as a range. The low one treats the drive
datasheet's unrecoverable-read-error ceiling as the real error rate. The high
one ignores unreadable sectors. A third figure applies a correlated-failure
factor. The UI rounds all of them to one significant figure.

## The chain

A continuous-time Markov chain. Drives fail independently at a constant rate
λ per hour. Redundancy is restored at rate μ = 1 / (mean repair time).

**Parity groups (RAID 5, RAID 6, any k+m).** n members, f tolerated. State i
is the number of members missing, 0 to f.

    i → i+1   at (n − i)·λ·c_i        for i < f      (c_0 = 1, c_i = c for i ≥ 1)
    f → LOSS  at (n − f)·λ·c                          (one failure too many)
    i → i−1   at μ                    for 1 ≤ i < f
    f → f−1   at μ·(1 − p)                            (critical rebuild succeeds)
    f → LOSS  at μ·p                                  (critical rebuild meets a URE)

One rebuild runs at a time, because that is what this engine does
(`rebuild_queue` in `engine.py`), so the repair rate is μ in every degraded
state and not i·μ.

**Mirrors (RAID 1, RAID 10).** P pairs. State k is the number of pairs
running on one drive, 0 to P.

    k → k+1   at 2·(P − k)·λ·c_k      (a drive in a healthy pair fails)
    k → LOSS  at k·λ·c                (the partner of a degraded pair fails)
    k → k−1   at μ·(1 − p)
    k → LOSS  at μ·p                  (the copy from the partner meets a URE)

This is the real RAID 10 rule: a second failure is fatal only if it is the
partner. The trace engine deliberately plays the unlucky case instead (any
second failure hits the degraded mirror, and its log says so). The two differ
on purpose: the trace shows the guarantee, this model prices the odds.

**The URE term.** A rebuild with no redundancy left has to read every bit it
needs. A drive specified at one unrecoverable sector per B bits read fails
each bit independently with probability 1/B, so

    p = 1 − (1 − 1/B)^bits ≈ 1 − exp(−bits / B)

with bits = (drives read) × (drive bytes) × 8. A parity rebuild in state f
reads the n − f survivors. A mirror rebuild reads one drive. A URE while
redundancy remains (RAID 6 with one member out) is repaired from the other
parity and is not a loss. The transition sits where Greenan, Plank and Wylie
draw it in their Figure 2 (from the last tolerated state to loss).

**Repair time.** One drive's capacity at the constants table's unloaded
rebuild rate (`hdd_rebuild_mbps`, `ssd_rebuild_mbps`), which is the same
arithmetic the trace uses. A build with no hot spare adds
`replacement_delay_h`.

**Rates from AFR.** AFR is the fraction of drives failing in a year, so
λ = −ln(1 − AFR) / 8760.

## Solving it

MTTDL is the mean time to absorption from state 0. `absorb()` computes it by
state elimination: every state becomes a mean holding time and a set of jump
probabilities, and transient states are removed one at a time by rerouting
paths through them. A path i → k → i becomes a self-loop, removed by dividing
by the probability of not looping, which is computed as the sum of the other
probabilities and never as 1 − loop. Nothing is subtracted anywhere. That
matters: the answers are near 10^10 hours from rates near 10^−6 and 10^−2, and
a floating-point linear solve of (−Q)t = 1 loses digits to cancellation
there. The same pass yields the split between the two loss states, which is
how the dominant path is named.

The solver is general. It is not the textbook shortcut, and it is compared
with the shortcut below.

## Closed forms it is checked against

For a birth-death chain with birth rates b_0..b_f (b_f is absorption) and
death rates d_1..d_f, the mean time from 0 to absorption is

    T = Σ_{k=0..f} Σ_{j=0..k} (1/b_j) · Π_{i=j+1..k} (d_i / b_i)

**Single parity, no URE** (f = 1): T = 1/b_0 + 1/b_1 + d_1/(b_0 b_1), which is

    MTTDL = ((2n − 1)λ + μ) / (n(n − 1)λ²)  ≈  μ / (n(n − 1)λ²)

the canonical form (Greenan, Plank and Wylie, section 2, read 2026-12-05).

**Dual parity, no URE** (f = 2): six terms, the largest of which is

    MTTDL ≈ μ² / (n(n − 1)(n − 2)λ³)

The dropped terms are of relative size nλ/μ, so the shortcut is within 1 %
when μ ≥ 400·n·λ. Every preset this app ships satisfies that
(`test_the_shortcut_holds_for_every_build_this_app_ships`).

**Single parity with URE**, derived by hand. Let T_0, T_1 be the mean times
from states 0 and 1, b_0 = nλ, b_1 = (n − 1)λc.

    T_0 = 1/b_0 + T_1
    T_1 = 1/(b_1 + μ) + [μ(1 − p)/(b_1 + μ)]·T_0

Substituting: T_0·(b_1 + μp)/(b_1 + μ) = 1/b_0 + 1/(b_1 + μ), so

    MTTDL = (b_0 + b_1 + μ) / (b_0·(b_1 + μp))

At p = 0 this is the canonical form. At p = 1 it is 1/b_0 + 1/(b_1 + μ): no
protection, plus the hours the doomed rebuild runs. The share of losses that
are the URE path is μp / (b_1 + μp).

## How it was verified

`twinkit/tests/test_durability.py` (the chain: closed forms, rational
solve, Monte Carlo, limits, properties) and `backend/tests/test_durability.py`
(this app's builds, worked examples and wiring), 29 test functions between
them before the cross-node chain was added:

1. Closed forms above, to 1e-9 relative, over random n, λ, μ, p, c.
2. The textbook shortcuts within 1 % (the spec's acceptance check).
3. An exact rational solve of (−Q)t = 1 with `fractions.Fraction`, sharing
   no code with `absorb()`, for parity chains with f up to 3 and mirror
   chains up to 12 pairs.
4. A seeded Monte Carlo walk of three chains (20,000 walks each): mean time
   within 3 %, URE share within 1.5 points.
5. Limiting cases: f = 0 gives 1/(nλ); μ = 0 gives the sum of successive
   failure times; p = 1; AFR = 0; B infinite.
6. Properties over random parameters: lower AFR, more parity and (without the
   URE term) faster rebuilds each raise MTTDL; the URE term and the
   correlated factor never raise it.
7. The worked examples below.

## Worked examples

Eleven 20 TB 7.2k drives, one spare (the "RAID 6 capacity" preset's drives).
λ = −ln(1 − 0.0157)/8760 = 1.8064e-6 /h. Rebuild 20,000 GB at 50 MB/s =
111.1 h, μ = 9.0e-3 /h.

- RAID 5, no URE: (21 × 1.8064e-6 + 9.0e-3) / (110 × 3.2631e-12) = 2.518e7 h
  = 2,874 years.
- RAID 5, URE: the rebuild reads 10 drives = 1.6e15 bits, p = 1 − e^−1.6 =
  0.798. MTTDL = 9.0379e-3 / (1.987e-5 × 7.200e-3) = 6.317e4 h = 7.2 years.
  P(loss in a year) = 1 − e^(−1/7.21) = 13 %.
- RAID 6 on the same drives: about 3,800 years with the URE term, about 1.6
  million without.

So on large drives single parity is dominated by the unreadable-sector path:
four losses in five happen on the first rebuild, not on a second drive
failure. That is the result the spec asks the model to reproduce, and it is
the argument for dual parity. Note also that RAID 10 comes out well below
RAID 6 here (tens to hundreds of years with the URE term): every mirror
rebuild is an unprotected read of one whole drive.

## Inputs and their sources

| Constant | Value | Source | Read |
|---|---|---|---|
| `hdd_afr_pct` | 1.57 % / year | Backblaze Drive Stats for 2024, all models, 298,954 drives. https://www.backblaze.com/blog/backblaze-drive-stats-for-2024/ | 2026-12-05 |
| `ssd_afr_pct` | 0.90 % / year | Backblaze SSD Edition 2023 mid-year, lifetime AFR, 3,144 boot SSDs. https://www.backblaze.com/blog/ssd-edition-2023-mid-year-drive-stats-review/ | 2026-12-05 |
| `hdd_ure_bits` | 1e15 bits | Seagate Exos X20 datasheet: "Nonrecoverable Read Errors per Bits Read: 1 sector per 10E15". Same sheet: AFR 0.35 %, MTBF 2,500,000 h. https://www.seagate.com/content/dam/seagate/migrated-assets/www-content/datasheets/pdfs/exos-x20-channel-DS2080-2111US-en_US.pdf | 2026-12-05 |
| `ssd_ure_bits` | 1e17 bits | Estimate. No datasheet was read. | |
| `replacement_delay_h` | 24 h | Estimate. | |
| `correlated_failure_factor` | 2 | Estimate anchored to Schroeder and Gibson, FAST '07: two replacements within 10 hours about twice as likely as independence predicts, four times within one hour; weighted average replacement rate 3.4 times the datasheet AFR. https://www.usenix.org/legacy/event/fast07/tech/schroeder/schroeder_html/index.html | 2026-12-05 |

All six are flagged `estimated` in `constants.py`. The measured figures are
real, but they are another fleet's drives, and applying them to an ME5 is
this model's choice. The model's critique is Greenan, Plank and Wylie, "Mean
time to meaningless: MTTDL, Markov models, and storage system reliability",
HotStorage '10,
https://www.usenix.org/legacy/event/hotstorage10/tech/full_papers/Greenan.pdf
(read 2026-12-05). No Dell rebuild guidance or Dell durability figure was
found or used.

## From MTTDL to a probability

P(loss within t) = 1 − exp(−t / MTTDL) is exact only if the time to loss is
exponential. It is very nearly so when repairs are short beside the time
between failures (μ ≫ nλ), because the chain then returns to state 0 many
times and each return is a fresh, memoryless trial. The shipped presets have
μ/(nλ) above 400, and the slowest group the page can build (24 × 20 TB with
no spare) is still about 170. When the URE term makes the first rebuild likely to fail,
the time to loss is close to the time to the first failure, which is itself
exponential. So the formula holds across the app's range.

## Where the model is optimistic

- **Independent, constant-rate failures.** Field data rejects both
  (Schroeder and Gibson: decreasing hazard, strong autocorrelation). The
  correlated figure moves one rate by a factor of 2; it is a gesture at this,
  not a fit.
- **A spare is always available.** With at least one hot spare the model
  never runs out. The engine can.
- **Only drives fail.** Controllers, enclosures, firmware, operator error and
  site loss are not in the chain, and in practice they bound durability long
  before 10^6 years.
- **Rebuild at the unloaded rate.** A busy array rebuilds slower (the trace
  shows that); the durability figure uses the unloaded rate.
- **One group.** A real ME5 would split 24 drives into several smaller
  groups. Several groups fail sooner in total, each is smaller.

## Where it is pessimistic

- **The URE ceiling used as a rate.** The datasheet value is a guaranteed
  maximum. Drives generally do better, which is why the no-URE figure is shown
  beside it.
- **Any URE in a critical rebuild counts as losing the group.** In practice
  it loses a sector or a stripe. Greenan, Plank and Wylie also point out that
  only the not-yet-rebuilt part of the failed drive is exposed.
- **No scrubbing.** Background media scans find and repair latent errors
  while redundancy still exists.

## Known artefacts

- **Memoryless repair.** Rebuild time is exponential with the right mean, so
  the model forgets rebuild progress. Real rebuilds take a nearly fixed time.
- **MTTDL can fall when the rebuild gets faster.** For single parity,
  dMTTDL/dμ has the sign of b_1(1 − p) − p·b_0, which is negative when
  p > b_1/(b_0 + b_1), a little under one half. MTTDL counts the hours a
  doomed rebuild runs as hours without loss, so a slower rebuild postpones a
  loss that was coming anyway. The chance that one failure ends in loss,
  (b_1 + μp)/(b_1 + μ), always falls as μ rises. Both facts are tests. The
  effect on the displayed figure is hours in years.
- **MTTDL is a mean over an infinite horizon.** "3,800 years" says nothing
  about year 3,800. Read it as: of 3,800 such arrays, about one a year loses
  data. Greenan, Plank and Wylie argue for expected bytes lost per usable
  terabyte over a mission time instead; this model does not compute it.

## ADAPT (DCI-089)

ADAPT 8+2 and 16+2 tolerate two failures per stripe, so `durability_of`
solves the RAID 6 chain, `parity_chain(n, tolerance=2)`, over all n drives
of the group with ADAPT's own repair time and no wait for a replacement (the
spare space is already there):

    repair hours = u × C × 1000 ÷ (R × 3.6),   R = (n − 1) × b ÷ (k + 1)

with b the rebuild constant read per drive (50 MB/s for spindles, an
estimate), k the stripe's data width and u the allocated share. The chain is
the conservative side in one known way: stripes are scattered, so a second
failure leaves only the stripes that held both lost drives critical, and
Dell's Administrator's Guide ("ADAPT reconstruction") says those are
repaired first, in a phase "much faster" than the rest. The chain treats the
whole group as critical for the whole window instead. Dell gives no figure
for that first phase, so it is not modelled. The ADAPT figure is solved over
one more member than RAID 6 with a hot spare on the same drives, which costs
it a little; the shorter repair wins by a wide margin.

## Not built

- Erasure coding across nodes with two failure domains is built in
  `twinkit.durability.node_chain` and used by DellPowerScale's protection
  explorer (`DellPowerScale/MODEL.md`), not by this app.
- ADAPT's critical-stripes-first phase after a second failure (above).
- Wear-dependent failure rates (DCI-023's wear as an input to λ).
