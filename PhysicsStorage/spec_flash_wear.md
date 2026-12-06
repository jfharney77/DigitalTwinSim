# Flash write amplification and wear (DCI-023)

What `backend/app/flash.py` computes, why, where each input comes from, how it
was checked, and what it leaves out. Added 2026-12-05. The model is the
simulator's illustration of one mechanism. It is not any Dell array's measured
behaviour, and the page never attributes the curve to a product by name.

The model is **off unless a scenario sets `flash`** (`Scenario.flash`, a
`FlashSettings` with two optional dials). Every scenario written before it
exists leaves it off, so every earlier trace is byte-identical
(`tests/test_trace_digests.py` pins them). The guided scenario and lab
`same-load-fuller-array` turn it on.

## 1. One log-structured layer

Flash cannot overwrite in place. A changed page is written to an erased page
at the log's frontier and the old copy becomes invalid. Space is recovered a
block at a time: a cleaner picks a victim block, copies its still-valid pages
to the frontier and erases it.

Real arrays stack two such logs (the array's own, then each SSD's flash
translation layer). The model has one layer with one spare factor, and that
is a stated limitation (section 8).

- `P`: physical pages the log cycles through.
- `D`: live pages after data reduction.
- `alpha = D / P`, the live fraction. The engine already measures `used_pct`
  against effective (post-reduction) capacity and the log owns `o` times that
  capacity again as over-provisioning, so
  `alpha = (used_pct / 100) / (1 + o)`. Snapshots are in `used_tb`, so they
  raise alpha; a delete lowers it on the tick it lands.
- Host writes are uniform random overwrites of live pages.

If a victim still holds a fraction `x` of valid pages, each cleaning frees
`(1 - x) B` pages for host data at the cost of `x B` copies, so

    WA = flash pages programmed / host pages written = 1 / (1 - x)

## 2. Closed form for oldest-first (FIFO) cleaning

Under FIFO a block is cleaned after the frontier has programmed all `P` pages
since the block was filled. A fraction `1 - x` of those were host writes, so
`P (1 - x)` host writes landed while the block aged, and each hit a given
live page with probability `1/D`. A page survives with probability
`(1 - 1/D)^(P (1 - x))`, which tends to `exp(-(1 - x) / alpha)`. In steady
state the survivors are `x` itself:

    x = exp(-(1 - x) / alpha)

`x = 1` always solves this. The meaningful root for `alpha < 1` is
`x = -alpha W0(-(1/alpha) e^(-1/alpha))`, the principal branch of Lambert W.
This is Desnoyers' Equation 4 with his `alpha = T/U` being the reciprocal of
ours (P. Desnoyers, "Analytic Modeling of SSD Write Performance", SYSTOR '12,
ACM 978-1-4503-1448-0/12/06; text read 2026-12-05).

**Solver.** `f(x) = x - e^(-(1 - x)/alpha)` is concave, negative at 0 and
zero at 1, so it has one root below 1 and `f' > 0` up to it. Newton from
`x = 0` therefore climbs monotonically and cannot overshoot onto the trivial
root (`test_newton_climbs_monotonically_from_zero`). Alpha is clamped to
`[0.05, 0.98]` (`alpha_floor`, `alpha_clamp`): below 0.05 WA differs from 1
by under 3e-9, and at 0.98 WA is about 25, the divergence guard.

| alpha | x | WA |
|---|---|---|
| 0.50 | 0.203 | 1.26 |
| 0.60 | 0.324 | 1.48 |
| 0.70 | 0.467 | 1.88 |
| 0.80 | 0.629 | 2.69 |
| 0.85 | 0.716 | 3.52 |
| 0.90 | 0.807 | 5.18 |
| 0.95 | 0.902 | 10.17 |

Checks in `tests/test_flash.py`: the fixed point is satisfied and is not 1;
Newton agrees with bisection and with the Lambert W form; it converges in a
handful of steps across the clamp range; and it reproduces Desnoyers'
Table 1 (spare factor `Sf = 1 - alpha` of 0.03, 0.07, 0.11, 0.17, 0.23 gives
16.837, 7.318, 4.725, 3.129, 2.371) to within 6e-4.

The often quoted `WA ~ (1 + rho) / (2 rho)`, `rho = (P - D)/D`, gives 2.50 at
alpha 0.8 and 10.0 at 0.95 but 1.0 at 0.5, where the log really writes 1.26.
The twin uses the closed form, not the approximation.

