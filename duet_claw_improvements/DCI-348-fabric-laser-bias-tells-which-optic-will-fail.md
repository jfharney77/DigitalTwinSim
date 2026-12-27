# DCI-348 Which optic will take a PhysicsFabric link down, read from its laser: under automatic power control a wearing laser draws more current and the light stays put, so a slow wear-out shows up years early in the bias and almost never in the margin (once its current is at the ceiling it takes about 2.2 times its whole life again to lose 1 dB of light), the optics that do fail are the ones whose temperature-corrected bias curve bends upward, which a 28-day curvature test catches in about 7 of 10 cases with a median of about 4 weeks' warning when the corrected reading is steady to 0.5 %, and both ends' readings tell a laser from a dirty connector (estimates)

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** XL, **Deep reasoning** (~400k to 600k tokens)
- **Added:** 2026-12-15

## Summary

DCI-033 gave PhysicsFabric a physical link-health chain (SNR margin to
pre-FEC BER to RS(544,514) codeword failure to frame loss to goodput) and
a drain forecast: fit the margin's trend and say how many days are left.
Its worked forecast (`linkreport.forecast_example`) starts at 1.5 dB and
falls 0.05 dB a day. That forecast is about the receiver's view. It does
not say what is wearing out, and the 0.05 dB a day it assumes is far
faster than any laser wears.

This item adds the other end of the link: the transmitter's laser, read
from the module's own digital diagnostics (per-lane laser bias current,
transmit power, module temperature) and from the far end's receive power.
The physics fixes three things the current forecast cannot:

1. **Wear-out is quiet in the margin.** Modules hold their optical output
   constant by raising the laser's drive current (automatic power
   control, APC). A wearing laser shows as a slowly rising bias with flat
   light, so the receiver's margin stays flat for years. Only when the
   bias reaches its ceiling does light start to fall, and then slowly:
   with a square-root wear law, losing 1 dB of light after hitting a
   50 % headroom takes about 2.2 times the time it took to reach the
   ceiling. A graceful wear-out almost never takes a link down in
   service.
2. **The ones that do fail bend upward first.** Defect-driven rapid
   degradation adds a term that grows faster than linear. On the
   temperature-corrected bias, a curvature test over a sliding 28-day
   window catches about 7 in 10 such lasers with a median of about
   26 to 31 days' warning, if the corrected reading is steady to 0.5 % of
   its starting value; at 2 % it catches about 1 in 5 with about a week.
   So the instrument that matters is the temperature correction.
3. **Two ends localize the fault.** Near-end bias, near-end transmit power
   and far-end receive power move in different patterns for a wearing
   laser, a laser past its headroom, a dirty or bent fibre path, and a
   tired receiver. A margin falling 0.05 dB a day with flat transmit
   power and flat receive power is not the laser, and swapping the optic
   would not fix it.

The output is a per-lane verdict (healthy, wearing, rapid, past headroom,
path loss, receiver, unexplained) with a planned action (nothing, watch,
swap in the next window, clean the connector, drain now), feeding the
same drain machinery DCI-033 and DCI-109 already define.

## The model

All parameters below are **estimates** unless a source is given; the
implementation step 1 replaces them with sourced values or keeps them
labelled.

### 1. Wear law under APC

For a laser held at constant output power `P0`, the relative rise of its
operating current is the usual empirical degradation law

```
D(t) = ΔI/I0 = A · t_eq^m                      (m ≈ 0.5 for gradual wear)
t_eq = Σ Δt_k · AF(T_k)                         (equivalent hours at T_ref)
AF(T) = exp[(Ea/k)(1/T_ref − 1/T)]              (Arrhenius, Ea ≈ 0.40 eV)
```

with `T` the laser junction temperature (approximated by the module
temperature the diagnostics report plus a fixed offset). An end-of-life
criterion such as a 50 % rise in operating current is common in
telecom laser qualification (Telcordia GR-468 style; to confirm in step
1). Here `h = 0.5` is the APC headroom: the bias the driver can still
add before it is at its ceiling.

Acceleration factors at `T_ref = 50 °C`, `Ea = 0.40 eV`:

| Module temperature | 40 °C | 50 °C | 55 °C | 60 °C | 65 °C | 70 °C |
|---|---|---|---|---|---|---|
| AF | 0.63 | 1.00 | 1.25 | 1.54 | 1.89 | 2.31 |

A port near a switch's exhaust at 65 °C wears about 1.5 times as fast as
one at 55 °C.

### 2. What the receiver sees once the ceiling is reached

With the current pinned at `I0(1+h)` and the laser needing `I0(1+D)` for
`P0`, the light falls roughly as

```
P(t)/P0 ≈ (1+h)/(1+D(t))                        for D > h
optical loss (dB) = 10 log10[(1+D)/(1+h)]
```

For a PIN receiver limited by thermal noise the photocurrent is
proportional to optical power and electrical SNR to its square, so the
electrical margin DCI-033 works in falls **2 dB per optical dB**
(estimate; an APD or a shot-noise-limited receiver differs).

Time to lose 1 dB of light after reaching the ceiling at `t_s`
(`m = 0.5`, `h = 0.5`):
`(1+D)/(1+h) = 10^0.1` gives `D = 0.888`, and `D ∝ √t` gives
`t = t_s (0.888/0.5)² = 3.15 t_s`, i.e. **2.15 t_s after the ceiling**.
For a laser that reaches its ceiling at 5 years, that is about 11 more
years, and the electrical margin falls on average about 0.0008 dB a
day just after the ceiling (`d(margin)/dt = −2·4.343·m·h/((1+h)·t_s)`).
DCI-033's example falls 60 times faster. A margin falling that fast has a
cause other than gradual laser wear.

### 3. Rapid degradation

Defective lasers (dark-line and other defect growth) add a term that
accelerates after an onset `t_on`:

```
D(t) = A t^0.5 + ((t − t_on)/τ)²   for t > t_on
```

and fail (light lost, link down, "sudden" to the receiver) when the extra
term reaches about 0.3. The scratch model draws the onset-to-failure time
from a lognormal with median 60 days and log-sd 0.5 (estimates).

### 4. Temperature correction

Bias depends on temperature even with no wear: the threshold current
grows roughly as `exp(T/T0)` with `T0` around 50 to 70 K for InP lasers
(estimate). A port that swings 10 °C a day moves its bias several percent
a day, which buries a 1 %-per-month trend. Correct each reading to
`T_ref`:

```
I_corr = I_meas · exp[−(T − T_ref)/T0_eff]
```

with `T0_eff` fitted per module from the daily swing itself (regress
`ln I_meas` on `T` over the first 14 days, before any trend can show).
The residual scatter of `I_corr` is the `σ` the detector's performance
depends on.

### 5. Localization from both ends

Readings per lane: near-end bias `I`, near-end transmit power `Ptx`,
far-end receive power `Prx`, far-end FEC margin `μ` (DCI-033's estimate
from the correction histogram). Patterns, as trends over the window:

| Cause | `I_corr` | `Ptx` | `Prx` | `μ` | Action |
|---|---|---|---|---|---|
| Healthy | flat | flat | flat | flat | none |
| Gradual wear | up, `m ≈ 0.5` | flat | flat | flat | watch; plan a swap before the ceiling only if the window is cheap |
| Rapid degradation | up, curving upward | flat until late | flat until late | flat until late | swap in the next window |
| Past headroom | pinned at ceiling | down | down by the same dB | down 2 dB per dB | swap |
| Path loss (connector, bend) | flat | flat | down | down | clean or reseat, do not swap |
| Receiver side | flat | flat | flat | down | far-end optic or host; not this laser |
| Unexplained | any other | | | | watch, human look |

The rule set is deliberately small and table-driven, so a reader can see
why a lane got its verdict.

### 6. When to swap

A planned swap in a maintenance window drains the link first (DCI-109's
drain rules), so no job is lost. An unplanned failure during a
synchronous training job is a job restart from its last checkpoint.
With `p` the probability the lane fails before the next window, swap if

```
p · (C_job + C_emergency) > C_labour + C_module · r
```

