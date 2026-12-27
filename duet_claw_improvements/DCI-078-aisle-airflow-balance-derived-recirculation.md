# DCI-078 Where recirculation comes from: a contained-aisle airflow balance that derives each server's inlet, and why faster fans make it worse

- **Category:** Intelligence (**Deep reasoning**)
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** XL, **Deep reasoning** (~400k to 700k tokens)
- **Added:** 2026-12-06

## Summary

`DellPowerEdgeR760Thermal` lets the reader set `recirculation_pct`, a free
dial from 0 to 100 that mixes the last exhaust back into the inlet. Nothing
says where that percentage comes from, so the twin cannot teach the
data-hall lesson behind it: recirculation is what happens when the cooling
units supply less air than the servers pull, and the servers' own fans
decide how much they pull. This item replaces the dial (behind a mode
switch) with a pressure-and-flow balance of a contained cold aisle:
cooling-unit supply, server fan curves and containment leakage as orifices,
solved for the aisle pressure. Recirculation, inlet temperature and fan
power fall out of it.

Two results carry the lesson, both derived below:

1. When the aisle is starved, the servers' inlet rise is
   `ΔT_in = (P / ρc_p) · (1/Q_c − 1/Q_s)`, and their exhaust is
   `T_s + P/(ρc_p Q_c)` whatever the servers' own flow. Speeding the fans
   up raises `Q_s`, which raises the inlet and buys nothing at the cooling
   unit.
2. Server fans that speed up when their inlet warms form a positive
   feedback loop with the aisle. The loop always has a least operating
   point (Tarski), the engine finds it by monotone iteration, and it can
   cost 2.7 times the fan power for a 22 % shortfall in supply air.

## Motivation

The R760 thermal twin already teaches the server: components, fans,
throttling, the air heat field (DCI-010). Its weakest input is the room.
A free recirculation percentage invites the wrong mental model ("some air
leaks back"), when the real one is a budget: supply air must match server
air, the mismatch has to go somewhere, and containment only decides
whether that somewhere is a leak out (bypass, wasted cooling) or a leak in
(recirculation, hot inlets). Deriving the percentage also gives the twin a
lesson no other twin has: a control loop that is correct for one server
makes a starved row worse.

## Current state

On `add-ai-factory-twins` at `8a5be8a`:

- `DellPowerEdgeR760Thermal/backend/app/models.py`: `Environment` has
  `inlet_c` (15 to 45), `altitude_m`, `recirculation_pct` (0 to 100) and
  `blocked_intake_pct`; events include `set-recirculation`.
- `DellPowerEdgeR760Thermal/backend/app/engine.py`: each tick,
  `inlet_eff = env.inlet_c + recirculation_pct/100 × (exhaust_prev −
  env.inlet_c)`; the fan controller and component temperatures then run on
  `inlet_eff`; `airflow_cfm` is reported in the state.
- `DellPowerEdgeR760Thermal/MODEL.md`: "It is not CFD: no pressure field,
  no recirculation inside the chassis".
- No module anywhere on either branch models aisle pressure, cooling-unit
  supply flow, containment leakage or bypass air (searched for
  "bypass air", "CRAH", "containment", "recirculation" on 2026-12-06; the
  only recirculation model is the dial above). `DellIR7000` and the
  liquid twins treat the room as out of scope.

## Proposed design

### 1. Geometry and unknowns

One contained cold aisle serving `n_rack` racks of identical servers,
modelled as lumped flows (all in m³/s, air density ρ, specific heat c_p):

- `Q_c`: supply air the cooling units push into the aisle (input, or a
  setpoint the reader moves).
- `Q_s`: air the servers pull through themselves (unknown).
- `Q_l`: net leakage through the containment's gaps, positive outward
  (bypass) and negative inward (recirculation) (unknown).
- `p`: aisle static pressure relative to the hot side (unknown, Pa).

Mass balance: `Q_c = Q_s + Q_l`.

### 2. The three flow laws

**Server fans against the aisle.** Aggregate the row's fans into one fan
at normalised speed ω (1 = the speed that moves the design flow at
`p = 0`). The fan law gives shut-off pressure `a ω²`; the server's internal
resistance plus the fan's own droop is `b Q²`. A positive aisle pressure
pushes air through the servers, so

    a ω² + p = b Q_s²   ⇒   Q_s(p, ω) = √((a ω² + p) / b),   for a ω² + p ≥ 0.

Calibrate `b = a / Q_nom²`, where `Q_nom = P / (ρ c_p ΔT_nom)` is the design
flow at the server's design rise.

**Leakage as an orifice.** The containment's gaps (door seals, blanking
panels missing, cable cut-outs, the gap over the racks) are one equivalent
orifice of area `A` and discharge coefficient `C_d ≈ 0.61`:

    Q_l(p) = sign(p) · C_d A √(2|p| / ρ).

