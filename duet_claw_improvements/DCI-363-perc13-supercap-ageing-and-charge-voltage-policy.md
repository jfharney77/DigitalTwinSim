# DCI-363 When DellPERC13's supercapacitor stops covering the save: a cell ageing model (capacitance fade and resistance growth whose pace doubles about every 6.8 °C and every 0.2 V) turns the twin's flat 70 % into a date, and charging only as high as the save needs keeps write-back on for about 15 years at a 40 °C pack, against 6.8 years charged to full voltage and 8.7 at the best fixed voltage (2.45 V a cell) (estimates)

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** XL, **Deep reasoning** (~400k to 700k tokens)
- **Added:** 2026-12-16

## Summary

DellPERC13 is the suite's write-back story: the controller acknowledges a
write from cache only while its supercapacitor holds enough energy to copy
the cache to flash after a power cut. Its engine states the energy sum
(`save_joules()` = 15 W × 8,192 MB / 400 MB/s = 307.2 J; arming threshold
1.25 × that = 384 J) and two pack states, new (800 J) and aged
(`PACK_AGED_FRACTION = 0.7`, 560 J). "Aged" is a constant with no clock.

This item gives the pack a clock and the controller a decision:

1. **Physics of usable energy.** Energy a series stack delivers to a
   constant-power save through a converter, including the resistive loss
   that grows as the voltage falls and the cut-off where the stack can no
   longer supply the power at all.
2. **Ageing.** Capacitance fade and resistance growth driven by
   temperature and by the voltage the cells are held at.
3. **Policy.** The charge voltage is the controller's one lever: higher
   voltage gives more margin now and ages the cells faster. A policy that
   charges only to the voltage the save needs, recomputed after each learn
   cycle, about doubles the years of write-back over charging to full.

Every number below comes from a scratch prototype of the stated formulas
with estimated constants (Dell publishes no capacity, cell count, charge
voltage or save time for the H975i). The prototype reproduces the twin's
own figures closely: **787 J usable new at full charge (twin: 800 J)** and
**74 % of that at end of life (twin: 70 %)**, so the constants sit where
the twin already stands.

## Motivation

- A supercapacitor pack does not fail suddenly; it fades until one day the
  learn cycle says it can no longer cover the save, and the controller
  silently drops to write-through (the twin's own `policy_outcomes()` shows
  the latency cost: 30 µs against 240 µs per acknowledgement). Knowing
  *when* that happens is the operational question.
- The lever is real: supercapacitor ageing is strongly voltage-dependent,
  and controllers that hold cells below their rated voltage trade margin
  for life. The twin can show that trade with one dial.
- It gives iDRAC-style prognostics (DCI-004) a second, physically grounded
  subject: a predicted replacement date from a fitted fade trajectory.

## Current state

- `DellPERC13/backend/app/engine.py`: constants `CACHE_GB = 8.0`,
  `FLASH_WRITE_MB_S = 400.0`, `SAVE_WATTS = 15.0`, `PACK_NEW_J = 800.0`,
  `PACK_AGED_FRACTION = 0.7`, `ARM_MARGIN = 1.25`, `CHARGE_WATTS = 6.0`;
  functions `save_seconds()`, `save_joules()`, `arm_threshold_joules()`,
  `energy_budget()`, `_run(pack_capacity_j, honour_pack)`, `simulate()`,
  `policy_outcomes()`. All labelled illustrative.
- `ControllerView.tsx` draws the block map; DCI-116 (In progress) adds the
  pack gauge and write ledger.
- Nothing models time beyond the three-day dark step.

## Proposed design

### 1. Usable energy at constant power

Stack of N cells in series, each of capacitance C and resistance R, so
stack C_s = C/N, R_s = N·R. The converter delivers P_out = 15 W with
efficiency η, so the stack supplies P_in = P_out/η. With open-circuit
stack voltage V and current I:

    (V − I·R_s) · I = P_in   →   I = (V − √(V² − 4·R_s·P_in)) / (2·R_s)
    dV/dt = −I / C_s

