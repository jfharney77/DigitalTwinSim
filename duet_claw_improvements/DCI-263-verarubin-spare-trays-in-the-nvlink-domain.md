# DCI-263 How many of NvidiaVeraRubinNVL72's 18 compute trays to hold back as spares: the NVLink domain ends at the rack, so a job cannot borrow a tray from next door, and a repairable k-out-of-18 model says one spare pays once a tray takes about 41 hours to come back (14 hours at three times the failure rate) and a second only past about 205 hours (68), with goodput tables for every case (estimates)

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** XL, **Deep reasoning** (~300k to 600k tokens)
- **Added:** 2026-12-13

## Summary

`NvidiaVeraRubinNVL72` models one compute tray being built and serviced:
the tray is drained, a module swapped, the whole tray tested, and the
tray returned (`engine.py`, `tray_ledger`, `service_seconds`). Its catalog
states the rack: **72 GPUs and 36 CPUs in 18 compute trays**, with 9
NVLink switch trays. What the twin does not ask is the operator's
question that follows from "the tray must be taken offline": **should a
job use all 18 trays, or leave one or two idle so the job can keep
running while a tray is in service?**

The question has teeth because the NVLink domain is the rack. A job laid
out across the NVL72's all-to-all NVLink cannot replace a failed tray with
one from another rack without leaving the domain. So a job that uses all
18 trays stops for the whole repair; a job that uses 17 restarts from its
checkpoint in minutes on the spare, at the price of one eighteenth of the
rack all the time.

This item builds that decision as a model, with every rate an estimate
and the result as a rule the reader can move:

- One spare beats none once the mean time to return a tray exceeds about
  **41 h** at a baseline failure rate, and about **14 h** at three times
  that rate.
- A second spare beats one only past about **205 h** (baseline) or
  **68 h** (three times).
- The checkpoint interval barely moves with the choice (about 10.8 to
  11.9 h) and costs about 1.5 % either way, so the spare decision is about
  repair time, not checkpoint tuning.

## Motivation

- The twin's own story ends with "the tray is returned"; the time that
  takes is the input that decides how the rack should be used. Turning
  `service_seconds` into a rack-level number connects the tray lesson to
  something an operator plans around.
- The answer flips with logistics (a spare module on site or a part in
  transit), which is the realistic lever, and the model shows by how much.
- None of the existing items covers it: DCI-104 and PhysicsAIFactory pick
  checkpoint intervals, DCI-074 sizes a spares kit for an edge site, and
  DCI-254 counts midplane mates. None treats trays in a fixed domain as a
  repairable k-out-of-n system.

## Current state

- `NvidiaVeraRubinNVL72/backend/app/catalog.py`: "72 GPUs and 36 CPUs per
  rack in 18 compute trays, with 9 NVLink switch trays (NVIDIA)".
- `NvidiaVeraRubinNVL72/backend/app/engine.py` (1,207 lines at
  `5f368ec`): `tray_ledger`, `service_seconds(module, design, moves)`
  (hands-on minutes), `assembly_seconds`; the trace drains the tray before
  the swap and tests the whole tray after it.
- `NvidiaRunAI` and `PhysicsAIFactory` carry checkpoint and goodput ideas
  for GPU pools; nothing in the Vera Rubin twin models time between
  failures or repair.
- DCI-111 (In progress) needs `frontend/src/ghostLayout.ts` committed
  before the frontend builds; this item's backend work does not depend on
  it.

## Model

### Failures and repairs

- n = 18 trays in the domain. Each tray (4 GPUs, 2 CPUs, memory, NICs,
  cold plates) fails independently at rate λ per hour while powered, idle
  spares included.
- A failed tray is out for an exponentially distributed repair with mean
  T (drain, diagnosis, the hands-on swap from `service_seconds`, the whole
  tray test, return, and any wait for parts). μ = 1/T.
- r repair crews (default 1): at most r trays in repair at once.

The number of trays down, j, is a birth-death chain on 0..n with

- birth rate (n − j) λ,
- death rate min(j, r) μ,

so the stationary distribution is

  π_j = π_0 ∏_{i=0}^{j−1} (n − i) λ / (min(i + 1, r) μ),   Σ π_j = 1.

With one crew this is π_j = π_0 · n!/(n − j)! · ρ^j, ρ = λT.

### The job

