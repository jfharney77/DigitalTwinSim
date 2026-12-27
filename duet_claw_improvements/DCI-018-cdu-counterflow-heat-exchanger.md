# DCI-018 A real counterflow heat exchanger for PhysicsCDU, and the lessons re-derived on it

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented
- **Effort:** XL, **Deep reasoning** (~400k to 700k tokens)
- **Added:** 2026-12-04

## Summary

PhysicsCDU's heat exchanger is a lump, `approach = Q / (UA × ff)` with
UA = 7 kW/K, which gives a 31 K approach at the rated 220 kW. Real CDU plate
heat exchangers run a 2 to 5 K approach; the repo's own CLAUDE.md records this
as the one known physics defect left open after the November fix. This item
replaces the lump with an effectiveness-NTU counterflow model whose conductance
depends on both loops' flows, makes the cold-plate resistance depend on flow,
and then does the hard part: re-derives every lesson, preset and lab number the
twin teaches, because most of them exist only because the exchanger was 10×
too weak.

## Motivation

- The defect is acknowledged and unowned. `future_enhancements/35` (status:
  built 2026-11-27) says: "The heat exchanger's UA is still unrealistic (about
  a 30 K approach) and was left alone." CLAUDE.md repeats it under "What the
  2026-09-22 survey found broken": "the heat exchanger's UA gives about a 30 K
  approach where real units run 2–5 K."
- The wrong exchanger props up the flagship lesson. The worked numbers below
  show that the coordinated-versus-cascade lesson appears at about 30 °C
  facility water only because 31 K of the chip's 56 K rise above facility
  water is the exchanger. With a real exchanger the rise is about 28 K, and no
  facility temperature the model allows (8 to 45 °C) reaches the 87 °C trip.
- The fix changes what the twin teaches, and in a direction that matches the
  industry: warm-water direct liquid cooling works because the exchanger and
  loop take only a few kelvin; the real risks are facility-side starvation,
  fouling and the cold-plate resistance itself. A twin that teaches "the CDU
  is the bottleneck" is teaching the wrong mental model.

## Current state

All paths on `add-ai-factory-twins`; `main` has no PhysicsCDU.

- `PhysicsCDU/backend/app/engine.py`: each tick computes
  `emergent = facility_supply + q_it / (ua * ff)` with
  `ff = (flow / flow_nominal) ** 0.6`, lags supply with `tau_loop_s`, derives
  the secondary return exactly from Q and flow, sets facility flow from a fixed
  design ΔT, and sets the chip as
  `supply + q_it / (2 ṁ cp) + q_bank × r_chip`. The docstring states the
  simplification: "the heat exchanger is a UA × flow-factor lump rather than an
  NTU integration."
- `PhysicsCDU/backend/app/constants.py`: `hx_ua_kw_per_k = 7.0` (estimate),
  `flow_ff_exponent = 0.6`, `flow_nominal_lpm = 340`, `pump_single_flow_lpm =
  210`, `pump_parallel_exponent = 0.65`, `cp_pg25 = 3.8`, `rho_pg25 = 1.04`,
  `tau_loop_s = 60`, `fac_design_dt_c = 6`, `group_kw = 40`,
  `r_chip_k_per_kw = 0.5` (published range 9 to 31 K per kW of chip),
  `chip_target_c = 85`, `chip_trip_c = 87`, `dew_margin_c`.
- `PhysicsCDU/backend/app/labs.py`: `EQ_APPROACH = "T_supply = T_facility +
  Q / (UA × (flow/nominal)^0.6)"`, used by several labs, and pinned lab numbers
  such as "six banks, 100%, coordinated, 400 L/min delivers about 236".
- `PhysicsCDU/backend/app/models.py`: `Environment.facility_supply_c` is
  limited to 8 to 45 °C, default 17; `SimState.approach_c`.
- `PhysicsCDU/backend/app/presets.py` and `anatomy.py` explain the approach in
  copy at three reading levels.
- Not covered elsewhere: DCI-001 is a die-level thermal network inside the GPU
  twin; DCI-010 is the R760 air map; `DellIR7000/` balances liquid plus air
  heat but has no exchanger model. No spec in `future_enhancements/` or
  `physics_specs/` proposes an NTU model.

