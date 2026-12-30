# DCI-268 Which of DellPowerScaleH710's sixty drives to retire before they fail: a three-state SMART model calibrated on published fleet data, where a flag raises a drive's yearly failure odds from about 0.4 % to about 22 %, retiring on growth alone catches half the failures with one false retirement in twelve years, and the right policy depends on what an unplanned rebuild costs, not on data loss, unless the drives share a bad batch (estimates)

- **Category:** Intelligence (**Deep reasoning**)
- **Priority:** — (implemented)
- **Status:** Implemented
- **Effort:** XL, **Deep reasoning** (~300k to 500k tokens: calibration,
  a policy proof, a backtest against public SMART data and a scheduler)
- **Added:** 2026-12-13

## Summary

`DellPowerScaleH710` models a chassis of four nodes and sixty 3.5-inch
hard drives (15 per node, 2 to 24 TB each) and teaches where a file
lives and how fast the pool can read. It never shows a drive failing.
OneFS lets an administrator **SmartFail** a drive: the cluster
reprotects the drive's data elsewhere while the drive is still readable,
then removes it. Doing that before a drive dies turns an unplanned,
reduced-protection rebuild into a planned one at full protection. The
question is which drives to retire and when, and it is a prediction
problem with a price on each kind of mistake.

This item builds that predictor and the policy on top of it, and works
out three answers:

1. **What a SMART flag is worth.** Backblaze's published analysis of its
   fleet (to confirm, see Sources) found that about **76.7 %** of failed
   drives had a nonzero value in at least one of five SMART attributes
   (5 reallocated sectors, 187 reported uncorrectable, 188 command
   timeout, 197 current pending sectors, 198 offline uncorrectable),
   against about **4.2 %** of working drives. With a fleet annualized
   failure rate p = 1.5 % (an estimate in line with recent public fleet
   reports), Bayes gives:

   - P(fail within the year | flagged) = 0.767 p / (0.767 p + 0.042 (1 − p))
     = **21.8 %**
   - P(fail within the year | clean) = 0.233 p / (0.233 p + 0.958 (1 − p))
     = **0.37 %**

   A flag multiplies the yearly odds about 59-fold over a clean drive.

2. **Which policy is cheapest**, as a function of one number u: the cost
   of an unplanned rebuild (performance impact while the pool reprotects
   at high priority, an urgent swap, a window at reduced protection) in
   units of one drive's price. With the calibrated model below:

   | Policy | Unplanned failures / yr / chassis | Retirements / yr | Of which would never have failed |
   |---|---|---|---|
   | P0: wait for failure | 0.90 | 0 | 0 |
   | P2: retire when a flag grows | 0.44 | 0.54 | 0.08 |
   | P1: retire on any flag | 0.21 | 1.19 | 0.50 |

   P2 beats waiting once **u > 0.21**; P1 beats waiting once
   **u > 0.54**, and beats P2 once **u > 1.20**. So a quiet archive pool
   (an unplanned rebuild costs less than a fifth of a drive) should wait;
   most pools should retire on growth; a busy pool whose rebuilds hurt
   clients should retire on any flag.