where `r` is the share of the module's useful life the swap throws
away. Example (all estimates): a 1,024-GPU job losing 25 minutes on
average (half a 30-minute checkpoint interval plus 10 minutes to
restart) is about 427 GPU-hours, about $1,070 at $2.50 an hour; an
emergency swap adds $150 over a planned one; labour $150; module $1,200;
`r ≈ 0.05` for a lane already flagged. Then `p* ≈ (150 + 60)/(1,070 +
150) ≈ 0.17`. The tables below bracket it with 0.05 and 0.3.

## Numbers (scratch simulations, seeded, estimates throughout)

**Fleet wear-out to the APC ceiling.** 8,192 lanes (a plausible size for
a 1,024-GPU two-tier fabric with optics at both ends; estimate); ceiling
life at 50 °C lognormal, median 20 years, log-sd 0.8; 75 % of ports at
55 °C and 25 % at 65 °C; random (sudden) failures at 0.5 % a year,
which no trend predicts. Daily corrected bias, fitted through the
install-time baseline. "Flag" means `P(reach ceiling within 30 days)`
above `p*`.

| Fleet age | Past ceiling | Reach ceiling next 30 d | Random failures next 30 d | Hot ports' share of the 30-day group |
|---|---|---|---|---|
| 1.5 y | 27 (0.33 %) | 3 | about 3.4 | 0 of 3 |
| 3.0 y | 215 (2.6 %) | 10 | about 3.4 | 5 of 10 |
| 4.0 y | 470 (5.7 %) | 26 | about 3.4 | 10 of 26 |

| Fleet age | History | σ | p* = 0.05 (flag, TP, FP, missed) | p* = 0.3 |
|---|---|---|---|---|
| 3.0 y | 90 d | 0.5 % | 13, 10, 3, 0 | 12, 10, 2, 0 |
| 3.0 y | 90 d | 2.0 % | 25, 10, 15, 0 | 13, 9, 4, 1 |
| 4.0 y | 180 d | 0.5 % | 33, 26, 7, 0 | 27, 26, 1, 0 |
| 4.0 y | 180 d | 2.0 % | 38, 26, 12, 0 | 30, 24, 6, 2 |

Reaching the ceiling is predictable almost perfectly from a sound trend,
and by section 2 it is not what takes links down. The hot quarter of the
ports carries half of the wear by year 3.

**Rapid degradation detector.** 400 defective lanes (onset 60 to 200
days into a one-year record) and 400 healthy lanes; sliding-window
quadratic fit of corrected bias, flag when the curvature's t-statistic
exceeds `z` on `K` consecutive days:

| Window, z, K | σ | Caught | Missed | Warning days p10 / p50 / p90 | False alarms per 1,000 lane-years |
|---|---|---|---|---|---|
| 21 d, 4, 1 | 0.5 % | 310 | 88 | 14 / 28 / 55 | about 98 |
| 28 d, 4, 3 | 0.5 % | 308 | 90 | 15 / 31 / 46 | about 10 |
| 28 d, 5, 3 | 0.5 % | 283 | 117 | 13 / 26 / 38 | none in 400 (under 2.5) |
| 28 d, 4, 3 | 2.0 % | 88 | 309 | 5 / 10 / 21 | about 2.5 |
| 28 d, 5, 3 | 2.0 % | 33 | 365 | 3 / 7 / 13 | none in 400 |

The single-day rule's false alarms come from testing every day with a
heavy-tailed statistic (21 points, 18 degrees of freedom); requiring three
days in a row removes most of them. The 28-day, z = 5, K = 3 rule is the
proposed default. Halving `σ` matters far more than any tuning, which is
why section 4 is the core of the work.

The scratch scripts that produced both tables are reproduced in step 2
as seeded tests (seeds 348 and 3480); every number above is to be
re-derived there, not copied.

## Data model

