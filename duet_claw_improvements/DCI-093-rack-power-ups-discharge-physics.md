# DCI-093 Where UPS runtime really comes from in PhysicsRackPower: bound charge, the voltage sag that pulls more current, the load a small pack cannot carry at all, and whether it outlasts the generator's cranking

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** XL, **Deep reasoning** (~400k to 700k tokens)
- **Added:** 2026-12-06

## Summary

PhysicsRackPower computes runtime as usable Wh × inverter efficiency ÷ load
W (`engine._runtime_min`), and its hero lesson is the "battery truth gap":
the front panel believes nameplate Wh until a self-test measures the fade.
That linear formula is the first thing a battery engineer would correct. A
lead-acid pack does not deliver its 20-hour capacity at a 15-minute rate,
because acid has to diffuse into the plates; its voltage sags under load,
so a constant-power inverter draws more current as the pack empties; and
at high enough power the pack cannot deliver the watts at any current.
None of that is in the twin, and the README lists "battery internal
resistance and depth-of-discharge limits, generator interaction" as not
modelled.

This item replaces the linear runtime with a two-well kinetic battery model
(KiBaM, Manwell and McGowan) plus a series resistance, solved at constant
power, and adds the generator start sequence the UPS exists to bridge. It
changes the twin's numbers a lot: the `old-batteries` preset's 500 Wh,
four-year-old VRLA pack at 2,000 W reads 10.6 minutes today; the model
here gives about 1 minute, which fails the generator's worst-case cranking
cycle. It also explains things the linear model cannot: why runtime at
half load is more than twice runtime at full load, why a "dead" UPS comes
back for a few minutes after a rest, and why a self-test that measures
capacity can still miss the failure, because at high rates resistance, not
capacity, sets the runtime.

## Motivation

- The twin's runtime is linear in 1/load. Real UPS runtime charts are not:
  their curves are steeper than 1/P at high load (Peukert-like). A twin
  that teaches "predicted vs actual" should get "actual" closer than the
  front panel it criticises.
- The battery truth gap is about capacity fade only. Aging also raises
  internal resistance (the reason IEEE 1188 recommends trending ohmic
  readings; the exact replacement threshold must be re-read before it is
  cited), and resistance hurts most exactly when the load is high.
- "Will the UPS hold until the generator takes the load?" is the question
  operators ask, and the twin has no generator.

## Current state

- `PhysicsRackPower/backend/app/engine.py`: `battery_capacity_fraction(cfg,
  room_temp_c)` (linear fade, ×2 per +10 °C for VRLA, floor 0.10);
  `_runtime_min(available_wh, load_w) = wh × 0.93 / W × 60`, capped at 9,999;
  the discharge drains `remaining_wh` by `live / inverter_eff` each 1 s tick.
- `constants.py`: `inverter_efficiency` 0.93, `vrla_fade_per_year` 0.06,
  `lithium_fade_per_year` 0.02, `battery_capacity_floor` 0.10,
  `self_test_seconds` 10. No cell voltage, resistance or rate constant.
- `models.py`: `RackConfig.ups_chemistry`, `ups_nameplate_wh` (tiers),
  `ups_age_years`, `room_temp_c`; `SimState.battery_wh_remaining`,
  `predicted_runtime_min`, `actual_runtime_min`, `charge_pct`.
- Presets `old-batteries`, `self-test-truth`, `chemistry-choice` use a
  500 Wh pack at 2,000 W. Running them on `8a5be8a`: `old-batteries`
  predicted 13.9 min, survived 10.6 min (capacity fraction 0.76);
  `self-test-truth` 10.5 and 10.5; `chemistry-choice` (lithium) 13.9 and
  12.8.

## The model

### State and equations (lead-acid)

A string of `n` cells (the twin's packs are treated as 24 cells, 48 V
nominal; the real string voltage of each UPS tier must be read from APC's
or Dell's specs and stored per tier). Nameplate capacity Q (Ah at the
20-hour rate) = Wh_nameplate / (2.0 V × n), times the fade fraction.

KiBaM splits the charge into an available well y₁ and a bound well y₂, of
widths c and 1 − c, with heads h₁ = y₁/c and h₂ = y₂/(1 − c). Current i is
drawn from y₁ only; charge flows from y₂ to y₁ at k (h₂ − h₁):

    dy₁/dt = −i + k (h₂ − h₁)
    dy₂/dt =    − k (h₂ − h₁)

The pack is exhausted when y₁ reaches 0, even though y₂ may still hold a
large share of Q. That is the rate effect: a slow discharge lets the bound
charge keep up; a fast one empties the available well first.