**Supply.** `Q_c` is given. (A later step can put the cooling units on
their own fan curve against the raised floor; v1 keeps them as a flow
source, which is how a cooling unit under supply-pressure control behaves.)

### 3. Solving for the aisle pressure

Define `f(p) = Q_s(p, ω) + Q_l(p) − Q_c`. Both terms are strictly
increasing in `p`, so `f` is strictly increasing on its domain
`p ≥ −a ω²`, `f(−a ω²) = Q_l(−a ω²) − Q_c < 0` (the servers stall and air
pours in) and `f → +∞` as `p → ∞`. So there is exactly one root, found by
bisection on `[−a ω², p_max]` to 1e-9 Pa. This uniqueness argument goes in
`MODEL.md` with the proof.

### 4. Inlet and exhaust temperatures

Let `P` be the row's heat (W), `T_s` the supply temperature.

- If `p ≥ 0`: no hot air enters; the inlet is `T_s`; `Q_l` is bypass air
  that returns cold to the cooling units, lowering their return
  temperature (and their efficiency).
- If `p < 0`: `Q_r = −Q_l` of exhaust enters. The servers' intake is
  `Q_c` at `T_s` plus `Q_r` at the exhaust temperature `T_out`, so with
  `r = Q_r / Q_s` and `T_out = T_in + P/(ρ c_p Q_s)`:

      T_in = (1 − r) T_s + r T_out
      ⇒ T_in − T_s = r/(1 − r) · P/(ρ c_p Q_s).

  Mass balance gives `1 − r = Q_c / Q_s`, so

      ΔT_in = T_in − T_s = (P / ρ c_p) · (1/Q_c − 1/Q_s),
      T_out = T_s + P / (ρ c_p Q_c).

  Energy check: the cooling units take back `Q_c` at `T_out` and remove
  `ρ c_p Q_c (T_out − T_s) = P`. The exhaust temperature depends only on
  the supply flow; the server flow only moves heat around the loop.

This is the recirculation fraction the R760 twin's dial stands for:
`recirculation_pct = 100 · r`.

### 5. The fan loop

Server firmware raises fan speed as inlet temperature rises. Model it as a
nondecreasing, bounded map `ω = c(T_in)` (in the R760 twin, the existing
fan controller's steady response; for the row model, an estimated ramp
`c(T) = clamp(1 + K · max(0, T − 25 °C), ω_min, ω_max)`).

The operating points are the fixed points of `Φ(ω) = c(T_in(ω))`.

**Monotonicity.** At the root of section 3, `∂f/∂p > 0` and `∂f/∂ω > 0`,
so `dp/dω < 0`. Then `Q_s = Q_c − Q_l(p)` is nondecreasing in ω (since
`Q_l` is increasing in `p` and `p` falls). For `p < 0`, `ΔT_in` is
increasing in `Q_s`; for `p ≥ 0` it is 0. So `T_in(ω)` is nondecreasing,
and `Φ` is a nondecreasing map of the lattice `[ω_min, ω_max]` into itself.

**Existence and the least operating point.** By Tarski's fixed-point
theorem `Φ` has a least and a greatest fixed point. Starting from
`ω₀ = ω_min`, the sequence `ω_{k+1} = Φ(ω_k)` is nondecreasing and bounded,
and since `Φ` is continuous it converges to the least fixed point. The
engine uses this iteration (stop at |Δω| < 1e-6, cap 200 iterations) and
then scans `[ω_min, ω_max]` on a 0.0005 grid for sign changes of
`Φ(ω) − ω` to count fixed points. When there are more than one, the state
carries `aisle_bistable = true`, and the dynamic trace lands on whichever
one the controller reaches: a short fan burst can latch a row onto the
upper point. (Whether real rows show this depends on the controller's gain;
the twin reports it, it does not assume it.)

