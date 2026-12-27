# DCI-058 Which DIMM to replace: DRAM fault modes read from correctable-error addresses, and the odds of an uncorrectable error

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** XL, **Deep reasoning** (~400k to 700k tokens)
- **Added:** 2026-12-05

## Summary

Add a memory-fault model to the `DellIDRAC` twin. iDRAC logs a DIMM's
correctable errors (CEs); the twin turns the addresses of those errors into
a posterior over **fault modes** (a single cell, a row, a column, a bank, or
several banks of one DRAM device), and turns the fault modes into the
probability of an **uncorrectable error** (UE) over a chosen horizon, given
the ECC scheme. That probability drives one recommendation per DIMM: keep,
repair the row (post-package repair), or replace. The model is worked out
below from the geometry of a DRAM device and a small Markov chain, and it
lands on a lesson the twin's existing failure scenarios cannot teach: on a
server whose ECC corrects any single device, the size of the fault you have
barely matters; what matters is whether faults **grow**, and whether one
device has already failed whole.

## Motivation

- The repo's memory failures are all one event: `DellPowerEdgeC6600`,
  `NvidiaGraceCPU` and `NvidiaMIG` each log "an uncorrectable memory error"
  and drain or replace. Nothing models the CEs that come first, which are
  what an administrator actually sees in iDRAC's logs for weeks.
- "Replace the DIMM after N correctable errors" is the folk rule. It counts
  errors, which mostly measures how often the bad cells are read, not how
  dangerous the fault is. A fault-mode model is the step from counting to
  predicting.
- It is a failure-prediction feature with a closed form that can be
  checked by simulation, the shape this catalog's deep items share
  (DCI-004 does the same for fans and PSUs; this is memory).

## Current state

Checked on `add-ai-factory-twins` at `dd881af`.

- `DellIDRAC/backend/app/`: `engine.py` (bring-up of the BMC itself),
  `scenarios.py`, `viz.py`, `tour.py`. The engine names DIMMs only as I2C
  and PMBus sensor targets; no memory error data model exists.
- No file on either branch mentions fault modes, post-package repair,
  ADDDC, page retirement or a CE-to-UE model (searched).
- DCI-004 (predictive fan and PSU failure in iDRAC) is the sibling; DCI-008
  (MTTDL) does the same kind of reasoning for storage. Neither covers DRAM.

## Proposed design

### 1. Geometry

One DRAM device (chip) is addressed by bank `b`, row `r`, column `c`. The
model's default is a 16 Gb ×4 DDR5 device organised as
`B = 32` banks × `R = 65,536` rows × `C = 2,048` columns × 4 bits, which
multiplies out to exactly 2^34 bits = 16 Gib (32 × 65,536 × 2,048 × 4 =
17,179,869,184). The organisation must be re-checked against the JEDEC
DDR5 standard or a vendor datasheet before it is called sourced.

A rank (one DDR5 sub-channel of an RDIMM) reads `D` devices together into
one ECC codeword. For a ×4 RDIMM sub-channel of 32 data bits plus 8 check
bits, `D = 10`. The ECC scheme is a parameter:

- `device`: corrects any error confined to one device of the codeword
  (the "single device data correction" class). A UE needs faults in **two**
  devices of the same rank whose footprints overlap.
- `bit`: corrects a single bit only. Any fault wider than one cell in a
  codeword becomes a UE when read.

Which scheme a given PowerEdge, processor and DIMM width provide, and
whether DDR5's on-die ECC hides single-bit cells from the host, are facts
to source from Dell, Intel and AMD documents; the model takes them as
inputs and the twin labels them.

### 2. Fault modes and footprints

A fault is a rectangle in (bank, row, column) space of one device:

| Mode | Banks | Rows | Columns |
|---|---|---|---|
| bit | 1 | 1 | 1 |
| row | 1 | 1 | C |
| column | 1 | R | 1 |
| bank | 1 | R | C |
| multibank (whole device) | B | R | C |

Placement is uniform. For two faults `f` and `g` in different devices, the
probability that their footprints share at least one (b, r, c) address is
the product over the three dimensions of

```
p_dim(f, g) = 1                     if either spans the whole dimension
            = (a_f + a_g - 1) / N   otherwise (a = extent, N = dimension size)
```

which for single-valued extents is `1/N`. Examples: row and column in the
same device geometry overlap with probability 1/B = 1/32 (they must share
a bank, then always cross); two rows with 1/(B·R) = 4.77e-7; a bit and a
bank with 1/32; anything and a multibank fault with 1.

Checked while writing this spec with a seeded Monte Carlo (seed 7,
200,000 placements per pair): bit-bank 0.0310, row-column 0.0308,
row-bank 0.0309, bank-bank 0.0316 against 0.03125; column-column 1.95e-5
(2,000,000 placements) against 1.53e-5, within 1.6 standard errors.