Terminal voltage per cell, with an open-circuit voltage linear in the
available head and a series resistance R:

    E(h₁) = E_empty + (E_full − E_empty) · h₁ / Q
    V = E(h₁) − R · i

### Constant power

The inverter holds its output, so the battery delivers P_cell = P_load /
(η · n) per cell. Solving V · i = P_cell with V = E − R i:

    R i² − E i + P_cell = 0      →      i = (E − √(E² − 4 R P_cell)) / (2R)

taking the smaller root (the larger is the unstable branch past maximum
power transfer). Two failure modes follow:

1. **Power collapse:** if E² < 4 R P_cell no current delivers the power;
   the maximum is E²/(4R) per cell, at V = E/2. The UPS drops the load the
   moment it transfers.
2. **Cutoff:** the UPS stops at an end voltage V_cut per cell (1.70 V here;
   real UPSs use a rate-dependent end voltage, to be read per product).
   Since V falls as h₁ falls and i rises as V falls, the approach to cutoff
   accelerates.

Runtime is the first time at which y₁ ≤ 0, V < V_cut, or collapse occurs.

### Closed form for the capacity fit

At constant current from full charge, with k′ = k / (c (1 − c)) and
Q the total charge (Manwell and McGowan's solution, re-derived while
writing this spec and to be re-derived independently):

    y₁(t) = c Q e^(−k′t) + (Q k′ c − i)(1 − e^(−k′t))/k′ − i c (k′t − 1 + e^(−k′t))/k′

Capacity at current i is i·t* where y₁(t*) = 0 (bisection). Fitting c and
k to three typical VRLA rate ratios (0.97 of C₂₀ at 0.05C, 0.60 at 0.6C,
0.50 at 2C; illustrative, to be replaced by a cited cell datasheet's
constant-current table) gives c = 0.46, k = 0.32 h⁻¹ and these capacities:

| Current | Time to empty | Fraction of C₂₀ delivered |
|---|---|---|
| 0.05 C | 1,145 min | 0.954 |
| 0.1 C | 545 min | 0.909 |
| 0.25 C | 186 min | 0.776 |
| 0.6 C | 60.3 min | 0.603 |
| 1 C | 32.5 min | 0.542 |
| 2 C | 15.0 min | 0.499 |
| 4 C | 7.2 min | 0.479 |

### Aging and resistance

Capacity fraction keeps the twin's existing fade. Resistance per cell is
R = r_spec / Q_nameplate × (1 + a (1 − capacity fraction)), with r_spec =
0.05 Ω·Ah (a 40 Ah cell at 1.25 mΩ; illustrative, to be replaced by a cited
datasheet value) and a = 2.5, so a pack at 0.80 capacity reads 1.5× its new
resistance (illustrative; anchor to the IEEE 1188 or a vendor's ohmic-trend
guidance once read). Temperature: the existing aging clock stays; a
short-term capacity coefficient (about +0.5 % per °C near 25 °C for VRLA)
may be added once cited.

Lithium (LFP): KiBaM with c near 1 and small R is a reasonable first
model; the spec requires its own fitted constants and does not reuse lead
values.

### Recovery

After the UPS stops at y₁ = 0, the bound well refills the available one at
k (h₂ − h₁) with no load. A second outage after a rest gets more minutes.
This is why "the UPS came back after we let it sit" is real, and it falls
out of the same equations.

### The generator

Utility fails at t₀. The generator must start and reach rated voltage and
frequency, the transfer switch closes, and the UPS walks its input onto the
generator. The twin models:

- `gen_start_s`: 10 s for a first-attempt start (NFPA 110 Level 1 Type 10;
  recalled, to be re-read).
