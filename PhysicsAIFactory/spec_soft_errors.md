# Soft errors: the derivation behind `backend/app/ser.py` (DCI-073)

Off by default (`config.softErrors.enabled = false`): with the switch off
every trace and digest is what it was. Turn it on in the build panel or load
the guided scenario `soft-errors-denver`.

## Sources and estimates

| Number | Value | Status |
|---|---|---|
| Sea-level flux above 10 MeV, New York | 13 n/cm²/h | Read in Asorey and Mayo-García, *Calculation of the High-Energy Neutron Flux for Anticipating Errors and Recovery Techniques in Exascale Supercomputer Centres*, J. Supercomputing (2022), arXiv:2212.07770. The paper states the figure without naming JEDEC JESD89A. |
| Los Alamos (2,125 m) and Guangzhou (sea level), above 50 MeV | 26.4 ± 1.1 and 3.7 ± 0.2 n/cm²/h | Same paper. Used only as a cross-check. |
| Standard-atmosphere depth `d(h) = 1033 (1 − 2.25577·10⁻⁵ h)^5.25588` | | Standard atmosphere (barometric formula with 1033 g/cm² at sea level). |
| Attenuation length `L` | 131.3 g/cm² | **Estimate.** The spec recalls it from JESD89A Annex A; the JEDEC page answered 403, so it was not re-read. |
| Every per-structure bit count, FIT/Mbit, MBU fraction, miscorrection fraction, AVF | see `ILLUSTRATIVE_GPU` | **Illustrative.** None is published for current GPUs. |
| Benign fraction 0.5, post-reduction share 0.6, large-magnitude share 0.1, check cost 30 s | | **Illustrative** model inputs, editable on the scenario. |

## 1. Flux at the site

    F_alt(h) = exp((1033 − d(h)) / L),     Φ(h) = 13 · F_alt(h) · F_geo · F_sol

| Site | Altitude | d (g/cm²) | F_alt |
|---|---|---|---|
| Sea level | 0 m | 1033 | 1.00 |
| Atlanta | 320 m | 994 | 1.34 |
| Denver | 1,609 m | 851 | 4.01 |
| Los Alamos | 2,125 m | 798 | 5.99 |
| Leadville | 3,094 m | 706 | 12.04 |

Cross-check: the paper's Los Alamos/Guangzhou ratio is 7.1 against 5.99 from
altitude alone. Guangzhou sits at a lower geomagnetic latitude (higher
cutoff rigidity), which `F_geo` carries; fitting `L` to that pair would give
about 120 g/cm² and fold latitude into altitude. The tests pin that the
model keeps the two apart.

## 2. Raw upsets, and the split by protection

    λ_raw,i = B_i · FIT_i · Φ(h)/13          [per 10⁹ GPU-hours]

With `m` the multi-bit-upset share and `e` (SECDED) or `u` (symbol code) the
share of multi-bit upsets the code gets wrong:

| Class | Corrected | DUE | SDC |
|---|---|---|---|
| none | 0 | 0 | 1 |
| parity | 0 | 1 − m | m |
| SECDED | 1 − m | m(1 − e) | m·e |
| symbol | 1 − m·u | m·u/2 | m·u/2 (split evenly: an assumption) |

    λ_DUE = Σ λ_raw,i · AVF_i · due_i,      λ_SDC = Σ λ_raw,i · AVF_i · sdc_i · (1 − b)

| Site | Raw FIT/GPU | DUE FIT/GPU | SDC FIT/GPU | Cluster DUE every | Cluster SDC every |
|---|---|---|---|---|---|
| Sea level | 56,360 | 121.8 | 113.5 | 14,251 h | 15,291 h |
| Atlanta | 75,618 | 163.5 | 152.3 | 10,622 h | 11,397 h |
| Denver | 226,139 | 488.8 | 455.6 | 3,552 h | 3,811 h |
| Los Alamos | 337,631 | 729.8 | 680.2 | 2,379 h | 2,553 h |
| Leadville | 678,817 | 1,467.3 | 1,367.5 | 1,183 h | 1,270 h |

(576 GPUs, before the benign fraction.) The silent tail is set by the 20
Mbit of unprotected logic, not the 1.5 Tbit of HBM.