### 3. The UE hazard of an existing fault

New faults arrive in each device as a Poisson process of rate `λ` (FIT per
device; 1 FIT = 1e-9 per hour), with mode mix `m_g`. Under `device` ECC,
an existing fault `f` in one device turns into a UE when a new fault `g`
lands in one of the other `D - 1` devices and overlaps it:

```
h(f) = (D - 1) · λ · S(f),     S(f) = Σ_g m_g · P_overlap(f, g)
P(UE within H | f) = 1 - exp(-h(f) · H)
```

With an illustrative mix (bit 0.50, row 0.15, column 0.15, bank 0.15,
multibank 0.05) and `λ = 30` FIT, both **estimates to be replaced** by
field-study figures (step 1 below):

| Existing fault | S(f) | vs bit | P(UE) in 1 year | P(UE) in 3 years |
|---|---|---|---|---|
| bit | 0.0547 | 1.0 | 0.013 % | 0.039 % |
| row | 0.0594 | 1.1 | 0.014 % | 0.042 % |
| column | 0.0594 | 1.1 | 0.014 % | 0.042 % |
| bank | 0.0797 | 1.5 | 0.019 % | 0.057 % |
| multibank | 1.0000 | 18.3 | 0.236 % | 0.707 % |

The surprise is in the second column: under independent arrivals, a row
or column fault is barely riskier than a single bad cell, because
`S(f)` is dominated by the 5 % chance that the **next** fault is a whole
device, which overlaps everything. Only a device that has already failed
whole stands out, by a factor of 1/S(bit) ≈ 18: its rank has spent its
correction, and the next fault anywhere in the rank is a UE.

### 4. Growth: why the mode still matters

Field studies of DRAM report faults that widen over time. The model adds
escalation inside a device as a continuous-time Markov chain on the
existing fault's mode, with an absorbing UE state:

```
states: bit, row, column, bank, multibank, UE
bit -> row (e1), bit -> column (e1), row -> bank (e2),
column -> bank (e2), bank -> multibank (e3),
every mode s -> UE at rate h(s)
P(UE by H | start s) = [exp(Q·H)]_{s, UE}
```

`Q` is 6 × 6; `exp(Q·H)` is computed by scaling and squaring (or
uniformisation, which keeps every term non-negative and is the version to
ship). With the same λ and mix, and two illustrative escalation settings
(per hour: slow e1 = 2e-6, e2 = 5e-6, e3 = 1e-5; fast ten times that):

| Start | none, 3 y | slow, 3 y | fast, 1 y | fast, 3 y |
|---|---|---|---|---|
| bit | 0.039 % | 0.039 % | 0.014 % | 0.081 % |
| row / column | 0.042 % | 0.046 % | 0.025 % | 0.205 % |
| bank | 0.057 % | 0.135 % | 0.091 % | 0.478 % |
| multibank | 0.707 % | 0.707 % | 0.236 % | 0.707 % |

(Computed while writing the spec with a 30-term Taylor series under
scaling and squaring; uniformisation must reproduce it to 1e-9 in tests.)
With growth, the ranking spreads out: a bank fault becomes six times as
risky as a bit fault over three years. The twin's lesson is the pair of
tables side by side: **whether the fault mode predicts anything depends on
whether faults grow**, which is an empirical question with a citation, not
a guess to hide in a constant.

### 5. Reading the mode from the log

iDRAC's memory log gives, per CE, the DIMM and (on platforms that decode
it) rank, bank, row and column; with `device` ECC the syndrome also names
the device. For one device's events, let `k` be the number of events and
`j_b, j_r, j_c` the numbers of distinct banks, rows and columns. Assume
each CE is a uniformly random cell of the fault's footprint. The
likelihood of the observed pattern of distinct values is

```
L(mode) = Π over dimensions:
          falling(N, j) / N^k   if the mode spans the dimension
          1                      if it does not and j = 1
          0                      if it does not and j > 1
falling(N, j) = N (N-1) ... (N-j+1)
posterior(mode) ∝ m_mode · L(mode)
risk(device) = Σ_mode posterior(mode) · P(UE by H | mode)
```

Worked posteriors with the illustrative mix (computed while writing):

| Events (k; distinct banks, rows, cols) | Posterior | Reading |
|---|---|---|
| 2; 1, 1, 1 | bit 1.0, row 1.5e-4 | one bad cell read twice |
| 2; 1, 1, 2 | row 1.0, bank 1.5e-5 | two columns of one row |
| 2; 1, 2, 1 | column 1.0, bank 4.9e-4 | two rows of one column |
| 3; 1, 2, 2 | bank 1.0, multibank 3.3e-4 | a bank |
| 3; 2, 3, 3 | multibank 1.0 | more than one bank: the device |

Two or three events settle the mode, because a wide fault hitting the same
column twice is a 1-in-2,048 coincidence. That is the second lesson: **the
addresses carry far more information than the count**. Ten CEs at one cell
are less alarming than three CEs in two banks.