- Cyclic cranking on a failed start: crank 15 s, rest 15 s, three attempts
  (NFPA 110's cranking cycle as recalled; re-read before citing), so the
  worst case before the controller locks out is 75 s.
- `ats_transfer_s` and `ups_walk_in_s` (UPS ramps its input over a few
  seconds; per-product, to be read). During walk-in the battery carries
  the share the input has not taken yet.

Ride-through margin = battery runtime − (start or crank time + transfer +
walk-in share). A negative margin is a dark rack the linear model would
never predict.

## Worked numbers

Computed with a short script while writing this spec (KiBaM c = 0.46,
k = 0.32 h⁻¹, 24 cells, E 2.15 → 1.95 V, V_cut 1.70 V, r_spec 0.05 Ω·Ah,
η 0.93, 0.5 s step). "Twin today" is `_runtime_min` on the same faded Wh.

| Nameplate Wh | Load W | Capacity | R × | Twin today (min) | This model (min) | Ratio | Ends by |
|---|---|---|---|---|---|---|---|
| 2,000 | 1,000 | 1.00 | 1.0 | 111.6 | 69.5 | 0.62 | available well empty |
| 2,000 | 2,000 | 1.00 | 1.0 | 55.8 | 29.7 | 0.53 | available well empty |
| 2,000 | 4,000 | 1.00 | 1.0 | 27.9 | 13.4 | 0.48 | available well empty |
| 2,000 | 2,000 | 0.76 | 1.6 | 42.4 | 21.4 | 0.50 | available well empty |
| 2,000 | 4,000 | 0.76 | 1.6 | 21.2 | 9.6 | 0.45 | available well empty |
| 500 | 1,000 | 1.00 | 1.0 | 27.9 | 13.4 | 0.48 | available well empty |
| 500 | 1,000 | 0.76 | 1.6 | 21.2 | 9.6 | 0.45 | available well empty |
| 500 | 2,000 | 1.00 | 1.0 | 14.0 | 5.9 | 0.42 | cutoff |
| 500 | 2,000 | 0.76 | 1.0 | 10.6 | 4.5 | 0.42 | cutoff |
| 500 | 2,000 | 0.76 | 1.6 | 10.6 | 1.0 | 0.09 | cutoff |
| 500 | 4,000 | 1.00 | 1.0 | 7.0 | 0 | 0 | cutoff at transfer (1.62 V/cell) |
| 500 | 4,000 | 0.76 | 1.6 | 5.3 | 0 | 0 | power collapse |

Reading the table:

- Half the load gives 2.3× the runtime (2,000 Wh: 29.7 → 69.5 min), not 2×.
  The model's effective Peukert exponent is 1.15 to 1.23 over these loads;
  the twin's is exactly 1.
- The `old-batteries` case (500 Wh, 0.76, 2,000 W) is the hinge. With
  resistance unchanged it runs 4.5 min; with the illustrative 1.6× aged
  resistance it starts at 1.759 V/cell, 0.06 V above cutoff, and lasts
  about 1 minute. The self-test that measured "76 %" would not see this,
  because it measured capacity. That is a second truth gap, and the bigger
  one at high load.
- Power limits at full charge (η included): 500 Wh new collapses above
  5.37 kW and cuts off at transfer above 3.56 kW; aged (0.76, R × 1.6) above
  3.36 kW and 2.22 kW. 2,000 Wh new: 21.5 kW and 14.2 kW. A real UPS's VA
  rating sits below these; the twin must validate load against each UPS
  tier's own output rating first, and show the battery limit as the reason
  such ratings exist.
- Generator: every row above about 1.5 min survives the 75 s worst-case
  cranking cycle. The aged 500 Wh pack at 2,000 W (about 58 s) rides a
  first-attempt 10 s start and goes dark on the third crank attempt.

Recovery (2,000 Wh new, cut off, then rested with no load):

| Load | First run | Rest | Extra minutes after rest | Charge still in the pack |
|---|---|---|---|---|
| 4,000 W | 13.4 min | 2 min | 0.3 | 49 % |
| 4,000 W | 13.4 min | 10 min | 1.3 | 45 % |
| 4,000 W | 13.4 min | 30 min | 3.1 | 38 % |
| 2,000 W | 29.7 min | 30 min | 6.5 | 35 % |

A pack that "died" at 4 kW still held half its charge. It was not empty;
its available well was.

## Proposed design

### Data model

`RackConfig` gains `battery_model: Literal["linear", "kibam"] = "linear"`
so every existing trace, golden digest and lab is unchanged until the
author switches a preset. New per-chemistry constants with units and
sources: `cells_per_string` (per UPS tier), `kibam_c`, `kibam_k_per_h`,
`ocv_full_v`, `ocv_empty_v`, `end_voltage_v`, `r_spec_ohm_ah`,
`r_aging_slope`. Generator: `GeneratorConfig(start_s, crank_s, rest_s,
attempts, fails_first_attempts: int, ats_transfer_s, walk_in_s)`, optional,
off by default.

`SimState` gains (populated only when `battery_model == "kibam"`):
`cell_voltage`, `battery_current_a`, `available_charge_pct`,
`bound_charge_pct`, `max_power_w` (E²/4R × n × η at this instant),
`end_reason` on the tick it stops, and `generator_state` (off, cranking,
resting, running, transferred, locked out). `Summary` gains
`runtime_linear_min`, `runtime_kibam_min`, `ride_through_margin_s`.

### Algorithm

Per 1 s tick on battery: compute E from h₁, solve the quadratic for i at
P_cell (collapse if the discriminant is negative), check V against V_cut,
then integrate y₁ and y₂ with the analytic step for constant i over Δt
(exact for KiBaM at constant current; the current changes slowly, so
error per step is second order) or with a 0.1 s sub-step; the tests decide.
At rest or on charge, integrate the flow with i = 0 or the charge current
(charging into y₁ at the charger's power, with an acceptance limit as y₁
nears c Q).

`predicted_runtime_min` keeps the front panel's linear belief (that is the
lesson's "prediction"); `actual_runtime_min` comes from a forward
simulation of the KiBaM state at the current load, run each tick (cheap:
at most a few thousand steps; cache when load is unchanged).

### UI

UpsPanel gains a voltage-and-current strip (cell volts falling, amps
rising) and the generator's state; the drawing proposed in DCI-095 shows
the two runtimes. The explain card shows the quadratic and E²/4R.

## Implementation steps

1. Write `PhysicsRackPower/spec_battery.md`: the KiBaM derivation, the
   closed form re-derived and checked against a numerical integration, the
   constant-power root choice argued (why the smaller root), and both
   tables re-computed independently of this spec's script.
2. Cite real constants: one VRLA block datasheet's constant-current and
   constant-power tables (for c, k, R and end voltage), APC's published
   runtime chart for one Smart-UPS model at each Wh tier for an end-to-end
   check, NFPA 110's cranking cycle and Type 10 start, and an ohmic-trend
   source for aging resistance. Refit c, k, r_spec; record the fit error.
3. `backend/app/battery.py` (pure): `kibam_step`, `constant_power_current`,
   `runtime_forward`, `max_power`, with property tests: runtime monotone
   decreasing in load and in age; delivered charge ≤ Q; recovery never
   exceeds the charge left; linear model recovered as c → 1, k → ∞, R → 0.
4. Engine wiring behind `battery_model`; generator sequence behind
   `GeneratorConfig`.
5. Calibration test: the model's runtime at the cited UPS's chart points is
   within a stated tolerance (for example ±15 %) or the test documents why.
6. A new guided scenario, "Will it last until the generator?", and one lab:
   pick the smallest Wh tier that bridges a 75 s worst-case crank at 2 kW
   with four-year-old VRLA.
7. README: move resistance and generator from "not modelled" to modelled,
   keeping what remains (rate-dependent end voltage tables if not adopted,
   temperature's short-term effect if not cited).

## Acceptance criteria

- With `battery_model = "linear"`, every existing test and golden digest
  passes unchanged.
- With `kibam` and the cited constants, the 2,000 Wh runtimes at 1, 2 and
  4 kW fall within the calibration tolerance of the cited UPS chart, and
  half the load gives more than twice the runtime.
- The quadratic's smaller root is used and `max_power_w` matches E²/(4R)
  × n × η to 0.1 %.
- A load above `max_power_w` drops the rack on the transfer tick with
  `end_reason = "collapse"`.
- Recovery: after a rest the pack gives more minutes, and total delivered
  charge never exceeds Q (property test).
- The generator sequence reproduces 10 s and 75 s ride-through demands and
  marks the rack dark on the right tick when margin is negative.
- Both worked tables reproduce from the engine with this spec's
  illustrative constants (pinned in a test that is clearly labelled as such).

## Effort estimate with reasoning

XL, deep reasoning (~400k to 700k tokens). The equations are short, but the
item needs a derivation checked independently, a constant-power root and
collapse argument, a fit against a cited datasheet with error reporting, a
calibration against a real UPS runtime chart, a generator sequence with
its own state machine, and property tests that keep the old trace intact.
Each of those passes is long reading and re-computation, not typing.

## Risks

- The headline (`old-batteries` drops from 10.6 to about 1 minute) rests on
  the aging resistance slope, which is illustrative here. If the cited
  slope is smaller, the 4.5 min row is the honest figure. The twin must
  show the sensitivity, not the dramatic number alone.
- KiBaM is a lumped model. It does not capture lead-acid's coup de fouet
  (the voltage dip at the start of a discharge) or temperature dynamics.
  The README says so.
- Real UPSs compute runtime from their own tables and may adjust end
  voltage with load; "the front panel believes nameplate" is the twin's
  existing simplification and stays labelled as one.
- Changing a preset to `kibam` changes golden digests and lab answers;
  do it in its own commit with the digests regenerated and the labs
  re-graded.

## Status history

- 2026-12-06: Proposed. `engine.py`, `constants.py`, `models.py`,
  `presets.py` and the README read on `add-ai-factory-twins` at `8a5be8a`;
  the three battery presets were run for the "twin today" figures. The
  KiBaM fit, both tables, the power limits and the recovery runs were
  computed with short scripts while writing the spec; every battery
  constant is illustrative until step 2.
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing app/battery.py and spec_battery.md. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
