# DCI-073 Soft errors in PhysicsAIFactory: how site altitude and ECC coverage turn cosmic-ray neutrons into crashes and silent corruption, and the verification cadence that bounds the damage

- **Category:** Intelligence (**Deep reasoning**)
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** XL, **Deep reasoning** (~400k to 700k tokens)
- **Added:** 2026-12-06

## Summary

PhysicsAIFactory sizes its checkpoint interval from one failure rate, the
per-GPU MTBF divided by the GPU count, and every failure in that model is a
clean crash. Real clusters also suffer radiation-induced soft errors: an
atmospheric neutron flips a bit. Most flips land in ECC-protected memory and
are corrected silently. Some are detected but not correctable, and crash the
job like a hardware fault. A few land in unprotected logic and are neither
corrected nor detected: silent data corruption (SDC), which a checkpoint
does not cure, because the checkpoint saves the corrupted state.

This item adds a physically grounded soft-error model: neutron flux scaled
by site altitude, per-structure bit counts and cross sections, ECC coverage
classes that split raw upsets into corrected, detected-uncorrectable (DUE)
and silent, and an architectural vulnerability factor. DUE feeds the
existing checkpoint arithmetic. SDC gets a second, separate knob: how often
to verify the training state, and how many verified checkpoints to keep. The
twin can then say: "moving this factory from sea level to Denver barely
moves the checkpoint interval, but it quadruples silent corruption, so
verify every 8 hours instead of 16".

## Motivation

- The checkpoint lesson is the factory's best piece of arithmetic, and it
  quietly assumes every fault announces itself. SDC is the fault class that
  breaks that assumption, and published fleet experience at hyperscalers
  treats it as an operational problem, not a curiosity.
- Altitude is a physical input everyone understands, and it already exists
  in another twin (`PhysicsXR` derates air density by altitude). It makes
  the lesson concrete: same hardware, different site, different risk.
- The model shows a non-obvious design point: a cheap replica-comparison
  check misses exactly the corruption that matters most in data-parallel
  training (see "What a replica check can see").

## Current state

All on `add-ai-factory-twins` at `8a5be8a`:

- `PhysicsAIFactory/backend/app/models.py`: `ResilienceBlock` has
  `checkpoint_interval_min` (5 to 1440), `restart_min` and `gpu_mtbf_h`
  (default 50,000). No site location or altitude field.
- `PhysicsAIFactory/backend/app/balance.py`: `cluster_mtbf_h = gpu_mtbf_h /
  N`; `expected_waste(I, t, M) = t/(I+t) + (I+t)/(2M)`;
  `refined_interval_min = (sqrt(2tM) − t) × 60`; Young/Daly as the seed.
  `MODEL.md` hand check: 576 GPUs × 10 GB / 1,200 GB/s = 4.8 s per write;
  M = 86.8 h; chosen interval 29 min.
- `PhysicsAIFactory/backend/app/engine.py`: failures arrive
  deterministically every cluster MTBF; no notion of a fault that is not a
  crash.