## 3. DUE joins the crash arithmetic

    1/M_total = 1/M_hw + N · λ_DUE,       I* = sqrt(2 t M_total) − t

576 GPUs, t = 4.8 s: M 86.8 → 86.3 h at sea level, 83.7 h at Los Alamos;
I* 28.79 → 28.70 and 28.27 min. DUE barely moves the checkpoint interval.
In the engine, DUE crashes are folded into the deterministic failure
cadence (`mtbf_cluster_h = M_total`).

## 4. SDC needs verification

Verification at every k-th checkpoint, window `V = k·P`, `P = I + t`; each
check costs `c` and finds a corruption present with probability `q`,
independently per check. A corruption lands uniformly in a window, is found
after `m ~ Geometric(q)` later checks (`E[m] = 1/q`), and the job rolls back
to the start of the window it landed in, losing `m·V` of work on average:

    W_SDC(V) = c/V + Λ_SDC · V / q,    convex;   V* = sqrt(c q / Λ_SDC),  W(V*) = 2 sqrt(c Λ_SDC / q)

and `k*` is the better of the two integers either side of `V*/P`.
Retention: keep `R = ceil(ln ε / ln(1 − q))` verified checkpoints so the
pre-corruption one survives with probability `1 − ε` (ε = 10⁻³).

P = 29.08 min, c = 30 s, b = 0.5:

| Site | q | V* | k* (window) | SDC waste | Keep R |
|---|---|---|---|---|---|
| Sea level | 0.60 | 12.4 h | 26 (12.6 h) | 0.135 % | 8 |
| Sea level | 0.95 | 15.6 h | 32 (15.5 h) | 0.107 % | 3 |
| Denver | 0.60 | 6.2 h | 13 (6.3 h) | 0.270 % | 8 |
| Denver | 0.95 | 7.8 h | 16 (7.8 h) | 0.215 % | 3 |
| Los Alamos | 0.60 | 5.1 h | 10 (4.8 h) | 0.330 % | 8 |
| Leadville | 0.60 | 3.6 h | 7 (3.4 h) | 0.468 % | 8 |

Every row reproduces the spec's table (pinned in `tests/test_soft_errors.py`).
Limiting cases, tested: `Λ → 0` sends k to the top of the range; `c → 0`
to one checkpoint; `q = 0` makes the waste unbounded and the twin says the
check cannot find the fault; doubling the flux divides `V*` by √2.

The `soft-errors-denver` scenario uses the app's FACTORY preset, whose
interval is 60 min (P ≈ 1.0 h): there `V*` is 12.37 h at sea level and
6.17 h at 1,609 m, `k*` 12 and 6.

## 5. What a replica check can see

Replicas should be bit-identical after the all-reduce. A flip after it makes
one replica diverge (a replica-hash check sees it); a flip in a gradient
before it is averaged into every replica alike (the check is blind). A
loss-spike check sees large-magnitude flips. The model's 2 × 2 table over
(pre/post reduction) × (large/small) uses two independent shares:

    q_replica = post,   q_spike = large,   q_both = 1 − (1 − post)(1 − large),   q_replay = 1

With all corruption pre-reduction, `q_replica = 0`: blind. Replay is priced
at one checkpoint period per check. Taking the axes as independent is an
assumption; a phase-timing model of where the bits sit is a follow-up.

## 6. Engine, behind the switch

Hourly and deterministic: SDC events arrive every `1/Λ_SDC`; each is found
at the check `ceil(1/q)` windows after the one it landed in, and the token
counter rolls back to that window's start. A blind check logs the landing
and counts an escape. Verification adds `c/V` to the checkpoint tax. At the
default factory and realistic rates, harmful SDC arrives every few thousand
hours, so most runs see none; the arithmetic, not the hour tick, scores the
policy (as `MODEL.md` does for the checkpoint interval).

## Not modelled

Silent corruption from marginal or defective silicon (it does not scale
with altitude), correlated misses between checks beyond the per-class `q`,
autocorrelated detector blind spots, and a graded lab ("Move the factory to
Denver"), which is left for the owner.