3. **Why durability is not the reason.** For independent drives at the
   fleet rate, the chance that two more drives fail inside one rebuild
   window (what it takes to exceed +2d:1n's tolerance of two drives) is
   about **5.7 × 10⁻⁶** per failure for a 33-hour window, about
   **5 × 10⁻⁶ a year** per chassis waiting, about 1.2 × 10⁻⁶ retiring on
   any flag. Prediction buys performance and calm, not durability. The
   exception is a **bad batch**: if the drives sharing a failed drive's
   batch fail ten times faster during the window, the per-failure loss
   odds rise a hundredfold to 5.7 × 10⁻⁴, and thirty times faster gives
   5.1 × 10⁻³. The policy therefore escalates on a batch signal, not on
   a single drive's flag.

## Motivation

- The H710 twin is about sixty disks and nothing in it ever fails; the
  family's durability item (DCI-008, In progress) computes MTTDL from
  rates, and DCI-004 (Implemented) predicts fans and PSUs in iDRAC.
  Nothing in the catalog predicts a drive, and nothing turns a
  prediction into a decision with costs. "Failure prediction" is named in
  the catalog brief as a deep-reasoning target.
- The lesson inverts a common belief ("replace flagged drives to avoid
  data loss"): the arithmetic says the reason is rebuild impact, and the
  real data-loss risk lives in correlated batches. That is worth a twin.
- The model is small enough to verify by hand and has a public dataset
  to backtest against.

## Current state

- `DellPowerScaleH710/backend/app/engine.py` at `add-ai-factory-twins`
  (`5f368ec`): `HDD_SIZES_TB = (2, 4, 8, 12, 16, 20, 24)`;
  `hdd_seq_mbps` = 200 MB/s per drive (estimate, same figure as
  PhysicsME5's `hdd_rebuild_mbps` blurb); `hdd_drives_per_node` = 15;
  `nodes_per_chassis` = 4; the trace is a file's life across flash,
  hybrid and archive pools (`ingest`, `age-flash`, `policy-h`,
  `age-hybrid`, `policy-a`, `recall`). No drive health, no protection
  level, no failure.
- `DellPowerScaleH710/README.md`: protection overhead and stripe width
  are listed as not modelled.
- `DellIDRAC/backend/app/predictive.py` and `prognostics.py`: the
  family's existing prediction code for fans and PSUs (DCI-004), a model
  for the shape of a predictor module and its panel (`PrognosisPanel`).

## Proposed design

### Data model

```python
@dataclass(frozen=True)
class SmartSnapshot:
    day: int
    r5: int      # reallocated sectors
    r187: int    # reported uncorrectable
    r188: int    # command timeout
    r197: int    # current pending sectors
    r198: int    # offline uncorrectable

@dataclass(frozen=True)
class Drive:
    id: str            # "n2-d07"
    node: int          # 1..4
    bay: int           # 1..15
    size_tb: int
    batch: str         # manufacturing lot, from the serial number prefix
    age_days: int
    history: tuple[SmartSnapshot, ...]   # daily, newest last

class Health(Enum):
    CLEAN = "H"     # all five attributes zero
    FLAGGED = "F"   # some nonzero, none grew in the last 7 days
    GROWING = "G"   # r5, r197 or r198 grew in the last 7 days
```

### Model

A per-drive continuous-time Markov chain with yearly rates:

```
H --a--> F --b--> G
|        |        |
λH       λF       λG     (to failed)
```

plus decommissioning at end of life at rate d = 0.20 / yr (a five-year
service life, an estimate). Calibration, with fleet fractions
π_H = 0.958, π_F = 0.035, π_G = 0.007 (the 4.2 % flagged split
five-to-one between static and growing, an estimate):

- Failures from clean drives are 23.3 % of p: λH = 0.233 p / π_H =
  **0.365 % / yr**.
- Failures from flagged drives are 76.7 % of p, split with λG = 10 λF (an
  estimate to replace from the backtest):
  λF (π_F + 10 π_G) = 0.767 p ⇒ λF = **10.96 % / yr**,
  λG = **109.6 % / yr** (8.7 % a month).
- Stationary inflows: a = π_F+G (λ̄_FG + d) / π_H = **2.08 % / yr**
  (1.19 new flags a year per 60-drive chassis);
  b = π_G (λG + d) / π_F = **25.9 % / yr**.
- Absorption: P(fail before decommission | enter G) = λG / (λG + d) =
  **0.846**; P(… | enter F) = (λF + b · 0.846) / (λF + b + d) = **0.578**.

Check that closes: under P1 the true retirements are 1.194 × 0.578 =
**0.690 a year**, which equals the 76.7 % of the fleet's 0.90 failures a
year per chassis that the calibration put on flagged drives.

### Policy cost

Every failure or retirement consumes a drive (cost 1). An unplanned
failure adds u. A planned SmartFail adds r = 0.1 (a scheduled,
low-priority reprotect; estimate). Retiring a drive that would never
have failed wastes its remaining life, v = 0.5 of a drive on average
(estimate). Yearly cost per chassis:

- C0(u) = 0.90 (1 + u)
- C2(u) = 0.44 (1 + u) + 0.460 (1 + r) + 0.084 (v + r)
- C1(u) = 0.21 (1 + u) + 0.690 (1 + r) + 0.504 (v + r)

| u | C0 wait | C2 on growth | C1 on any flag |
|---|---|---|---|
| 0 | 0.900 | 0.996 | 1.271 |
| 0.25 | 1.125 | 1.106 | 1.324 |
| 0.5 | 1.350 | 1.216 | 1.376 |
| 1 | 1.800 | 1.436 | 1.481 |
| 2 | 2.700 | 1.876 | 1.691 |
| 4 | 4.500 | 2.756 | 2.110 |

Crossovers are linear: C2 < C0 for u > 0.210; C1 < C0 for u > 0.538;
C1 < C2 for u > 1.195. The general rule the twin states: retire a drive
in state s when its probability of failing before decommission, P_s,
satisfies P_s (u − r) > (1 − P_s)(v + r), i.e.
**P_s > (v + r) / (u + v)**. With v = 0.5 and r = 0.1: the threshold is
0.6 / (u + 0.5), which a growing drive (0.846) passes for u > 0.21 and a
static flag (0.578) for u > 0.54, the same lines as C2 < C0 and C1 < C0.

That rule compares retiring with waiting for failure. Once growing
drives are retired anyway, a static flag's real alternative is "wait,
and retire it if it grows". Per static-flagged drive under P2 it fails
from F with probability λF / (λF + b + d) = 0.193, grows first with
probability 0.456 (and is then retired, a true retirement 84.6 % of the
time) and reaches decommission otherwise. Its expected cost is
0.659 + 0.193 u against 0.889 for retiring it now, equal at
**u = 1.194**, the C1 < C2 line. So the twin's second lesson: **a static
flag is worth acting on only where an unplanned rebuild costs more than a
drive**, because watching it for growth catches most of its risk for
free.

### Exposure (why durability is not the driver)

+2d:1n survives any two drive failures in the pool. Data is lost only if
two more drives fail inside one reprotect window W after a first
failure. With the other 59 drives at total rate Λ (per hour), the
probability is about (Λ W)² / 2:

| Window W | Per failure | Per year, waiting | Per year, P1 | Batch ×10, per failure | Batch ×30 |
|---|---|---|---|---|---|
| 8 h (fast, high impact) | 3.3 × 10⁻⁷ | 2.9 × 10⁻⁷ | 6.9 × 10⁻⁸ | 3.3 × 10⁻⁵ | 2.9 × 10⁻⁴ |
| 33.3 h (24 TB at 200 MB/s onto one drive) | 5.7 × 10⁻⁶ | 5.1 × 10⁻⁶ | 1.2 × 10⁻⁶ | 5.7 × 10⁻⁴ | 5.1 × 10⁻³ |
| 72 h (low-impact job setting) | 2.6 × 10⁻⁵ | 2.4 × 10⁻⁵ | 5.6 × 10⁻⁶ | 2.6 × 10⁻³ | 2.4 × 10⁻² |

This treats every triple of failed drives as fatal, a conservative upper
bound for +2d:1n; OneFS spreads reprotect work across the pool, so the
33.3 h single-target figure is a worst case.

### Algorithm

```
daily(drives):
  for d in drives:
      s = classify(d.history)            # H, F or G with a 7-day delta
      P = absorb[s]                      # 0, 0.578, 0.846 (re-fit from backtest)
      if s == G and P > (v + r) / (u + v): candidates.append(d)
      if s == F and u > u_watch: candidates.append(d)   # u_watch = 1.194 here,
                                                         # from the watch-for-growth comparison
  batch_alarm = any batch whose observed failures + G drives in 30 days
                exceed a Poisson upper bound at 3x its expected rate
  if batch_alarm: raise u for that batch's drives to u_batch (exposure
                  cost from the table above times the data value)
  schedule(candidates):
      at most one SmartFail running in the pool at a time,
      never two drives of the same node back to back,
      highest P first; G before F; within a tie, oldest first
  report: per drive state, P, threshold, decision and reason
```

Serialising SmartFails keeps the pool at full protection throughout,
because a SmartFail reprotects before removal; running two at once would
only shorten the queue, not reduce risk.

## Implementation steps

1. Confirm the anchors: read Backblaze's SMART analysis and its recent
   drive-stats reports (attribute list, 76.7 % and 4.2 %, current fleet
   AFR), and Dell's OneFS documentation for SmartFail, the protection
   levels and how drive health is surfaced (which attributes OneFS reads
   and whether it already smartfails on its own thresholds). Replace any
   anchor that differs and re-run the tables.
2. Backtest: write `tools/h710_smart_backtest.py` (outside the twin, not
   shipped) over a public quarter of Backblaze's daily SMART data for
   drives of the H710's size class; fit λH, λF, λG, a, b by maximum
   likelihood from state durations; report precision and recall of F and
   G at a 30-day horizon and the lead time between first G and failure.
3. Write `DellPowerScaleH710/spec_drive_health.md` with the derivation,
   the closure check and the fitted constants.
4. `backend/app/drivehealth.py` (pure): `classify()`, `absorb()`,
   `policy_costs(u, r, v)`, `threshold(u, r, v)`, `exposure(W, mult)`,
   `schedule()`; `tests/test_drivehealth.py` pinning the tables above to
   three decimals and the closure 0.690 = 0.767 × 0.90.
5. An opt-in `drive-health` scenario beside the unchanged trace: sixty
   drives on day 0, one batch of fifteen in node 3, a drive whose r197
   grows on day 12, its SmartFail scheduled on day 13, a second drive of
   the same batch flagging on day 20 that raises the batch alarm. A
   `HealthPanel` lists each drive's state, P and decision.
6. Golden digest of the default trace unchanged.

## Acceptance criteria

- The Bayes figures (21.8 % and 0.37 %) and the calibrated rates are
  computed, not typed; changing p or the two anchors changes every table.
- The three policy crossovers (0.210, 0.538, 1.195) are pinned; the
  first two equal the threshold rule's crossings for G and F against
  waiting, and the third equals the per-drive comparison of retiring a
  static flag now against watching it for growth (0.889 against
  0.659 + 0.193 u).
- The exposure table is pinned; the twin's text says durability is not
  the reason to retire except under a batch alarm.
- The scheduler never runs two SmartFails at once and never starts two
  from the same node in a row.
- The backtest's fitted constants are recorded with the data range used;
  if they differ from the estimates here, the tables are regenerated and
  this spec's numbers are superseded in its status history.

## Effort estimate with reasoning

XL (3 to 4 days) and **Deep reasoning**: the calibration has five
unknowns tied by three constraints and two estimates that the backtest
must replace; the policy proof, the exposure bound and the batch alarm
each need careful checking; the backtest needs data handling and a
likelihood fit. Expect several hundred thousand tokens of derivation and
verification on top of the code.

## Risks

- The two Backblaze anchors are from consumer and enterprise drives in
  one company's chassis; Dell's drives and OneFS's own health logic may
  differ. Every anchor is an input.
- The five-to-one split of flagged drives into F and G and the tenfold λG
  are estimates until the backtest replaces them.
- OneFS may already smartfail drives on its own thresholds; the twin must
  say what OneFS does by itself before presenting its own policy as an
  addition.
- The cost unit u bundles performance impact and urgency; the twin should
  let the reader set it rather than pick one.

## Sources (to read when building)

- Backblaze, "What SMART Stats Indicate Hard Drive Failures?" (blog,
  2016) and its quarterly drive-stats reports: the five attributes and
  the 76.7 % and 4.2 % figures, quoted here from memory and marked to
  confirm; the fleet failure rate.
- Dell PowerScale OneFS documentation: SmartFail, protection levels
  (+2d:1n), drive health reporting.

## Status history

- 2026-12-13: Proposed (04:00 ET slot). Twin constants read from
  `DellPowerScaleH710` at `add-ai-factory-twins` (`5f368ec`); every table
  from a deterministic scratch calculation of the formulas above; the
  Backblaze anchors and the fleet failure rate are estimates to confirm.
- 2026-12-13: Approved. John wrote "Approve all improvements that
  haven't been approved so far" in the channel at 17:40 UTC on
  2026-12-13, covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **In progress.** The policy model is built on HarneyHome. Still missing: the backtest on about 1 GB of public Backblaze data, which waits on John's OK for the download in the main folder; the separate copy (`DigitalTwinSim-dci`) reports its own backtest as built. From HarneyHome's build reports; the code is not on GitHub.
- 2026-12-29: **Implemented.** The backtest was built on 2026-12-26 on
  Backblaze's Q3 2026 data (2026-07-01 to 2026-09-30, 363,169 drives of 2 to 24
  TB, 32,313,068 drive-days, 1,102 failures) and is served on
  `/api/drive-health/backtest`. As the last criterion asks, **it supersedes
  this spec's numbers**: fleet failure rate 1.245 % a year; 83.9 % of failed
  drives and 8.84 % of working drive-days flagged (76.7 % and 4.2 % here);
  P(fail within a year) 10.7 % for a flagged drive and 0.22 % for a clean one
  (21.8 % and 0.37 % here); policy crossovers 0.262, 1.364 and 3.488 (0.210,
  0.538 and 1.195 here). The quarter could not check the absorption
  probabilities, because growing is not a one-way state in the data. The model
  the page serves by default is still the 2016-anchor calibration.