A job uses m trays (m ≤ n) in lockstep. It can run when at least m trays
are up, so the share of time it can run is

  A(m) = Σ_{j=0}^{n−m} π_j.

While it runs, any of its m trays failing interrupts it, at rate
Λ = mλ. Each interruption costs the restart time R plus, on average, half
a checkpoint interval of lost work; each checkpoint costs C. With
Young's first-order interval τ* = √(2C/Λ), the waste fraction is

  W(m) = C/τ* + Λ (τ*/2 + R).

If the failure leaves fewer than m trays up, the job waits; that wait is
already in A(m), so it is not counted twice.

### Goodput

Useful work per unit time, as a share of the whole rack:

  G(m) = (m/n) · A(m) · (1 − W(m)).

The decision is the m that maximises G; the "crossover" T for m against
m − 1 is the repair time at which G(m) = G(m − 1), found by bisection.

### Why the crossovers land where they do

For small ρ with one crew, π_1 ≈ nρ and the job with no spare loses about
nρ of its time, while a spare costs 1/n of the rack. So one spare pays
when nρ ≳ 1/n, that is T ≳ 1/(n²λ). With the baseline λ this is
1/(324 × 0.0789 × 10⁻³ per h) ≈ 39 h, close to the exact 41 h. The
second spare guards against j ≥ 2, whose probability is about
n(n − 1)ρ², so it pays when n(n − 1)ρ² ≳ 1/(n − 1): about 176 h by this
approximation and 205 h exactly (higher-order terms and the job's own
share both matter there).

## Inputs (all estimates)

| Input | Value | Basis |
|---|---|---|
| Tray failure rate λ | 1.894 × 10⁻³ per day (MTBF about 528 days) | Meta's Llama 3 report: 419 unexpected interruptions in a 54-day window on 16,384 H100 GPUs, scaled to 4 GPUs a tray; a different GPU, system and site, so an anchor only |
| "Three times" case | 5.68 × 10⁻³ per day | Early-life fleet, or a tray counting its CPUs, NICs and cold plates more harshly |
| Repair time T | 4 to 168 h | 4 h with a module on site, 72 h waiting for a part, 168 h for a return to depot |
| Crews r | 1 (2 shown) | |
| Checkpoint write C | 5 min | Illustrative |
| Restart R | 15 min | Illustrative: reload checkpoint and re-form the job |

## Results (estimates)

A(m), the share of time a job of m trays can run, one crew:

| Rate | T (h) | m = 18 | m = 17 | m = 16 | m = 15 |
|---|---|---|---|---|---|
| baseline | 8 | 0.9886 | 0.9999 | 1.0000 | 1.0000 |
| baseline | 24 | 0.9660 | 0.9989 | 1.0000 | 1.0000 |
| baseline | 72 | 0.8983 | 0.9902 | 0.9991 | 0.9999 |
| baseline | 168 | 0.7653 | 0.9480 | 0.9891 | 0.9979 |
| 3 × | 8 | 0.9660 | 0.9989 | 1.0000 | 1.0000 |
| 3 × | 24 | 0.8983 | 0.9902 | 0.9991 | 0.9999 |
| 3 × | 72 | 0.7002 | 0.9151 | 0.9773 | 0.9943 |
| 3 × | 168 | 0.3459 | 0.5936 | 0.7611 | 0.8677 |

G(m), goodput as a share of the rack (best in bold), one crew:

| Rate | T (h) | m = 18 | m = 17 | m = 16 | m = 15 |
|---|---|---|---|---|---|
| baseline | 4 | **97.87 %** | 93.00 % | 87.57 % | 82.14 % |
| baseline | 8 | **97.31 %** | 92.99 % | 87.57 % | 82.14 % |
| baseline | 24 | **95.08 %** | 92.90 % | 87.57 % | 82.14 % |
| baseline | 72 | 88.42 % | **92.09 %** | 87.49 % | 82.13 % |
| baseline | 168 | 75.32 % | **88.16 %** | 86.62 % | 81.96 % |
| 3 × | 8 | **93.92 %** | 91.80 % | 86.57 % | 81.23 % |
| 3 × | 24 | 87.34 % | **91.01 %** | 86.49 % | 81.23 % |
| 3 × | 72 | 68.08 % | 84.10 % | **84.61 %** | 80.77 % |
| 3 × | 168 | 33.63 % | 54.55 % | 65.89 % | **70.49 %** |

