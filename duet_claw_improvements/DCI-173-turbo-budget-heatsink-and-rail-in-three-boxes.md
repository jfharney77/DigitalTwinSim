# DCI-173 One Core Ultra 9 285K in three boxes: Intel's moving-average turbo budget, the heatsink's heat capacity and the supply rail as one model, where the tower holds 250 W, the 1U rack and slim boxes fall to 125 W after 36.5 s, and the 65 W cooler sinks to 65 W after 122 s

- **Category:** Intelligence (**Deep reasoning**)
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** XL, **Deep reasoning** (~400k to 700k tokens)
- **Added:** 2026-12-10

## Summary

The same processor, the Core Ultra 9 285K (Intel: 125 W base power, 250 W
maximum turbo power, 105 °C max operating temperature), ships in three Dell
boxes the repo models or will: the Dell Pro Max Tower T2
(`DellProMaxTowerT2/`, where the twin runs it at 250 W), the Dell Pro
Precision 7 R1 rack workstation (`DellProPrecision7R1/`, 1U, where the twin
runs it at 125 W) and the Dell Pro Max Slim (DCI-172, with a 65 W or 125 W
cooler and 18 A supply rails). Today each twin types one number for the
processor's watts. None says **how long** the turbo lasts, **what ends it**,
or what the processor settles to.

This item builds `twinkit/turbo.py`: one physically grounded model with
three limiters, run on each box's parameters.