- No file on either branch mentions soft errors, cosmic rays, neutron flux
  or silent corruption (searched: "soft error", "cosmic", "silent data";
  "SDC" appears only as PowerFlex's storage data client).
- `PhysicsXR/backend/app/constants.py` has `altitude_density_per_km` and
  altitude derating, so a site altitude is already a familiar input.

## Proposed design

### 1. Neutron flux at the site

Reference: about 13 neutrons/cm²/h above 10 MeV at sea level in New York
City, the reference condition of JEDEC JESD89A (as cited by Asorey and
Mayo-García, arXiv:2212.07770, 2022).

Altitude scaling through atmospheric depth `d` (g/cm²):

    d(h)    = 1033 · (1 − 2.25577·10⁻⁵ · h)^5.25588        (standard atmosphere, h in m)
    F_alt(h) = exp((1033 − d(h)) / L)

with attenuation length `L` = 131.3 g/cm², the value recalled from JESD89A
Annex A. **The formula and constant must be re-read on the standard before
coding**; the spec does not rely on memory for the shipped number.
Geomagnetic and solar-cycle factors `F_geo`, `F_sol` default to 1 and are
exposed as advanced inputs. So `Φ(h) = 13 · F_alt(h) · F_geo · F_sol`.

Cross-check: the same paper gives (26.4 ± 1.1) n/cm²/h above 50 MeV at Los
Alamos (2,125 m) against (3.7 ± 0.2) at sea-level Guangzhou, a ratio of 7.1.
The formula gives 5.99 for 2,125 m; the gap is consistent with Guangzhou's
lower geomagnetic latitude (higher cutoff rigidity), which `F_geo` exists
to capture. Fitting `L` to that pair alone would give 119.8 g/cm² and would
wrongly put the latitude effect into altitude; the test suite pins that the
model does not do this.

Computed while writing this spec:

| Site | Altitude | d (g/cm²) | F_alt |
|---|---|---|---|
| Sea level (reference) | 0 m | 1033 | 1.00 |
| Atlanta | 320 m | 994 | 1.34 |
| Denver | 1,609 m | 851 | 4.01 |
| Los Alamos | 2,125 m | 798 | 5.99 |
| Leadville | 3,094 m | 706 | 12.04 |

### 2. Raw upsets per structure

Each GPU is a list of structures `i` with `B_i` (Mbit), a per-Mbit
failure-in-time rate at the reference flux `FIT_i` (failures per 10⁹ device
hours per Mbit), a protection class and an architectural vulnerability
factor `AVF_i` (the fraction of upsets that would change a result if not
corrected; idle or dead bits do not):

    λ_raw,i = B_i · FIT_i · (Φ(h)/13) · 10⁻⁹      [upsets per hour per GPU]

Protection classes split raw upsets by the multi-bit upset fraction `m_i`
(the share of strikes that flip more than one bit in a word):

| Class | Corrected | Detected, uncorrectable (DUE) | Silent (SDC) |
|---|---|---|---|
| none | 0 | 0 | 1 |
| parity | 0 | 1 − m_i | m_i (even flips) |
| SECDED | 1 − m_i | m_i · (1 − e_i) | m_i · e_i |
| symbol ECC (chipkill-class) | ≈ 1 − m_i·u_i | small | small |

`e_i` is the share of multi-bit upsets that SECDED miscorrects (three or
more flips in one word); `u_i` likewise for symbol codes. Per GPU:

    λ_DUE = Σ_i λ_raw,i · AVF_i · due_i
    λ_SDC = Σ_i λ_raw,i · AVF_i · sdc_i · (1 − b)

where `b` is the benign fraction: corruption that training absorbs (a flip
in a low mantissa bit of one gradient is noise). Cluster rates multiply by N.

**Every per-structure number below is illustrative.** The implementation
must replace each with a cited value (vendor reliability reports, published
beam-test results for the relevant process node, field studies) or leave it
flagged `estimated=True` and listed by the sensitivity sweep (DCI-050). The
shape of the result does not depend on them; the magnitudes do.

Illustrative per-GPU structures used for the worked tables:

| Structure | Mbit | FIT/Mbit (ref) | Class split (corr / DUE / SDC) | AVF |
|---|---|---|---|---|
| HBM | 1,536,000 (192 GB) | 0.01 | 0.999 / 0.0009 / 0.0001 | 1.0 |
| On-chip SRAM (register files, caches, shared memory), ECC | 800 | 50 | 0.99 / 0.009 / 0.001 | 0.3 |
| Flip-flops and logic, unprotected | 20 | 50 | 0 / 0 / 1 | 0.1 |

Computed for the default 576-GPU factory (before the benign fraction):

| Site | Raw FIT per GPU | DUE FIT per GPU | SDC FIT per GPU | Cluster DUE every | Cluster SDC every |
|---|---|---|---|---|---|
| Sea level | 56,360 | 121.8 | 113.5 | 14,251 h | 15,291 h |
| Atlanta | 75,618 | 163.5 | 152.3 | 10,622 h | 11,397 h |
| Denver | 226,139 | 488.8 | 455.6 | 3,552 h | 3,811 h |
| Los Alamos | 337,631 | 729.8 | 680.2 | 2,379 h | 2,553 h |
| Leadville | 678,817 | 1,467.3 | 1,367.5 | 1,183 h | 1,270 h |

Almost every raw upset is corrected; the silent tail is set almost entirely
by the small unprotected logic, not by the large memories. That is the
second lesson the twin draws on the page.

### 3. DUE joins the crash arithmetic

    1/M_total = 1/M_hw + N · λ_DUE,   I* = sqrt(2 t M_total) − t

With the illustrative numbers and the default factory, `M_total` falls from
86.8 h to 86.3 h at sea level and 83.7 h at Los Alamos, and `I*` from 28.79
min to 28.70 and 28.27 min. **DUE barely moves the checkpoint interval**,
because hardware crashes dominate. The twin says so instead of hiding it.

### 4. SDC needs its own knob: verification

A checkpoint cannot undo SDC; it saves it. The defence is to verify the
training state periodically and keep enough checkpoints to roll back past a
corruption.

Model: verification runs at every k-th checkpoint, so the window is
`V = k · P` with `P = I + t`. Each verification costs `c` seconds and
detects a corruption present in the state with probability `q`,
independently per check (optimistic; see Risks). A corruption lands
uniformly in some window; checks at the end of each later window detect it
after `m` windows, `m ~ Geometric(q)`, `E[m] = 1/q`. Recovery must roll back
to the last checkpoint before the corruption, the start of the window it
landed in, so the work lost is `m · V` (plus restart). Fraction of time
wasted:

    W_SDC(V) = c / V + Λ_SDC · V / q

convex in `V`, so

    V* = sqrt(c · q / Λ_SDC),   W_SDC(V*) = 2 · sqrt(c · Λ_SDC / q),

and the integer `k* = argmin over k ≥ 1 of W_SDC(kP)`, which is one of the
two integers either side of `V*/P` (convexity).

Retention: the job must still hold the checkpoint from before the
corruption when it is found. To keep the probability of having overwritten
it below `ε`, keep

    R = ceil( ln ε / ln(1 − q) )

verified checkpoints (with `ε` = 10⁻³: R = 8 at q = 0.6, R = 3 at q = 0.95).

Computed for the default factory (P = 29.08 min, c = 30 s, b = 0.5,
illustrative rates):

| Site | q | V* | k* (window) | SDC waste | Keep R |
|---|---|---|---|---|---|
| Sea level | 0.60 | 12.4 h | 26 (12.6 h) | 0.135 % | 8 |
| Sea level | 0.95 | 15.6 h | 32 (15.5 h) | 0.107 % | 3 |
| Denver | 0.60 | 6.2 h | 13 (6.3 h) | 0.270 % | 8 |
| Denver | 0.95 | 7.8 h | 16 (7.8 h) | 0.215 % | 3 |
| Los Alamos | 0.60 | 5.1 h | 10 (4.8 h) | 0.330 % | 8 |
| Leadville | 0.60 | 3.6 h | 7 (3.4 h) | 0.468 % | 8 |

Limiting cases, all tested: `Λ_SDC → 0` sends `V*` to the top of the range;
`c → 0` sends it to one checkpoint; `q → 0` makes the waste unbounded and
the twin reports "this check cannot find this fault"; doubling the flux
divides `V*` by √2.

### 5. What a replica check can see

The cheapest verification compares a hash of the parameters across
data-parallel replicas, which should be bit-identical. Where the flip lands
decides whether that works:

- A flip in one replica's weights or optimiser state **after** the
  all-reduce makes that replica diverge: the check finds it (`q` near 1 for
  that class).
- A flip in one replica's gradient **before** the all-reduce is averaged
  into every replica identically: all replicas agree, and the check is
  blind (`q` = 0 for that class).

So `q_replica = f_post`, the share of silent corruption that lands after
the reduction, which the model computes from the time and bits each phase
of a step holds (forward and backward activations and gradients versus
optimiser and weights). A loss-spike detector catches a different slice:
flips in high exponent bits that make a value huge, roughly the share of
vulnerable bits that are high exponent bits of the number format. The two
detectors combine as `q = 1 − (1 − q_replica)(1 − q_spike)` only if they are
independent, which they are not in general; the model keeps them as a 2 × 2
table over (pre/post reduction) × (large/small magnitude) and computes `q`
from the table. Re-running a window deterministically and comparing (the
expensive check) has `q ≈ 1` at roughly the cost of the window, which the
same formula prices.

### 6. Data model

```python
class SiteEnv(CamelModel):
    altitude_m: float = Field(0, ge=0, le=4500)
    geomag_factor: float = Field(1.0, ge=0.3, le=2.0)
    solar_factor: float = Field(1.0, ge=0.7, le=1.3)

class SerStructure(CamelModel):
    name: str
    mbit: float
    fit_per_mbit_ref: float
    protection: Literal["none", "parity", "secded", "symbol"]
    mbu_fraction: float
    miscorrect_fraction: float
    avf: float
    estimated: bool

class VerifyPolicy(CamelModel):
    every_k_checkpoints: int = Field(32, ge=1, le=10000)
    cost_s: float
    detector: Literal["replica-hash", "loss-spike", "both", "replay"]
    keep_verified: int = Field(3, ge=1, le=64)
```

Outputs (`Summary` and the validation panel): `flux_n_cm2_h`, `f_alt`,
`raw_fit_gpu`, `due_fit_gpu`, `sdc_fit_gpu`, `m_total_h`,
`interval_with_due_min`, `q`, `v_star_h`, `k_star`, `sdc_waste_pct`,
`keep_needed`, and `escape_prob` (probability that a corruption is still
undetected when the job ends, `1 − (1 − q)^(windows after it)` summed over
landing windows).

### 7. Engine integration

The engine stays deterministic and hourly. SDC events arrive at
`1/Λ_SDC` intervals like crashes do; each one is detected at the first
verification after `ceil(1/q)` windows (deterministic stand-in for the
geometric mean) and rolls back to the window start. Below the hour tick,
the arithmetic scores the policy, exactly as `MODEL.md` already does for the
checkpoint interval, and the result says so.

## Implementation steps

1. Write `PhysicsAIFactory/spec_soft_errors.md`: re-read JESD89A Annex A
   for the flux formula and constant, source each structure's FIT, MBU and
   miscorrection figures, derive the window formula and retention bound,
   and re-compute every table above independently (a second script, not
   this spec's).
2. `backend/app/ser.py`: pure functions `flux`, `structure_rates`,
   `cluster_rates`, `m_total`, `verify_optimum`, `retention`, `q_from_table`;
   no engine import.
3. Tests: the five limiting cases; `F_alt(0) = 1`; monotone in altitude;
   the Los Alamos cross-check pinned with `F_geo` explaining the gap; the
   sea-level and Denver rows pinned; convexity of `W_SDC`; `k*` brute-force
   equal to the closed-form neighbours; units check passes.
4. Models: `SiteEnv` and `VerifyPolicy` on the scenario, defaults that
   reproduce today's trace exactly (`altitude_m = 0`, SER off by a switch
   `soft_errors.enabled = false`), so golden digests do not move until
   John turns it on.
5. Engine: SDC events and verification rollbacks behind the switch.
6. Frontend: a "Site and soft errors" panel (altitude slider, detector
   choice) with the three rates and the two knobs; an Explain entry at three
   reading levels; a lab "Move the factory to Denver".
7. Add every illustrative constant to the sensitivity sweep's list.

## Acceptance criteria

- With the switch off, every existing PhysicsAIFactory test and golden
  digest is unchanged.
- With it on at sea level and at 1,609 m, the panel shows `F_alt` 1.00 and
  4.01 (to two decimals, if the re-read constant is 131.3), and the
  verification window shortens by about a factor of two.
- Choosing the replica-hash detector with all corruption placed
  pre-reduction gives `q = 0` and the twin says the check cannot find it.
- `spec_soft_errors.md` cites a source for every non-illustrative number
  and lists the rest as estimates.

## Effort estimate with reasoning

**XL, Deep reasoning (~400k to 700k tokens).** The arithmetic is short, but
getting it right needs: re-deriving the window and retention results with
correlated detectors, sourcing about a dozen reliability constants that
vendors publish unevenly, separating altitude from geomagnetic effects
honestly, the 2 × 2 detection table from a step's phase timing, an
independent recomputation of every table, and engine integration behind a
switch that keeps the golden digests stable. Most of the tokens go to
derivation and verification passes, not typing.

## Risks

- Per-structure FIT and AVF figures for current GPUs are rarely published;
  the twin may have to keep them illustrative. The page says so in plain
  words and the sweep flags every lesson that hinges on them.
- Independent per-check detection is optimistic: a corruption one check
  misses may be systematically invisible to the next. The model handles
  that by making `q` per corruption class (the 2 × 2 table), where a blind
  class has `q = 0` forever, rather than retrying a coin flip.
- Silent corruption in real fleets also comes from marginal or defective
  silicon, not only radiation, and that source does not scale with
  altitude. The page names it and leaves it out of scope.

## Status history

- 2026-12-06: Proposed. `models.py`, `balance.py`, `engine.py` and
  `MODEL.md` of PhysicsAIFactory read on `add-ai-factory-twins` at
  `8a5be8a`; both branches searched for soft-error terms with no hits.
  Flux reference and the Los Alamos and Guangzhou figures read in
  arXiv:2212.07770. Every table computed with a short script while writing
  the spec; the JESD89A constant is recalled and marked to re-read.
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing app/ser.py and SoftErrorPanel.tsx. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