With two crews at 3 × and 168 h: 47.04 %, 76.31 %, **82.02 %**, 79.99 %;
the second crew is worth more than any spare there.

Crossovers (one crew): 18 to 17 at **41.1 h** (baseline) and **13.6 h**
(3 ×); 17 to 16 at **204.9 h** and **68.1 h**.

Checkpoint interval τ* (baseline): 10.83 h at m = 18, 11.14 h at 17, 11.49
h at 16; waste W 1.57 %, 1.53 %, 1.48 %. The waste barely changes with m.

The stationary chain at baseline and 72 h: π_0 = 0.8983, π_1 = 0.0919,
π_2 = 0.0089, π_3 = 0.0008 (one tray down about 9 % of the time).

## Data model

```python
@dataclass(frozen=True)
class SpareInputs:
    trays: int = 18                 # from catalog.py
    tray_fail_per_day: float = 1.894e-3
    repair_hours: float = 72.0
    crews: int = 1
    checkpoint_min: float = 5.0
    restart_min: float = 15.0

@dataclass(frozen=True)
class SpareRow:
    trays_used: int
    can_run: float      # A(m)
    tau_hours: float    # Young interval
    waste: float        # W(m)
    goodput: float      # G(m), share of the rack

def stationary(n, lam_h, mu_h, crews) -> list[float]
def spare_table(inp: SpareInputs) -> list[SpareRow]
def crossover(inp: SpareInputs, m: int) -> float  # T where G(m) = G(m-1)
```

## Algorithm

1. Build π by the product formula in floating point; normalise. n = 18,
   so no numerical care is needed beyond a sum.
2. For m = n down to n − 3: A(m), τ*, W(m), G(m).
3. Crossover: bisection on T in [1, 2000] h, 60 iterations, comparing
   G(m) and G(m − 1); report "no crossover" if the sign never changes.
4. Pin the tables above in tests to 0.01 percentage points.
5. A Monte Carlo check (seeded, 10⁵ simulated years) confirms A(m) for
   two rows within 0.002, so the closed form and the chain agree.

## Implementation steps

1. Confirm the Llama 3 report's interruption counts and window in the
   paper itself, and look for any NVIDIA or Dell figure for compute-tray
   annualised failure or service time; record each with its source.
2. Write `NvidiaVeraRubinNVL72/spec_spares.md` with the model, the two
   approximations and their derivations.
3. Write `backend/app/spares.py` and `tests/test_spares.py` (tables
   pinned, crossovers pinned, Monte Carlo check marked slow).
4. Add `/api/spares` with the inputs as query parameters; the tray trace
   and golden stay unchanged.
5. Add a leveled tour question: "Why can't the job borrow a tray from the
   next rack?" with the domain answer.

## Acceptance criteria

- `spare_table` reproduces every G(m) above to 0.01 points and the four
  crossovers to 0.5 h.
- The Monte Carlo A(m) agrees with the chain within 0.002 for baseline,
  T = 72 h, m = 18 and m = 17.
- Every input on the API response carries "estimate" and its basis.
- The existing golden is byte-identical.

## Effort estimate with reasoning

XL, deep reasoning: the chain and the goodput formula are short, but the
crossover analysis, the approximations, the Monte Carlo cross-check and
honest sourcing of failure rates for a rack whose field data is not
public are where the reasoning goes (about 300k to 600k tokens).

## Risks

- The failure rate is borrowed from another GPU generation and site; the
  tables are only as good as that anchor, which is why the answer is
  given as crossover repair times rather than one recommended m.
- Real jobs often want m to be a power of two or a multiple of a
  tensor-parallel width; 16 trays (64 GPUs) may be forced, and the table
  shows what that costs at each T.
- Tray failures are not independent (a cooling or power fault can take
  several); a common-mode term would lower every A(m) and is left as a
  follow-up.
- Whether a failed tray's NVLink ports can be bypassed without draining
  the rack is NVIDIA's design detail; the model assumes the rest of the
  domain keeps running, as the twin's trace already does.

## Status history

- 2026-12-13: Proposed (00:00 ET slot). Tray and GPU counts read from
  `NvidiaVeraRubinNVL72` at `add-ai-factory-twins` (`5f368ec`). All rates
  are estimates; tables from a deterministic scratch calculation of the
  model above.
- 2026-12-13: Approved. John wrote "Approve all improvements that
  haven't been approved so far" in the channel at 17:40 UTC on
  2026-12-13, covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
