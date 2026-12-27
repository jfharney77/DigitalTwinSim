# DCI-383 How warm DellPowerEdgeXE9685L's coolant can be: a thermal chain from supply water to GPU die with the leakage feedback closed, so full clocks hold up to about 47 °C supply, a model without leakage reads the die 4.3 K cool at 45 °C, the loop amplifies any extra watt by 1.5 times near the 88 °C limit, a cold plate fouled to twice its convection resistance cuts the limit to about 33 °C, and the clock then falls to 0.96 at 50 °C and 0.81 at 60 °C (estimates, Deep reasoning)

- **Category:** Intelligence (**Deep reasoning**)
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** XL, **Deep reasoning** (~400k to 700k tokens)
- **Added:** 2026-12-17

## Summary

The XE9685L twin keeps a careful heat ledger (watts by region routed to
liquid or air, Dell's 70 % capture reproduced) and a coolant rise
`Q = ṁ c_p ΔT` at an illustrative 20 L/min. It never asks the question an
operator of a warm-water loop asks first: **how warm may the supply be
before the GPUs slow down?** The answer is not a single subtraction,
because a GPU's leakage power grows with its own temperature, so the
die temperature is the fixed point of a loop, and that loop can lose its
fixed point altogether (thermal runaway) if the cold plate fouls.

This item builds that model: a series thermal chain per GPU, the
exponential leakage law closed around it, a clock governor that holds
the die at its limit by giving up frequency, and the two plant
questions it answers (the highest supply temperature for full clocks,
and what fouling or plates in series do to it). It is the repo's first
item on supply-water temperature for a GPU server; DCI-108 and DCI-240
model what happens when flow or chillers stop, DCI-204 the M9825's
CPU-only margins, and DCI-209 the XE9685L's liquid share at idle.

## The model

### 1. Chain from water to die

For one GPU with cold-plate flow `V̇` (L/min), coolant density `ρ` and
heat capacity `c_p`, the plate's mean fluid temperature sits half the
plate's rise above the inlet, so

    T_j = T_s + P · R_eff,   R_eff = R_jc + R_conv + 1 / (2 ṁ c_p),
    ṁ c_p = V̇/60 · ρ · c_p.

`R_jc` lumps die, lid or direct-die interface and plate base;
`R_conv` is the plate's fin-to-fluid convection resistance (the term
fouling grows).

### 2. Leakage closes the loop

Power splits into switching and leakage:

    P(T_j, f) = P_d0 · f^α + L(T_j),   L(T) = L_ref · e^{k (T − T_ref)},