## 3. Checked against a log that is actually cleaned

`backend/app/gc_sim.py` is a seeded, pure simulation (a 64-bit LCG, no
imports beyond `typing`) that the engine never imports. It writes every live
page once, overwrites uniformly at random, and cleans when erased blocks fall
below a reserve, with either FIFO or greedy (fewest valid pages) victims.
Warm-up and measurement are counted in whole turns of the log.

Erased blocks in reserve hold no data, so the flash the log cycles through is
less than the total. The simulation measures that instead of guessing it and
applies two finite-block corrections (the module docstring derives both); the
result is `alpha effective`. Regenerate with
`cd PhysicsStorage/backend && python3 -m app.gc_sim` (about a minute).
Seed 0, 256 blocks of 64 pages, reserve 2:

| alpha nominal | alpha effective | WA closed form | WA FIFO sim | sim / closed | WA greedy sim | greedy / closed |
|---|---|---|---|---|---|---|
| 0.30 | 0.3014 | 1.043 | 1.044 | 1.000 | 1.034 | 0.991 |
| 0.50 | 0.5024 | 1.259 | 1.258 | 0.999 | 1.242 | 0.987 |
| 0.70 | 0.7031 | 1.893 | 1.893 | 1.000 | 1.849 | 0.977 |
| 0.80 | 0.8034 | 2.736 | 2.734 | 1.000 | 2.644 | 0.966 |
| 0.85 | 0.8536 | 3.600 | 3.603 | 1.001 | 3.434 | 0.954 |
| 0.90 | 0.9037 | 5.370 | 5.369 | 1.000 | 4.989 | 0.929 |
| 0.95 | 0.9538 | 11.000 | 10.999 | 1.000 | 9.503 | 0.864 |

`tests/test_gc_sim.py` (about ten seconds) asserts the closed form matches
the FIFO simulation within 3 % from alpha 0.3 to 0.95 (it lands within
0.1 %), that greedy is never above FIFO by more than 1 % of noise, that
greedy agrees within 3 % with Desnoyers' block-size correction for greedy,
that the measured WA is `1/(1 - x)` as bookkeeping requires, and that the run
is seeded and repeatable.

So the twin's FIFO curve is an upper bound for a greedy cleaner on uniform
traffic, by 1 % at half full and 14 % at alpha 0.95.

**Skew** (spec section 4) was decided as option (a): uniform traffic only,
stated as a limitation. A skew table from `gc_sim.py` is a follow-on.

## 4. Write cost in the queueing knee

A host write costs `WA` flash programs (and `WA - 1` copy reads) on a back end
whose per-unit ceilings in `constants.py` are taken to be stated at a
reference fill of 50 % used (`wa_reference_used_pct`, a modelling choice).
Write cost relative to the reference is `g = WA(alpha) / WA_ref`. A read
costs one unit of back-end budget and a write costs `g`, so with write
fraction `w` the ceiling is a harmonic mix:

    cap_eff = cap_k / ((1 - w) + w g)

and rho, latency and saturation follow from the existing code unchanged.
Consequences, all tests in `tests/test_flash_engine.py` and `test_flash.py`:

- At 50 % used `cap_eff == cap_k` exactly, so a scenario switched on at its
  reference fill keeps its numbers.
- A 100 % read workload's ceiling never moves with fill.
- `w` is this hour's back-end mix, so a write burst (all extra demand is
  writes) pays more than the steady mix.
- PowerFlex: the factor scales the node ceiling only. The network cap is a
  separate limit that garbage collection does not touch.
- Exascale: each pool's ceiling takes the same factor.

With `o = 0.10` and a 70/30 read/write mix:

| used % | alpha | WA | g | ceiling vs 50 % used |
|---|---|---|---|---|
| 50 | 0.455 | 1.19 | 1.00 | 1.000 |
| 60 | 0.545 | 1.34 | 1.13 | 0.962 |
| 70 | 0.636 | 1.60 | 1.35 | 0.906 |
| 80 | 0.727 | 2.04 | 1.72 | 0.822 |
| 90 | 0.818 | 2.94 | 2.48 | 0.692 |
| 95 | 0.864 | 3.85 | 3.25 | 0.597 |