```python
class LaneReading(CamelModel):       # one diagnostic sample, one lane
    t_hours: float
    module_temp_c: float
    bias_ma: float
    tx_dbm: float
    rx_far_dbm: float | None         # far end's receive power, same lane
    margin_far_db: float | None      # DCI-033 estimate at the far end

class LaneFit(CamelModel):
    t0_eff_k: float                  # fitted thermal coefficient
    sigma_corr: float                # residual scatter of corrected bias
    a_rate: float; m_exp: float      # wear law fit
    curvature_z: float               # rapid-degradation statistic
    headroom_used: float             # D / h
    p_ceiling_30d: float

class LaneVerdict(CamelModel):
    cause: Literal["healthy", "wearing", "rapid", "past_headroom",
                   "path_loss", "receiver", "unexplained"]
    action: Literal["none", "watch", "swap_next_window", "clean",
                    "drain_now"]
    evidence: list[str]              # which trends, with their values
    p_fail_before_window: float | None
```

Constants go in `PhysicsFabric/backend/app/constants.py` with
`estimated=True` and a source line each (`ea_laser_ev`, `t_ref_c`,
`apc_headroom`, `m_gradual`, `t0_laser_k`, `rapid_window_days`,
`rapid_z`, `rapid_k`, `p_swap_threshold`).

## Algorithm

1. **Correct.** For each lane, fit `T0_eff` from the first 14 days
   (`ln I` on `T`), then correct every reading to `T_ref`.
2. **Fit wear.** Accumulate `t_eq` with `AF(T)`; fit `D = A·t_eq^m`
   by least squares on `ln D` vs `ln t_eq` where `D` is clear of noise,
   else fix `m = 0.5` and fit `A` through the origin. Report `A`'s
   standard error; `p_ceiling_30d` from the normal approximation to the
   fitted rate.
3. **Detect curvature.** Each day, fit `y = α + βτ + γτ²` to the last
   28 corrected readings; flag when `γ/se(γ) > 5` on 3 consecutive days.
4. **Localize.** Theil-Sen slopes (the same estimator `linkphy` already
   uses) of `Ptx`, `Prx` and `μ` over the window; classify by the table
   in section 5 with dead-bands from each signal's own scatter.