### 6. The recommendation

Per DIMM, combine its devices' risks (independent ranks add hazards). With
a horizon `H` (default 3 years, the twin's slider) and a threshold θ
(default 0.1 %):

- **Repair the row** first if the dominant mode is row and the platform
  supports post-package repair: the repair removes that footprint, and the
  device's risk drops to its baseline. Whether PowerEdge BIOS exposes PPR,
  and how, is to be sourced; until then the action is shown as "if
  supported".
- **Replace** if, after any repair, the DIMM's P(UE by H) > θ, or if any
  device's posterior is multibank > 0.5 (the rank has no correction left).
- **Keep and watch** otherwise, with the horizon at which it would cross θ.

On the fast-growth table, θ = 0.1 % over 3 years repairs row faults
(0.205 %) where PPR exists, and replaces column, bank and multibank DIMMs;
on the no-growth table only the multibank DIMM is replaced. The twin shows both.

### 7. Data model and API

```python
class CeEvent(CamelModel):
    t_h: float; dimm: str; rank: int; device: int | None
    bank: int; row: int; col: int

class FaultEstimate(CamelModel):
    dimm: str; rank: int; device: int
    events: int; distinct: tuple[int, int, int]
    posterior: dict[str, float]        # mode -> probability
    p_ue: float                         # by the horizon
    action: Literal["keep", "repair-row", "replace"]
    reason: str

def classify(events: list[CeEvent], geo: Geometry, mix: dict) -> dict[...]
def p_ue(mode: str, horizon_h: float, params: Params) -> float
def recommend(events, horizon_h, theta, params) -> list[FaultEstimate]
```

Pure functions in `DellIDRAC/backend/app/memfault.py`, no randomness except
a seeded event generator for the scenario. A `memory-ce-history` scenario
feeds a scripted event stream (one DIMM with a bit fault read often, one
with a row, one with a bank that later widens) and the twin's panel shows
the CE count, the posterior bars and the recommendation per DIMM, so the
reader sees the noisiest DIMM is not the one to replace.

## Implementation steps

1. Write `DellIDRAC/spec_memfault.md`: the derivation above, the DDR5
   device organisation from JEDEC or a datasheet, the ECC scheme per
   PowerEdge platform from Dell, Intel and AMD documents, and λ, the mode
   mix and escalation rates from published field studies (for example
   Sridharan and Liberty, SC 2012; Sridharan et al., ASPLOS 2015; the DDR4
   field study by Beigi et al., HPCA 2023), each number cited with its
   table. Where a study gives no figure, the parameter stays estimated.
2. Write `memfault.py` with `overlap()`, `S()`, the CTMC by uniformisation,
   `classify()` and `recommend()`.
3. Tests: the overlap formula against a seeded Monte Carlo (5 sigma);
   uniformisation against scaling and squaring; this spec's three tables
   with the illustrative parameters as a fixture; posterior sums to 1;
   `L = 0` exactly for impossible modes; recommendation thresholds.
4. Add the `memory-ce-history` scenario, the panel, a tour beat and a
   spec-29 question ("Which DIMM should go first?").
5. Swap the illustrative parameters for the sourced ones and re-pin.

## Acceptance criteria

- The five-row overlap check, the two risk tables and the posterior table
  reproduce from the fixture parameters to the printed precision.
- Every sourced parameter cites a document and table; every other one is
  `estimated=True` with a reason.
- In the scenario, the DIMM with the most CEs is not the one replaced, and
  the twin's text says why in one sentence.
- No engine outside `DellIDRAC` changes.

## Effort estimate with reasoning

XL, deep reasoning. The algebra is short; the cost is in verification: the
overlap model against simulation, the chain against two solvers, reading
three field studies closely enough to cite rates and mixes honestly, and
pinning down ECC coverage per platform, where vendor documents are terse.
About 400k to 700k tokens, mostly steps 1 and 3.

## Risks

- The independent-arrival model understates UE risk relative to field data
  if faults cluster in time or space; the escalation chain is the first
  correction, and a heterogeneity term (some devices fault more) the second.
  Say which the sources support.
- Address decoding (bank, row, column) is not exposed on every platform or
  log. The twin must show what it can infer from DIMM and rank alone.
- On-die ECC in DDR5 can hide single-cell faults from the host and change
  the observed mix. Treat that as a sourced input, not an assumption.
- A recommendation that looks authoritative could be taken as Dell's
  policy. Label it the twin's model, and name the threshold as a choice.

## Status history

- 2026-12-05: Proposed. Overlap probabilities, both risk tables and the
  posterior table computed while writing the spec (closed forms, a seeded
  Monte Carlo and a matrix exponential), with illustrative parameters.
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing app/memhistory.py, the memfault model, MemFaultPanel.tsx and their tests. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