A scenario at rho 0.6 when half full sits at rho 1.0 at 95 % used, with no
extra demand. That is the lesson, and the `same-load-fuller-array` scenario
plays it: a constant 480k IOPS on two PowerStore appliances while ingest
fills the array.

## 5. Endurance

Host writes per day from delivered write IOPS and block size (kB = 1024
bytes, TB = 1e12 bytes):

    host_tb_day = delivered_k * 1000 * w * block_kb * 1024 * 86400 / 1e12

Flash programmed per day, through the protection write multiplier `m`
(`m = 1/(1 - overhead)` from `PROTECTION_OVERHEAD`: an n+k stripe writes
`(n+k)/n`, a mirror 2), write amplification, and data reduction `r` (applied
before flash):

    flash_tb_day       = host_tb_day * m * WA / r
    cycles_per_day     = flash_tb_day / (raw_tb * (1 + o))
    wear_pct_per_year  = 100 * 365 * cycles_per_day / PE
    years_to_rated_wear = PE / (365 * cycles_per_day)

`wear_pct` accumulates the per-hour share over the run. The identity holds
in every state of every scenario (`test_wear_follows_the_identity_in_every_state`
and the property test over 200 random scenarios). HDD pools overwrite in
place: WA 1, no wear.

Cross-check, not a constant: a drive rated `DWPD` for `Y` years at spare `o`
and `PE` cycles assumes `WA_rated = PE (1 + o) / (DWPD * 365 * Y)`. With
3000 cycles, 10 % spare, 1 DWPD for 5 years that is 1.81 (`rated_wa`).

## 6. Constants

| Name | Value | Unit | Source |
|---|---|---|---|
| `flash_overprovision` | 0.10 | fraction of advertised capacity | Estimate. Drives are sold with 0 %, 7 %, 14 % or 28 % spare (https://en.wikipedia.org/wiki/Write_amplification, over-provisioning section, read 2026-12-05). 0.10 is a round value inside that range, not any product's figure. A dial, 0 to 50 %. |
| `flash_pe_cycles` | 3000 | program/erase cycles | Estimate for a TLC-class enterprise drive. No datasheet read. A dial, 500 to 100,000. |
| `wa_reference_used_pct` | 50 | % used | Modelling choice: the fill the ceilings are taken to be stated at. |
| `alpha_clamp` | 0.98 | live fraction | Divergence guard, like `rho_clamp`. |
| `alpha_floor` | 0.05 | live fraction | Below it WA is 1 to 3e-9. |
| `wa_log_threshold_low`, `_high` | 2, 4 | flash writes per host write | Where the event log mentions WA. |

## 7. Data model

`SimState` gains `flash_model`, `live_fraction`, `write_amplification`,
`write_cost_factor`, `ceiling_factor`, `host_tb_day`, `flash_tb_day`,
`wear_pct_per_year`, `years_to_rated_wear` (None when nothing is written) and
`wear_pct`, all neutral when the model is off. `Summary` gains
`peak_write_amplification`, `min_ceiling_factor`, `final_wear_pct`.
`SimResponse.flash` (`flash_view.py`) carries what the panel draws that is
not per tick: the resolved dials and their ranges, the reference fill, the
alert lines, the log thresholds and WA against fill for this scenario's
spare, so the frontend holds none of these numbers.

## 8. What the model does not capture

- **Two log layers as one.** The array's log and each SSD's translation layer
  multiply; one layer understates real WA.
- **Uniform overwrites.** Real traffic is skewed, and arrays separate hot from
  cold data, which lowers WA a lot. The curve is closer to a worst case for
  a well-built system.
- **FIFO cleaning.** Greedy does 1 % to 14 % better on uniform traffic
  (section 3). Vendor cleaners are smarter still.
- **TRIM and unmap timing.** A delete lowers alpha at once; in practice the
  space is recovered only when the array learns of it.
- **No compression of the copies, no write buffering, no read-disturb or
  retention refresh.** Each adds flash programs or removes them.
- **Wear is linear in cycles.** Rated cycles are a warranty figure, not a
  cliff; drives often last past them, and the read-out does not predict
  failure. DCI-008's durability model could take wear as an input to failure
  rate; it does not yet.
- **The reference fill is a choice.** Ceilings in `constants.py` were never
  measured at a stated fill. Choosing 50 % keeps scenarios that sit there
  unchanged; another choice shifts every curve up or down without changing
  its shape.