**Why the loop hurts.** In the starved case `dΔT_in/dQ_s = P/(ρ c_p Q_s²)`
is positive: every extra cubic metre the fans pull is exhaust. Fan power
goes with ω³ (fan laws), so the row pays the cube of the speed to breathe
its own exhaust. The bound `T_in ≤ T_s + P/(ρ c_p Q_c)` (as `Q_s → ∞`) keeps
the loop from running away in temperature; it runs away in watts instead,
until `ω_max`.

### 6. Worked table (computed while writing this spec)

A short script solved sections 3 to 5 with illustrative constants, all to
be labelled estimates in the twin: a row of 100 kW, `T_s` = 22 °C,
ρ = 1.18 kg/m³, c_p = 1006 J/(kg·K), design rise 15 K (so
`Q_nom` = 5.616 m³/s), `a` = 100 Pa (so `b` = 3.171 Pa·s²/m⁶),
`C_d` = 0.61, controller `K` = 0.08 per K above 25 °C, ω in [0.6, 1.8].

| Leak area A | Supply Q_c (m³/s) | ω | p (Pa) | Q_s | Q_l | r | T_in (°C) | fan power vs ω = 1 |
|---|---|---|---|---|---|---|---|---|
| 0.25 m² | 6.0 | 1.000 | +2.50 | 5.69 | +0.31 | 0 % | 22.0 | 1.00 |
| 0.25 m² | 5.2 | 1.000 | −2.85 | 5.54 | −0.34 | 6.1 % | 23.0 | 1.00 |
| 0.25 m² | 4.4 | 1.000 | −15.16 | 5.17 | −0.77 | 14.9 % | 24.9 | 1.00 |
| 0.5 m² | 4.8 | 1.000 | −3.31 | 5.52 | −0.72 | 13.1 % | 24.3 | 1.00 |
| 0.5 m² | 4.4 | 1.227 | −23.53 | 6.33 | −1.93 | 30.4 % | 27.8 | 1.85 |
| 1.0 m² | 4.8 | 1.000 | −0.99 | 5.59 | −0.79 | 14.1 % | 24.5 | 1.00 |
| 1.0 m² | 4.4 | 1.395 | −15.44 | 7.52 | −3.12 | 41.5 % | 29.9 | 2.72 |

Each case had exactly one fixed point on the grid. Readings:

- A tight aisle (0.25 m²) turns a 22 % supply shortfall into 15 %
  recirculation and a 2.9 K warmer inlet, below the fan threshold, so the
  fans stay put.
- A leaky aisle (1.0 m²) with the same shortfall crosses the threshold:
  at ω = 1 it would sit at 20.8 % recirculation and 26.0 °C, and the fans'
  response doubles that, to 41.5 % recirculation, inlet 29.9 °C, 2.72 times the fan power.
- Check of the closed form on the last row:
  84.24 K·m³/s × (1/4.4 − 1/7.52) = 7.94 K, so `T_in` = 29.9 °C. ✓
- With 7 % oversupply (Q_c = 6.0) the aisle is pressurised and the 0.31
  m³/s that leaks is bypass: cooling paid for and not used.

### 7. Data model

New pure module `twinkit/aisle.py`:

```python
@dataclass(frozen=True)
class AisleParams:
    heat_w: float            # P, row heat
    supply_c: float          # T_s
    supply_m3s: float        # Q_c
    leak_area_m2: float      # A
    design_rise_k: float     # sets Q_nom
    shutoff_pa: float        # a
    discharge_coeff: float = 0.61
    rho: float = 1.18
    cp: float = 1006.0

@dataclass(frozen=True)
class AislePoint:
    omega: float
    pressure_pa: float
    server_m3s: float
    leak_m3s: float          # + bypass, − recirculation
    recirc_frac: float       # r
    inlet_c: float
    exhaust_c: float
    fan_power_rel: float     # ω³

def solve_pressure(p: AisleParams, omega: float) -> float: ...
def point(p: AisleParams, omega: float) -> AislePoint: ...
def operating_points(p: AisleParams, ctrl: Callable[[float], float],
                     omega_min: float, omega_max: float) -> list[AislePoint]: ...
def least_operating_point(...) -> AislePoint: ...
```