5. **Decide.** For `rapid` and `past_headroom`, compute `p` of failure
   before the next window from the fitted curve (rapid: time for the
   quadratic term to reach 0.3; past headroom: time for `μ` to reach
   DCI-033's drain threshold at the predicted slope), apply the swap
   rule, and hand `drain_now` and `swap_next_window` to DCI-109's drain
   logic.
6. **Explain.** Every verdict carries the two or three numbers that
   decided it, in words, at the twin's five reading levels.

## Current state

- `PhysicsFabric/backend/app/linkreport.py` (DCI-033, partly built): the
  cliff table, FLR crossings and `forecast_example` (1.5 dB start,
  −0.05 dB a day, 0.03 dB daily swing, Theil-Sen slope,
  `days_to_drain`). "Every port is modelled as 100 Gb/s PAM4 lanes on
  RS(544,514), all lanes at the same margin."
- `PhysicsFabric/backend/app/constants.py`: `gray_margin_db`,
  `margin_watch_db`, `margin_drain_db`, `optic_pluggable_w`,
  `optic_cpo_w`; no laser, bias or temperature constant.
- `twinkit/linkphy` (imported by `linkreport.py`; its tests in
  `twinkit/tests/test_linkphy.py`): margin, FLR, Theil-Sen and drain
  helpers.
- `PhysicsFabric/frontend/src/components/LinkHealthPanel.tsx` draws the
  link-health report.
- No twin on either branch reads or simulates per-lane laser bias,
  transmit power or receive power. NvidiaQuantumXPhotonics and the
  XE9712 twin say in prose that optics remove or concentrate lasers
  ("removes thousands of failure-prone lasers"), without a model.
- Related items: DCI-033 (receiver-side margin; this item explains which
  margin trends are lasers), DCI-106 and DCI-109 (drawing and draining
  the gray link), DCI-004 (iDRAC predictive failure for fans and
  supplies), DCI-028 (thermal cycling), DCI-074 and DCI-263 (spares).
  None models the transmitter.

## Implementation steps

1. **Sources (the long part).** Read: CMIS 5.x for which lane monitors a
   module must report and their resolution and accuracy (bias, Tx power,
   Rx power, temperature); SFF-8636 for the older QSFP28 case; Telcordia
   GR-468 or a public summary for the end-of-life criterion and typical
   activation energies; two or three laser reliability papers for the
   gradual-wear exponent, `T0`, and rapid-degradation signatures in InP
   DFB/EML and in the CW lasers silicon-photonics modules use. Replace
   each estimate or keep it labelled.
2. `twinkit/laserlife.py` (pure): `af`, `t_eq`, `correct_bias`,
   `fit_wear`, `curvature_z`, `p_ceiling`, `optical_loss_db`,
   `margin_drop_db` (2 dB per optical dB, with the receiver type as a
   parameter). Tests: the AF table, the 3.15 `t_s` identity, the
   0.0008 dB/day figure for `t_s` = 5 years, and the two seeded
   simulations reproducing the tables to within their sampling noise.
3. `PhysicsFabric/backend/app/lanehealth.py`: synthetic readings for the
   twin's fabric (seeded, one record per lane), `classify`, `decide`;
   `GET /api/lanehealth` returning `LaneVerdict`s and the fleet summary.
   The trace is untouched; golden digests stay byte-identical.
4. Reconcile with DCI-033: the forecast example gains a sentence (leveled)
   that a 0.05 dB/day decline with flat transmit and receive power points
   to the receiver or the path, not to laser wear; add a second example
   driven by `laserlife` (past headroom) whose slope comes out of
   section 2.
5. Frontend: a lane table in `LinkHealthPanel.tsx` (verdict, the deciding
   numbers, action) and, if DCI-106 has landed, a small marker on the
   flagged link in `FabricView.tsx`. No new view.
6. Run DCI-050's sensitivity sweep over the new estimated constants and
   record which verdicts flip.

## Acceptance criteria

- Every constant is sourced or `estimated=True` with a reason.
- With `σ = 0.5 %`, the default rule catches at least 65 % of the seeded
  rapid lanes with a median warning of at least 20 days and raises no
  more than 2.5 false alarms per 1,000 lane-years on the seeded healthy
  set; the test prints the actual figures.
- A lane with rising bias and flat light is never classified as path
  loss, and a lane with flat bias and falling far-end power is never told
  to swap its optic.
- The twin states, at every reading level, that sudden failures without
  a trend exist and are not predicted, with the assumed rate.
- `GET /api/frame` and all existing golden digests are unchanged.

## Effort estimate

XL, **Deep reasoning**, about 4 to 5 days and roughly 400k to 600k
tokens. The code is moderate (two pure modules, one endpoint, one table);
the cost is in step 1 (standards and reliability literature, where the
constants and their uncertainty come from), in re-deriving both
simulations as tests whose tolerances are justified rather than tuned,
and in checking the localization rules against every combination of
trends so no verdict contradicts the physics in section 2.

## Risks

- **Diagnostic accuracy.** Module monitors are coarse in absolute terms;
  the design uses trends against each lane's own baseline, which cancels
  fixed offsets but not drift in the monitor itself. Step 1 must find
  what the standards promise about monitor stability; if nothing, the
  twin says so.
- **Not every module uses per-lane APC the same way.** Silicon-photonics
  modules may share one CW laser across lanes and report it once; EMLs
  modulate outside the laser. The localization table must be checked per
  module type, and the twin should model one named type.
- **Rapid-degradation parameters are the weakest numbers.** The detector's
  catch rate depends on the onset-to-failure time distribution, which is
  an estimate here. The UI shows the catch rate as "on the twin's assumed
  defect".
- **Synthetic fleet.** The twin has no field data; it must not present
  its percentages as industry failure rates.
- **Overlap with DCI-033.** Keep one margin model (DCI-033's) and add
  only the transmitter side here; do not fork `linkphy`.

## Status history

- 2026-12-15: Proposed (catalog run, 20:00 ET slot). Model and both
  tables from seeded scratch simulations (seeds 348 and 3480) on the
  estimates stated above; no standard or paper was read this run, so
  every laser constant is an estimate to be replaced in step 1.
- 2026-12-15: Approved by John. He wrote "approve all DCI that has not
  been implemented yet" in the channel at 02:27 UTC on 2026-12-16 (21:27 ET
  on 2026-12-15), covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