## Proposed design

### 1. Heat exchanger: counterflow ε-NTU

Capacity rates (kW/K):

- Secondary (rack) loop: `C_s = ṁ_s · cp_pg`, with `ṁ_s = flow/60 · ρ_pg`.
  At 340 L/min: 5.893 kg/s × 3.8 = 22.39 kW/K.
- Primary (facility) loop: the valve holds a design ΔT, so
  `C_p = min(Q / ΔT_fac, C_p,max)`, where `C_p,max` is new: the most facility
  flow the branch can deliver (design value 36.7 kW/K, which is 220 kW at
  6 K). When the valve saturates, facility ΔT rises above 6 K.

With `C_min = min(C_s, C_p)`, `C_r = C_min / C_max`, `NTU = UA / C_min`:

```
ε = (1 − exp(−NTU (1 − C_r))) / (1 − C_r exp(−NTU (1 − C_r)))      C_r < 1
ε = NTU / (1 + NTU)                                                 C_r = 1
```

Q is fixed by the IT load (the twin's identity), so the exchanger sets the
secondary supply temperature, closed form, no iteration:

```
Q = ε C_min (T_s,ret − T_p,sup)        T_s,ret = T_s,sup + Q / C_s
⇒ approach a = T_s,sup − T_p,sup = Q (1 / (ε C_min) − 1 / C_s)
```

When `C_s` is the smaller rate this is `ΔT_s (1/ε − 1)`: the approach is the
secondary loop rise scaled by how far the exchanger is from perfect.

### 2. UA depends on both flows

Series resistances, each side's film coefficient following a plate-exchanger
correlation `Nu ∝ Re^n Pr^(1/3)` with n ≈ 0.65:

```
1/UA = r_s (ṁ_s0 / ṁ_s)^n + r_p (ṁ_p0 / ṁ_p)^n + r_w + R_f(t)
```

Design split (estimate, stated as such): secondary 55% (PG25 is more viscous),
primary 40%, wall 5%, at `UA_0` and the design flows. `R_f` is a fouling
resistance, zero by default, raised by a new scenario event.

### 3. Calibration

Calibrate `UA_0` so the rated point (220 kW, 340 L/min, ΔT_fac 6 K) gives a
3 K approach, the middle of the 2 to 5 K range CLAUDE.md records. Solving the
equations above numerically (bisection on `UA_0`):

| Design approach | UA_0 |
|---|---|
| 2 K | 61.4 kW/K |
| 3 K (proposed) | 47.2 kW/K |
| 5 K | 32.7 kW/K |

Hand check at 3 K: `C_s` 22.39, `C_p` 36.67, `C_r` 0.611, NTU 2.11,
ε 0.766; `T_s,ret − T_p,sup` = 220 / (0.766 × 22.39) = 12.8 K; secondary rise
9.8 K; approach 3.0 K. The LMTD cross-check agrees: end differences 3.0 and
6.8 K, LMTD 4.64 K, UA = 220 / 4.64 = 47.4 kW/K.

Primary sources for the design point must be looked for (CDU vendor data
sheets publishing approach at rated load); if none is found, the constant stays
`estimated=True` with the range as its source, like `r_chip_k_per_kw` today.

### 4. Cold-plate resistance depends on flow

Today `r_chip` is constant, so losing a pump hurts only through the
exchanger. Split it into conduction (die, TIM, base) and convection, with the
convective part following the flow through each bank's plates:

```
r_chip(flow) = r_0 [ f_cond + (1 − f_cond) (flow_0 / flow)^0.8 ]
```

`f_cond` = 0.6 (estimate; cold-plate literature puts most of the package
resistance in the TIM and base), `r_0` = 0.5 K/kW as today.

### 5. Dynamics

Replace the free `tau_loop_s` with one derived from inventory:
`τ = (m_loop cp_pg + m_hx c_steel) / C_s`. With an estimated 200 L loop and a
40 kg exchanger plate pack this is about 36 s at nominal flow and longer at
low flow, which is physically right (a starved loop responds slowly).

### 6. What the numbers become

Chip rise above facility water, `a + ΔT_s/2 + q_bank r_chip`, at 220 kW
(computed with the design above; "trip at" is the facility temperature that
puts the chip at 87 °C):

| Case | Old approach | Old rise | Old trip at | New approach | New rise | New trip at |
|---|---|---|---|---|---|---|
| Rated, two pumps | 31.4 K | 56.3 K | 30.7 °C | 3.0 K | 27.9 K | 59.1 °C |
| One pump left (210 L/min) | 42.0 K | 69.9 K | 17.1 °C | 2.0 K | 33.8 K | 53.2 °C |
| Facility flow capped at 40% | 31.4 K | 56.3 K | 30.7 °C | 9.1 K | 34.0 K | 53.0 °C |
| Facility flow capped at 30% | 31.4 K | 56.3 K | 30.7 °C | 13.2 K | 38.1 K | 48.9 °C |
| Half load, 110 kW | 15.7 K | 28.2 K | 58.8 °C | 3.4 K | 15.9 K | 71.1 °C |

Two findings fall out and must be handled, not hidden:

- **Losing a pump lowers the approach** (ε rises as the secondary becomes the
  much smaller stream); the harm moves to the loop rise and the cold plate.
  Old copy that blames the exchanger for the one-pump lesson becomes false.
- **The approach rises at part load** (4.5 K at 40 kW) because the fixed
  facility-ΔT valve rule throttles facility flow until the primary is the
  smaller stream. Real CDUs control secondary supply temperature to a
  setpoint instead. Decide: keep the ΔT rule and explain it, or switch the
  valve to supply-temperature control (recommended; it is what the dew-point
  mixing logic already approximates).

### 7. Where the lessons move

Within today's 8 to 45 °C facility range nothing trips at rated load, so the
coordinated-versus-cascade lesson needs a new home. Candidates, each a scenario
event the engine already supports or a small new one:

1. **Facility starvation**: a `set-facility-flow-cap` event (the 30% row
   above). Plausible (a shared facility loop, a stuck valve) and the
   exchanger is the right place to show it.
2. **Warm water beyond W45**: widen `facility_supply_c` to 50 °C (ASHRAE's W+
   class is "above 45 °C") with the upper part shaded as W+ in the UI. The
   rated trip sits near 59 °C, the one-pump trip near 53 °C.
3. **Fouling**: a `set-fouling` event raising `R_f` over simulated months.
4. **Cold plate at the top of its published range** (31 K/kW of chip),
   which adds about 11 K of rise.

Recommendation: 1 plus 2 as the main lesson (a warm day and a starved branch
together), 3 as a lab. Which one becomes the default preset is John's call;
the spec's job is to show the numbers for each.

The dew-point floor becomes more important, not less: with a 3 K approach a
17 °C facility supply puts the secondary near 20 °C, inside reach of a humid
room's dew point, so the mixing-valve guard engages in ordinary operation.

### 8. Data model changes

- `constants.py`: replace `hx_ua_kw_per_k` with `hx_ua0_kw_per_k` (47.2),
  `hx_film_exponent` (0.65), `hx_resistance_split` (0.55/0.40/0.05),
  `fac_flow_max_kw_per_k` (36.7), `r_chip_conduction_fraction` (0.6),
  `loop_volume_l` (200), `hx_metal_kg` (40). Every new constant carries a
  source or `estimated=True` with its range.
- `models.py` `SimState`: add `hx_effectiveness`, `hx_ntu`, `ua_kw_per_k`,
  `fac_dt_c`, `fac_valve_saturated`. Keep `approach_c`.
- `Scenario` events: `set-facility-flow-cap`, `set-fouling`.

### 9. Algorithm per tick

```
C_s ← ṁ_s cp_pg
C_p ← min(Q / ΔT_fac_design, C_p,max)       (valve saturates → ΔT_fac = Q / C_p)
UA  ← 1 / (r_s (ṁ_s0/ṁ_s)^n + r_p (ṁ_p0/ṁ_p)^n + r_w + R_f)
ε   ← counterflow(UA / C_min, C_min / C_max)
a   ← Q (1/(ε C_min) − 1/C_s)
T_s,sup,ss ← max(T_p,sup + a, floor)
T_s,sup    ← lag(T_s,sup,ss, τ(ṁ_s))
chip_ss    ← T_s,sup + Q/(2 C_s) + q_bank r_chip(flow)
```

Edge cases: zero secondary flow keeps the existing runaway rule; zero load
returns supply to facility temperature; `C_r` within 1e-6 of 1 uses the
balanced-flow limit.

## Implementation steps

1. Write the derivation up as `PhysicsCDU/spec_entu.md` with the tables above
   and the lesson options; get John's choice of default lesson before coding.
2. Search for a published CDU approach at rated load; settle `UA_0`'s source.
3. Implement `hx.py` (pure functions: `effectiveness`, `ua`, `approach`) with
   unit tests against closed forms: C_r → 0 gives ε = 1 − e^(−NTU); C_r = 1
   gives NTU/(1+NTU); ε is monotone in NTU; the LMTD identity holds to 0.1%.
4. Wire it into `engine.py`; keep the heat-balance identity test exact.
5. New invariant tests: approach rises with Q at fixed flows; approach falls
   with facility flow; chip rise falls with secondary flow; 2 ≤ approach ≤ 5 K
   at the rated point; fouling never lowers the approach.
6. Re-derive and re-pin every number in `labs.py`, `presets.py`, `anatomy.py`
   and `Learn/` that quotes the old approach; rewrite `EQ_APPROACH`.
7. Update the three reading levels of the approach copy.
8. Root `pytest`, the frontend build, and the PhysicsCDU smoke route.

## Acceptance criteria

- At the rated point the approach is 3.0 ± 0.1 K and UA matches the LMTD
  cross-check within 1%.
- Heat balance (IT heat = secondary ṁ cp ΔT = primary ṁ cp ΔT) still holds
  exactly on every tick, including with the facility valve saturated.
- Every lab's pinned number is recomputed and passes; no lab quotes a figure
  derived from the old UA.
- The default preset still teaches a coordinated-versus-cascade difference,
  in a scenario the new physics supports.
- Copy no longer says the exchanger is the bottleneck in the one-pump case.

## Effort estimate

XL, deep reasoning (~400k to 700k tokens). The exchanger code is perhaps 150
lines. The cost is in the reasoning around it: deriving and checking the
closed form against LMTD, justifying the resistance split and exponents,
noticing and deciding the part-load and one-pump reversals, choosing where the
lessons move, and recomputing every pinned lab number and copy line across
PhysicsCDU and the course, each of which must be traced back to the equation
that produces it.

## Risks

- Most current labs change their answers; the course (`Learn/`) quotes some.
  Ship labs and copy in the same change or the course tests fail.
- The resistance split, film exponent and loop volume are estimates; tests
  should sweep approach 2 to 5 K and exponent 0.5 to 0.8 and assert the
  lessons' ordering, not exact values.
- `compose/` couples PhysicsCDU to other twins (`compose/executors.py`,
  `loader.py`, `presets.py`, `loop.py`, `tests/test_c2.py` all name it).
  Widening the facility range to 50 °C and changing what `approach_c` means
  can move those couplings; run `compose/tests` and re-pin them in the same
  change.
- `PhysicsCDU/frontend/src/` is in the in-flight Visual set's no-touch zone;
  the backend and labs can go first.

## Status history

- 2026-12-04: Proposed.
- 2026-12-04 20:00 ET check: still Proposed. The Visual set landed on `add-ai-factory-twins` (`aef1dbd`, merged at `41255e5`) without building this item, so any wait on it is lifted.
- 2026-12-06 00:00 ET check: **Implemented** in John's `8a5be8a` on `add-ai-factory-twins` ("Implement the DCI catalog (DCI-001 to DCI-055)"). Code confirmed at `PhysicsCDU/backend/app/hx.py`, `MODEL.md`. The commit's record (`duet_claw_improvements/IMPLEMENTATION_2026-12-05.md`) says: Built; default traces changed. Differs from this spec or still missing: No 50 C range. The warm-water lesson is now 40 C plus a starved facility branch. Lab 2 renamed.