The save runs until either the converter's input falls below V_min
(V − I·R_s < V_min) or no real current exists (V² < 4·R_s·P_in, the
maximum-power limit). Usable energy E_use(C, R, V_charge) = P_out × t_run.
For small R this tends to η·½·C_s·(V_charge² − V_min²); the resistive term
matters at the low end, where the current is largest (8.3 A at 2.0 V in
the reference pack, 1.9 W lost in a 28 mΩ stack, 12 % of the load).

### 2. Ageing

Ageing is tracked as equivalent hours τ at a reference condition
(65 °C, 2.7 V a cell), accumulated as

    dτ/dt = AF(T, V) = 2^((T − 65)/ΔT_d) · 2^((V − 2.7)/ΔV_d)

with ΔT_d = 40 / log₂(87,600/1,500) = **6.82 °C**, calibrated so a cell
that reaches end of life at 1,500 h at 65 °C and 2.7 V lasts 10 years at
25 °C (two figures typical of 2.7 V EDLC datasheets; replace with the real
cell's), and ΔV_d = 0.2 V (estimate). With f = τ / 1,500 h:

    C(f) = C₀ · (1 − 0.2·√f)      (20 % fade at end of life, fast early)
    R(f) = R₀ · (1 + f)           (resistance doubled at end of life)

### 3. The decision

Write-back is allowed while E_use ≥ ARM = 384 J (the twin's rule). The
controller measures Ĉ and R̂ at each learn cycle (C from the voltage drop
under a known discharge current, C = I·Δt/ΔV; R from the instantaneous
step, R = ΔV_step / I) and chooses the charge voltage.

- **Fixed policy:** charge to V_fix always.
- **Just-enough policy:** after each learn cycle, find by bisection the
  least V* such that E_use(Ĉ, R̂, V*) ≥ ARM × (1 + g), where the guard g
  covers measurement error, fade until the next learn cycle and a cold
  save. If V* exceeds the rated 2.7 V, drop to write-through and raise
  "replace pack". Fit Ĉ against √τ over the learn-cycle history and
  project the date V* reaches 2.7 V: that is the replacement forecast.

### Reference pack (estimates)

Two 150 F, 14 mΩ cells in series; V_min = 2.0 V (stack); η = 0.90;
P_out = 15 W.

| Charge (per cell) | Usable new |
|---|---|
| 2.7 V | 787 J |
| 2.5 V | 649 J |
| 2.3 V | 522 J |
| 2.1 V | 406 J |

Least voltage for ARM × 1.10 (422 J) with a new pack: **2.13 V a cell.**

### Years of write-back, by pack temperature (weekly learn cycles)

| Pack °C | Fixed 2.7 V | Fixed 2.5 V | Fixed 2.3 V | Just-enough (g = 10 %) |
|---|---|---|---|---|
| 35 | 11.3 | 14.2 | 12.7 | 20 + |
| 40 | 6.8 | 8.5 | 7.6 | 15.4 |
| 45 | 4.1 | 5.1 | 4.6 | 9.3 |
| 50 | 2.5 | 3.1 | 2.8 | 5.6 |

At 40 °C the best fixed voltage is **2.45 V (8.7 years)**: lower voltages
start too close to the line and higher ones age too fast. The just-enough
policy walks the charge from 2.13 V to 2.70 V over 15.4 years
(2.18 V after one year, 2.28 after five, 2.43 after ten). Guard
sensitivity at 40 °C: g = 0.2 gives 11.0 years, g = 0.3 gives 7.8, so the
benefit depends on how well the learn cycle measures C and R.

### Data model

- `PackCell` (c0_f, esr0_mohm, v_rated, cells_in_series, v_min_stack,
  efficiency, tau_eol_h, temp_doubling_c, volt_doubling_v), every field
  with a `basis` string.
- `PackAge` (fade_fraction, capacitance_f, esr_mohm, charge_v_per_cell,
  usable_j, arm_j, write_back: bool).
- `PackLifeRow` (policy, pack_c, years_of_write_back, final_charge_v).
- `pack_life(policy, temp_c, guard)` and `pack_trajectory(...)` as pure
  functions beside `energy_budget()`; `/api/pack-life` serves the table.

## Implementation steps

1. Look for any Dell or Broadcom statement on the H975i pack (cells,
   voltage, learn cycle period) and a real 2.7 V EDLC datasheet's life
   and voltage-derating curves; replace the estimates with what is found,
   labelled.
2. Write `DellPERC13/docs/spec_pack_ageing.md` with the three formulas, the
   two lemmas below and the reference tables.
   - Lemma 1: for R → 0, E_use → η·½·C_s·(V² − V_min²).
   - Lemma 2 (to prove or refute): for fixed V the life is decreasing in T; for fixed T it is
     unimodal in V (energy rises with V while AF rises exponentially), so
     a best fixed voltage exists, and the just-enough policy, which at
     every moment holds the least V that keeps write-back, ages no faster
     than any fixed policy that still has write-back at that moment.
3. Write an independent `tools/pack_tables.py` that reproduces both tables
   with a different integrator (closed-form in the R → 0 limit plus a
   Runge-Kutta check), and compare.
4. Write `DellPERC13/backend/app/pack.py` with `usable_joules`, `age`,
   `pack_life`, and tests pinning 787 / 649 / 522 / 406 J, 2.13 V, and the
   40 °C row (6.8 / 8.5 / 7.6 / 15.4 years) to ±0.1 year.
5. Derive `PACK_NEW_J` and `PACK_AGED_FRACTION` from `pack.py` (or test
   that the literals agree within 3 % and 5 points), leaving `simulate()`
   and the golden trace byte-identical.
6. Add a `/api/pack-life` endpoint and a small chart (years against pack
   temperature, one line per policy) on the use-case page.

## Acceptance criteria

- The prototype tables are reproduced by both `pack.py` and the
  independent tool.
- A test shows life is non-increasing in pack temperature for every policy
  and that the just-enough policy is at least as long as the best fixed
  voltage at every tabulated temperature.
- Every constant carries a basis; nothing is presented as Dell's.
- The existing trace, counters and golden file are unchanged.

## Effort estimate

XL, **Deep reasoning**: the physics is short but the verification is not.
The usable-energy integral needs the maximum-power cut-off handled
correctly, the ageing law needs calibrating and its sensitivity shown, the
policy's optimality claim needs a proof sketch and a numerical check, and
two independent implementations must agree. Expect long, token-heavy
design and checking passes (~400k to 700k tokens).

## Risks

- Supercapacitor ageing laws vary by maker; the √f fade and the voltage
  doubling step are common modelling choices, not universal. Present the
  results as the shape of the trade-off and keep the calibration editable.
- The controller's real learn-cycle cadence and guard are unpublished;
  the guard sensitivity row is the honest way to show that.
- Pack temperature depends on where the front controller sits behind the
  drives; DCI-178's front-bay thermal model is the natural source once it
  lands. Until then the table uses pack temperature as the input.
- A cold save raises R; the guard should include it or the model should
  take the save-time temperature as a second input.

## Status history

- 2026-12-16: Proposed (catalog run, 08:00 ET slot, started from the
  channel). PERC13 constants read from `DellPERC13/backend/app/engine.py`
  on `add-ai-factory-twins` at `5f368ec`; every table figure from a scratch
  prototype of the formulas above with the stated estimated constants
  (weekly time step, bisection to 30 iterations, 5 ms integration step).
- 2026-12-27: Approved by John ("Yes, update the catalog", 11:29 UTC, in answer
  to a question about approving DCI-351 to DCI-406).
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