1. **The turbo budget** (Intel's running-average power limit): the
   processor tracks an exponentially weighted moving average of its package
   power with time constant τ and may draw up to PL2 while that average is
   below PL1.
2. **The heatsink**: a lumped thermal capacitance with a resistance to the
   air, under a fast junction-to-heatsink resistance; the processor slows
   when the junction reaches 105 °C.
3. **The rail**: the supply rail that feeds the processor's regulator caps
   the package power at rail amps × 12 V × regulator efficiency.

At every instant the package draws the smallest of PL2, the budget's limit,
the thermal limit and the rail limit, and the model reports which one binds.
The headline results (every R, C, τ and efficiency an estimate, listed
below):

| Box (285K, all-core load from idle, 35 °C at the cooler) | 0 to 36.5 s | then | after ~2 min | settles at |
|---|---|---|---|---|
| Tower T2, 250 W-class cooler, PL1 = PL2 = 250 W | 250 W | 250 W | 250 W | 250 W, Tj 104 °C at 600 s |
| Tower T2, same cooler, PL1 125 / PL2 250 | 250 W | 125 W (budget) | 125 W | 125 W, Tj 70 °C |
| 7 R1 (1U) or Slim, 125 W cooler | 250 W | 125 W (budget) | 125 W | 125 W, Tj ≈ 102 °C |
| Slim, 125 W cooler, CPU on one 18 A rail | 194 W (rail) for 54.7 s | 125 W (budget) | 125 W | 125 W |
| Slim, 65 W cooler | 250 W | 125 W (budget) | 65 W from 122 s (heatsink) | 65 W, Tj 105 °C |

The point the twins are missing: **the cooler, not the processor's label,
sets the sustained watts**, and on the 65 W cooler a "125 W" processor
delivers 65 W after two minutes, roughly 64 % of its turbo clock by a
cube-law estimate (0.80 of the 125 W cooler's sustained clock).

## Motivation

Three twins quote the same 285K at three different wattages (250, 125 and,
for the Slim, an open question) without a mechanism connecting them.
`PhysicsClient` already has a PL2 window, but as a fixed countdown
(`pl2_tau_s`, re-armed on a load step), which cannot say why a second burst
after a short pause is shorter than the first. A shared, sourced mechanism
makes the boxes comparable, turns "how long does turbo last" into a
computed answer, and gives DCI-172's "cooler picks the sustained watts" a
curve instead of a step.

## Current state

- `DellProMaxTowerT2/backend/app/engine.py`: `CPU_PEAK_W = CPUS[FITTED_CPU].turbo_w
  # 250`; the comment says Dell runs the 125 W K-series part at 250 W; no
  time dimension on the processor's watts.
- `DellProPrecision7R1/backend/app/engine.py`: steps place "CPU 125 W"
  beside "GPU 100% at 300 W"; no turbo.
- `PhysicsClient/backend/app/engine.py`: `pl2 = pl1 * C("pl2_multiplier")`,
  `boost_left = C("pl2_tau_s")` re-armed on each load step; first-order
  temperatures `t_cpu += (t_cpu_ss - t_cpu) * DT / C("cpu_tau")`.
  `PhysicsClient/backend/app/constants.py`: "estimate — mobile Tjmax proxy"
  100 °C.
- DCI-101 draws PhysicsClient's existing boost countdown; it does not change
  the mechanism. No catalog item, `TWIN_IMPROVEMENTS.md` entry or
  `future_enhancements/` spec models the moving-average budget.

## The model

### State and limiters

State: the budget's running average P̄(t) and the heatsink temperature
T_h(t). Parameters per box: PL1, PL2, τ, R_jc (junction to heatsink, K/W),
R_ha (heatsink to air, K/W), C_h (heatsink heat capacity, J/K), T_in (air at
the cooler), Tj_max = 105 °C, and optionally a rail (I_rail, η_vr).

Limits at time t:

- `L_turbo = PL2`
- `L_budget = PL1 if P̄ ≥ PL1 else PL2`
- `L_thermal = (Tj_max − T_h) / R_jc` (junction at its limit, quasi-static:
  the die's own time constant is milliseconds against the heatsink's
  minutes)
- `L_rail = I_rail × 12 × η_vr`

Package power `P = min(demand, L_turbo, L_budget, L_thermal, L_rail)`, and

    τ · dP̄/dt = P − P̄
    C_h · dT_h/dt = P − (T_h − T_in) / R_ha
    T_j = T_h + P · R_jc

### Closed forms (the test oracles)

**Turbo length from a steady start.** With P held at a constant P_b > PL1
from average P̄₀, P̄ reaches PL1 at

    t_b = τ · ln( (P_b − P̄₀) / (P_b − PL1) )

With τ = 56 s, P̄₀ = 10 W (idle), PL1 = 125 W: P_b = 250 W gives
t_b = 56 · ln(240/125) = **36.5 s**; P_b = 194.4 W (one 18 A rail) gives
56 · ln(184.4/69.4) = **54.7 s**. A lower turbo lasts longer, and the
energy spent above PL1 falls from 4.57 kJ to 3.80 kJ.

**Re-arming after a pause.** After a burst ends at P̄ = PL1 and the
processor idles for g seconds, P̄ = P_idle + (PL1 − P_idle) · e^(−g/τ), and
the next burst lasts τ · ln((PL2 − P̄)/(PL2 − PL1)):

| Idle gap g | P̄ at restart | Next burst at 250 W |
|---|---|---|
| 30 s | 77.3 W | 18.1 s |
| 60 s | 49.4 W | 26.5 s |
| ∞ | 10.0 W | 36.5 s |

This is what a fixed countdown cannot reproduce: a build-and-test loop with
30 s pauses gets half the turbo of the first run.

**Time to the junction limit at constant power.** With the heatsink
starting at T_h0 and P constant, T_h(t) = T_ss − (T_ss − T_h0)·e^(−t/(R_ha C_h)),
T_ss = T_in + P·R_ha; the junction reaches Tj_max when
T_h = Tj_max − P·R_jc:

    t_th = R_ha C_h · ln( (T_ss − T_h0) / (T_ss − (Tj_max − P R_jc)) )

For the Slim's 65 W cooler (below) at 250 W from idle: 334 s ·
ln(222.5/199.3) = 36.9 s, so the budget (36.5 s) wins the race by 0.4 s.
Then at 125 W from T_h = 67.4 °C: 334 s · ln(83.6/64.7) = 85.6 s more, so the
heatsink takes over at **122 s**. The simulation reproduces both to 0.1 s.

**Sustained watts.** At steady state the binding limit is
`min(PL1, (Tj_max − T_in) / (R_jc + R_ha), L_rail)`.

### Parameters (all estimates unless marked)

A cooler sold as "X W" is read as: X W keeps the junction at 105 °C with
35 °C air at the cooler. So R_ha = (Tj_max − T_in − X·R_jc)/X:

| Cooler | R_jc | R_ha | C_h | R_ha·C_h |
|---|---|---|---|---|
| Slim "65W CPU Air Cooler" | 0.15 K/W | 0.927 K/W | 360 J/K (≈0.4 kg Al) | 334 s |
| Slim "125W CPU Air Cooler", 7 R1 1U | 0.15 | 0.410 | 550 J/K (Slim), 450 J/K (1U) | 226 s, 184 s |
| Tower T2 (Dell runs 250 W) | 0.15 | 0.130 | 1,200 J/K | 156 s |

τ = 56 s, P_idle = 10 W, η_vr = 0.90 are estimates. Intel's datasheet and
Dell's BIOS defaults for each box are implementation step 1. That the
cooler's name fixes its steady state at exactly its watts is circular by
construction; the twin must say so, and replace it with a measured or
published thermal resistance where one exists.

### Leakage, stated as a sensitivity

Static power rises with temperature, P_leak(T) = P_l0·e^((T − 60)/θ). The
loop is stable without the Tj_max clamp only when the loop gain
`G = (R_jc + R_ha) · dP_leak/dT < 1`. With P_l0 = 15 W and θ = 40 K (both
estimates), at 105 °C P_leak ≈ 46 W and dP_leak/dT ≈ 1.16 W/K, so on the
65 W cooler G ≈ 1.24: the clamp is doing real work, and of the 65 W
sustained only about 19 W is switching. That would put the sustained clock
far below the cube-law 64 %. The leakage constants are the largest unknown in
the item, so the model ships with leakage off by default and the panel shows
the sensitivity, not a claim.

### Clock

Reported as an estimate only: f/f_turbo ≈ (P_dyn / P_dyn,turbo)^(1/3), with
P_dyn = P (leakage off). 125 W: 0.79; 65 W: 0.64.

## Proposed design

- `twinkit/turbo.py`: `TurboParams`, `BoxThermal`, `Rail` (pydantic,
  units via `twinkit/units.py`), `simulate_turbo(params, demand, dt) ->
  list[TurboSample]` with `binding` per sample, and the four closed forms
  above as functions.
- `twinkit/tests/test_turbo.py`: closed forms equal the simulation (t_b,
  t_th, re-arm table) within dt; package power never exceeds any limiter;
  the 65 W-cooler case binds in the order turbo → budget → thermal; the
  T2 with PL1 = PL2 never leaves "turbo"; property tests (Hypothesis, via
  `twinkit/proptest.py`) that sustained power is non-decreasing in cooler
  rating and non-increasing in T_in.
- Adoption, each behind a default that keeps today's digest:
  `DellProMaxTowerT2` (`turbo_mode = "fixed"` today; `"budget"` draws the
  first 120 s as a curve), `DellProPrecision7R1` (rack inlet as T_in),
  DCI-172's Slim if built. `PhysicsClient` keeps its countdown and gains a
  note pointing to the shared model; changing it is a separate decision.
- A small `TurboPanel` (shared in `packages/twin-ui`): package watts against
  seconds with the binding limiter as the line's colour, PL1 and PL2 as
  ticks, and the junction temperature on a second axis.

## Implementation steps

1. Read Intel's Core Ultra 200S datasheet (volume 1) for the power-limit
   mechanism, τ's default and range, and the "Intel Default Settings"
   profiles; read Dell's documentation for each box's BIOS defaults and
   cooler pairings. Record each with its section; keep the rest labelled
   estimates.
2. Write `spec_turbo.md` beside the module with the derivations above and
   the tables re-computed by an independent script,
   `tools/turbo_tables.py`.
3. `twinkit/turbo.py` and its tests, including the closed-form oracles.
4. Adopt in T2 and 7 R1 behind the defaults; golden digests unchanged by
   default, and one accepted digest per twin for the new mode.
5. `TurboPanel` with Vitest cases for the binding-colour segments.

## Acceptance criteria

- `t_b(250, 10, 125, 56) = 36.53 s` and `t_b(194.4, …) = 54.72 s`; the
  re-arm table reproduces to 0.1 s; the 65 W-cooler handover to the
  heatsink happens at 122.2 ± 0.2 s in simulation.
- Every parameter in every adopting twin carries a source or "estimate".
- Default traces byte-identical in every adopting twin.

## Effort estimate with reasoning

XL, **Deep reasoning** (~400k to 700k tokens). The model is small but has to
be right in three ways at once: the budget mechanism against Intel's
datasheet, the thermal network against plausible cooler data, and the
adoption without changing any existing answer. The derivations, the
independent table script and the sensitivity on leakage need several long
verification passes.

## Risks

- Dell's BIOS may set PL1 = PL2 in some boxes (as the T2 twin assumes) or
  use a different τ; the model takes them as inputs, but the headline table
  changes.
- The cooler-rating reading of R_ha is a modelling choice; if Dell or the
  cooler vendor publishes a thermal resistance, it replaces it.
- Leakage could dominate the sustained clock; kept as a sensitivity, not a
  claim, until a source pins it.

## Status history

- 2026-12-10: Proposed (00:00 ET slot). Intel ARK read for the 285K
  (125 / 250 W, 105 °C) and 285 (65 / 182 W); the tables are from a scratch
  simulation (dt 0.05 s) and the closed forms above, which agree.
- 2026-12-10: Approved. John wrote "Approve all" in the channel at 03:25
  UTC on 2026-12-11, covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