R760 thermal twin, behind `Environment.recirculation_mode: "fixed" |
"aisle"` (default `"fixed"`, so goldens do not move):

- new `Environment` fields: `row_servers`, `supply_ratio` (Q_c / Q_nom,
  0.6 to 1.3), `leak_area_m2`;
- in `"aisle"` mode the R760 is a representative server: the row's heat is
  `row_servers × server watts`, the row's ω is the R760's own fan speed,
  and each tick `inlet_eff` comes from `point()` at that ω instead of the
  dial;
- new `SimState` fields: `aisle_pressure_pa`, `recirc_pct`,
  `bypass_m3s`, `aisle_bistable`.

### 8. What it does not model

Vertical stratification (top-of-rack servers recirculate more), uneven
racks, cooling-unit fan curves, raised-floor tile distribution, open-aisle
(no containment) mixing, and hot-aisle containment. Each is a named
follow-up in `MODEL.md`, not a silent omission.

## Implementation steps

1. Write `DellPowerEdgeR760Thermal/spec_aisle.md`: sections 1 to 6 with
   the uniqueness and monotonicity proofs written out, and the table
   re-computed by an independent script (not the one that wrote this spec).
2. Find and cite sources for the estimates: fan shut-off pressure and
   server impedance for a 2U server (an ASHRAE TC 9.9 or vendor airflow
   publication), orifice coefficient, a typical containment leakage area
   or leakage fraction from a published containment study. Mark anything
   not found as an estimate in `constants.py`.
3. Implement `twinkit/aisle.py` with tests: unique root (property test over
   random parameters); energy closes (`ρ c_p Q_c (T_out − T_s) = P` when
   `p < 0`); `T_in` nondecreasing in ω; the closed form matches the mixing
   computation; the table above pinned.
4. Wire `recirculation_mode = "aisle"` into the R760 engine; check that
   `"fixed"` reproduces today's golden digest exactly.
5. Add a guided scenario `starved-aisle` (supply ratio steps 1.07 → 0.78
   with a leaky aisle) and a lab ("hold inlet under 27 °C with the least
   fan power: tighten the aisle or add supply").
6. Units check (DCI-030) for the new fields; add the estimates to DCI-050's
   sensitivity sweep.

## Acceptance criteria

- `solve_pressure` returns the unique root for every random parameter set
  in the property test (10,000 cases), with residual below 1e-9 m³/s.
- In the starved branch, `T_out = T_s + P/(ρ c_p Q_c)` to 1e-9 K for any ω.
- The seven table rows reproduce to the printed precision.
- `least_operating_point` equals the first fixed point the grid scan finds,
  for every row.
- R760 in `"fixed"` mode is byte-identical to the current golden trace; in
  `"aisle"` mode with `supply_ratio ≥ 1`, `recirc_pct` is 0 on every tick.

## Effort estimate with reasoning

**XL, deep reasoning (~400k to 700k tokens).** The code is small; the work
is in getting the physics right and proving it: the sign conventions of a
two-way leak, the uniqueness and monotone-iteration arguments, coupling a
row-level lumped model to a per-server dynamic trace without double-counting
the fan controller, sourcing every constant, and re-deriving the table
independently. Several careful derivation and verification passes are
needed, which is where the tokens go.

## Risks

- A lumped single-pressure aisle is a mental model, not CFD; the twin must
  say so beside every recirculation figure.
- Fan-curve aggregation (one quadratic for a row of different servers) is
  a strong simplification; it is fine for the lesson and wrong for sizing.
- If the cited sources put real containment leakage far from the table's
  range, the lesson's numbers change; the derivation does not.
- Bistability is reported, not assumed; if it never appears for realistic
  gains, the scenario text must not imply it does.

## Status history

- 2026-12-06: Proposed. `DellPowerEdgeR760Thermal`'s `models.py`,
  `engine.py` and `MODEL.md` read on `add-ai-factory-twins` at `8a5be8a`;
  the table computed with a short script while writing the spec, from the
  illustrative constants listed in section 6.
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing twinkit/aisle.py and frontend/src/aisle.ts. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