with `f` the clock as a fraction of full, `α` the dynamic exponent along
the voltage-frequency curve (`P_d ∝ f V²`, `V` roughly linear in `f`
over the governor's range, so `α` about 2.5 to 3), and `k` the leakage
slope (`ln 2 / 20 K` means leakage doubles every 20 K).

The die temperature is the fixed point of

    g(T) = T_s + R_eff · (P_d0 f^α + L(T)) − T = 0.

**Lemma 1 (existence and the runaway threshold).** `g` is strictly
convex in `T` (its leakage term is exponential), and `g → +∞` as
`T → +∞`. It has a root if and only if its minimum is at most zero. The
minimum is where `R_eff · k · L(T*) = 1`, that is

    L* = 1 / (R_eff k),   T* = T_ref + ln(L* / L_ref) / k,

so a fixed point exists iff `T_s ≤ T_s,run(f) = T* − R_eff (P_d0 f^α + L*)`.
Above `T_s,run` no steady temperature exists at that clock: runaway.

**Lemma 2 (stability and the amplification).** Of the two roots, the
lower one is stable, because there the loop gain
`G = R_eff · k · L(T_j) < 1`, and an extra watt of heat raises the die by
`R_eff / (1 − G)` instead of `R_eff`: the leakage multiplies every heat
step by `1 / (1 − G)`.

**Lemma 3 (the governor wins first).** If the die limit `T_max < T*`,
any steady state at `T_max` is the stable root, and a governor that
lowers `f` until `T_j = T_max` always finds one while
`T_s < T_max − R_eff · L(T_max)` (the leakage alone at the limit). So
with a working governor, runaway shows up as lost clock, not lost
hardware; the threshold still matters because it marks where a
governor that reacts slower than the loop, or a stuck one, cannot
recover.

### 3. Governor

`f*(T_s) = max { f ∈ [f_min, 1] : T_j(T_s, f) ≤ T_max }`, monotone in
`T_s`, found by bisection on `f` with the fixed point solved inside
(Section "Algorithm").

## Constants (all estimates; the twin's own figures where noted)

- `P` at full clock and `T_ref` = 65 °C: **1,000 W** (Dell's technical
  guide per HGX B200 GPU, `GPU_FULL_WATTS`), split `P_d0` 880 W and
  `L_ref` 120 W (12 % leakage at 65 °C, an estimate).
- `k` = ln 2 / 20 K = 0.0347 /K; `α` = 2.6.
- `R_jc` = 0.020 K/W, `R_conv` = 0.012 K/W (clean), estimates.
- Plate flow 2.0 L/min per GPU: 16 of the twin's 20 L/min (`FLOW_LPM`)
  across the eight GPU plates in parallel, the rest to the two CPU
  plates (the split is an estimate; Dell publishes neither).
- Coolant 1.02 kg/L, 3.80 kJ/(kg·K) (PG25 class; the engine reads these
  from `twinkit.fluids` once DCI-125 commits it).
- `T_max` = 88 °C (estimate; NVIDIA publishes no B200 throttle point in
  the sources the twin opened). So `R_eff` = 0.0359 K/W.

## Results (scratch prototype, `/tmp/proto/tj.py`, every constant an estimate)

Clean plate, parallel plates, full clock unless throttled:

| Supply | Die, leakage closed | GPU watts | Clock | Die, leakage ignored |
|---|---|---|---|---|
| 25 °C | 60.2 °C | 982 | 1.00 | |
| 30 °C | 66.0 °C | 1,004 | 1.00 | 65.9 °C |
| 40 °C | 78.4 °C | 1,071 | 1.00 | 75.9 °C |
| 45 °C | 85.2 °C | 1,122 | 1.00 | 80.9 °C |
| 50 °C | 88.0 °C | 1,059 | **0.961** | |
| 55 °C | 88.0 °C | 920 | 0.892 | |
| 60 °C | 88.0 °C | 781 | 0.813 | |
| 65 °C | 88.0 °C | 641 | 0.720 | |

- Full clocks hold up to **46.9 °C** supply. A leakage-blind model
  (1,000 W constant) under-reads the die by 2.5 K at 40 °C and **4.3 K
  at 45 °C**, and would put the limit near 52.1 °C instead.
- Loop gain `G` at the die: 0.149 at 65 °C (each extra watt counts 1.18
  times), 0.300 at 85 °C (1.43 times), **0.331 at 88 °C (1.49 times)**.

Fouling (convection resistance multiplied, `R_jc` unchanged):

| Plate | R_eff | L* | T* | Runaway supply (full clock) | Full-clock limit |
|---|---|---|---|---|---|
| clean | 0.0359 | 804 W | 119.9 °C | 59.5 °C | **46.9 °C** |
| ×1.5 | 0.0419 | 689 W | 115.4 °C | 49.7 °C | 40.0 °C |
| ×2 | 0.0479 | 603 W | 111.6 °C | 40.6 °C | **33.1 °C** |
| ×3 | 0.0599 | 482 W | 105.1 °C | 23.6 °C | 19.4 °C |

At ×2 fouling a 35 °C supply already costs clock (0.983) and 40 °C
costs 0.934.

Plates in series (two GPUs on one path, the second fed by the first's
outlet, an option to check against Dell's manifold drawing): at 30 °C
supply the second GPU's inlet is 37.8 °C and it still runs full clock;
at 40 °C its inlet is 48.3 °C and it throttles to 0.983, so a series
layout gives up about 8 K of supply headroom.

## Data model

```python
@dataclass(frozen=True)
class ThermalChain:
    r_jc_k_per_w: float
    r_conv_k_per_w: float
    flow_lpm: float          # per plate
    rho_kg_per_l: float
    cp_j_per_kg_k: float

@dataclass(frozen=True)
class GpuPower:
    p_full_w: float          # 1,000 (Dell)
    leak_ref_w: float        # at t_ref_c
    t_ref_c: float
    k_per_k: float
    alpha: float
    t_max_c: float

class OperatingPoint(CamelModel):
    supply_c: float
    clock: float             # 0..1
    die_c: float
    gpu_watts: float
    leakage_watts: float
    loop_gain: float
    runaway_supply_c: float
    full_clock_limit_c: float
```

## Algorithm

1. `fixed_point(Ts, f)`: Newton on `g(T)` from `T0 = Ts + R_eff · P(Ts, f)`
   with a bracket `[Ts, T*]`; return None when Lemma 1 says no root.
   Fall back to bisection inside the bracket if a Newton step leaves it.
2. `runaway_supply(f)`: the closed form of Lemma 1.
3. `governed(Ts)`: if `fixed_point(Ts, 1) ≤ T_max` return clock 1;
   else bisection on `f` over `[f_min, 1]` (60 iterations) for
   `T_j(Ts, f) = T_max`; the root exists by Lemma 3.
4. `full_clock_limit()`: bisection on `Ts` for `T_j(Ts, 1) = T_max`.
5. `series(Ts, n)`: march plates, each inlet the previous outlet
   `T_in + P / (ṁ c_p)`, governed per plate.

All closed forms are checked against a forward-Euler integration of
`C dT/dt = P(T) − (T − T_s)/R_eff` (die heat capacity an estimate) that
settles to the same point, and diverges past `T_s,run`.

## Current state (`add-ai-factory-twins` at `5f368ec`)

- `DellPowerEdgeXE9685L/backend/app/engine.py`: `GPU_FULL_WATTS` 1000,
  `FLOW_LPM` 20 (illustrative), `COOLANT_*` from `twinkit.fluids`
  (missing; DCI-125), `heat_ledger`, coolant rise; no temperatures of
  any part, no supply-temperature input, no clock.
- `frontend/src/components/ChassisView.tsx`, `PowerOnCounters.tsx`; no
  thermal panel.
- Related items named above; none computes die temperature from supply
  water or closes the leakage loop.

## Proposed design

- `DellPowerEdgeXE9685L/docs/spec_supply_temperature.md`: the three
  lemmas with proofs, the constants table with each source or
  "estimate", and the result tables.
- `tools/xe9685l_supply_tables.py`: an independent script (no import of
  the app) that reproduces every table; its output is committed.
- `backend/app/supply.py` (pure): the data model and algorithm above.
- `GET /api/supply?supply_c=&foul=&layout=` returning an
  `OperatingPoint` and the clock-versus-supply curve; the power-on trace
  stays byte-identical.
- A "Supply water" panel: the clock curve from 20 to 65 °C, the
  full-clock limit and the runaway line, a fouling slider, and the
  parallel / series toggle, every number labelled as an estimate.

## Implementation steps

1. Look for NVIDIA's B200 thermal and throttle documentation and Dell's
   XE9685L manifold and supply-temperature guidance (ASHRAE W-class);
   replace any estimate a source gives, and record each source.
2. Write the spec document and the independent table script; pin its
   output.
3. Write `supply.py` with tests pinning 46.9 °C, 59.5 °C, 33.1 /
   40.6 °C at ×2 fouling, clocks 0.961 / 0.892 / 0.813 / 0.720, gain
   0.331 at 88 °C, and the 4.3 K leakage-blind error, at the stated
   constants.
4. Property tests: clock non-increasing in supply and in fouling; die
   never above `T_max` when governed; `fixed_point` returns None exactly
   above the Lemma 1 threshold.
5. Endpoint and panel.

## Acceptance criteria

- The independent script and `supply.py` agree on every table cell to
  0.1 K / 0.001 clock.
- The forward-Euler check settles within 0.05 K of the fixed point below
  the threshold and diverges above it.
- Every constant on the panel is marked Dell, NVIDIA or estimate.

## Effort estimate

XL with **Deep reasoning**: the existence and stability proofs, a
fixed-point solver that must be correct near the tangency, a second
independent implementation, and a source hunt for throttle points and
leakage shares that will change the numbers. Roughly 400k to 700k
tokens of design and verification passes on top of 2 to 3 days of
writing.

## Risks

- Leakage share and slope dominate the answer; NVIDIA publishes neither.
  The panel shows the result's sensitivity to `L_ref` and `k`, not one
  limit.
- Real governors also cap power and use per-die sensors with offsets;
  the model's single `T_max` is a mental model.
- Whether XE9685L plates are in parallel or series is not in the
  sources opened; the toggle exists for that reason.

## Status history

- 2026-12-17: Proposed (catalog run, 00:00 ET slot, started from the
  channel). GPU watts and flow from `engine.py` on `5f368ec`; every
  other constant an estimate; tables from a scratch prototype.
- 2026-12-27: Approved by John ("Yes, update the catalog", 11:29 UTC, in answer
  to a question about approving DCI-351 to DCI-406).
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
