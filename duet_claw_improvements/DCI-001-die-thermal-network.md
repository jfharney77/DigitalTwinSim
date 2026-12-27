# DCI-001 Die thermal network with leakage and throttling

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented
- **Effort:** XL, deep reasoning (about 400k to 800k tokens of design, derivation and verification)
- **Added:** 2026-12-04

## Summary

Give the GPU twin a temperature. Feed the per-state watts the engine already
computes into a small lumped thermal network (die, package, heatsink, air),
let leakage power rise with temperature, and let the die throttle its clock when
it crosses a limit. The lesson: a chip's speed is set by how fast it can shed
heat, and hot silicon wastes watts on leakage that do no work.

## Motivation

spec_25 taught that a stalled die still burns watts. It stops short of what those
watts do. Real accelerators spend most of their lives power- or
thermal-limited, and the feedback loop (heat raises leakage, leakage raises
heat, the governor cuts the clock) is the mental model people most often lack.
The R760 thermal twin already teaches airflow at the chassis level; this brings
the same physics down to the die, where the GPU twin's audience is.

## Current state

- `GPU/backend/app/models.py`: `Power` (`idle_w`, `lane_w`, `byte_w`) and
  `state_power_watts(...)` give every `SimState` a `power_watts` value.
- `GPU/backend/app/engine.py`: `simulate()` sets `power_watts` per state;
  `analyze()` sums `energy = Σ power_watts × cycle_cost`.
- `GPU/backend/app/profiles.py`: seven profiles (Generic-128, Generic-512,
  RTX-4060-Laptop, H100-SXM, B300-Blackwell-Ultra, RTX-5090, MI300X) with power
  constants anchored to public TDP figures.
- `DellPowerEdgeR760Thermal/backend/app/engine.py`: a chassis-level heat model
  with fan curves and a `constants.py` discipline (every constant named,
  sourced, labeled an estimate). Reuse that discipline.
- Nothing in `GPU/` models temperature, leakage or clock throttling.
- On `main` the equivalent files are `backend/app/models.py`, `engine.py` and
  `profiles.py`, without the power model.

## Proposed design

1. **Thermal block on the profile.** A `Thermal` model beside `Power`:
   thermal resistances and capacitances for die→package→sink→air
   (`r_jc`, `r_cs`, `r_sa`, `c_die`, `c_sink`), ambient, a throttle limit
   (`t_throttle`) and a clock floor. Defaults chosen so every existing profile
   keeps byte-identical traces when the feature is off.
2. **Leakage.** Split today's `idle_w` into dynamic idle and leakage, with
   leakage `P_leak(T) = P_leak0 · exp(k · (T − T0))`. Pick `k` so leakage
   roughly doubles every 20 to 30 °C, which matches published CMOS behaviour,
   and label it an estimate.
3. **Integration in modeled time.** Each state advances the RC network by its
   `cycle_cost` with an implicit (backward Euler) step so large dwells stay
   stable. Pure arithmetic, no clock, no randomness: the engine's AST purity
   test must keep passing.
4. **Governor.** When `T_die` exceeds `t_throttle`, scale `macs_per_cycle` (and
   hence `cycle_cost` of compute states) by a clock factor, with hysteresis so
   it does not oscillate every state. The trace records `clock_factor`,
   `t_die` and `leak_w` per state.
5. **Workload length.** Real thermal time constants are seconds; a 64×64 matmul
   is microseconds. Add a `repeat` (or `duration`) knob so the same kernel runs
   back to back until the die reaches steady state, and compress thermal time
   with a declared scale factor so the lesson fits in a trace of a few hundred
   states. This scaling is the hardest design call and must be argued in the
   spec's derivation section before any code.
6. **Summary.** `analyze()` gains `peak_t_die`, `throttled_fraction`,
   `leak_energy_joules` and `sustained_vs_burst` (throughput ratio).
7. **Frontend.** A temperature strip under the Gantt view and a die tint that
   warms with `t_die`. Wait for the in-flight Visual set to land before touching
   `GPU/frontend/src/`.

## Implementation steps

1. Write the derivation: RC values per profile from public TDP, die area and
   typical heatsink resistances; leakage share at idle; time-scale argument.
   Have a second pass check every number and its source.
2. Add `Thermal` and `leak` fields to `models.py`, defaults off.
3. Add a pure `thermal_step(state, dt, profile) -> state` function and thread it
   through `simulate()`, `mlp`, `llm` paths only when enabled.
4. Add the governor with hysteresis; record new `SimState` fields (camelCase
   aliases checked by hand against `types.ts`).
5. Extend `analyze()`.
6. Tests (below), then frontend.

## Acceptance criteria

- With the feature off, every existing trace is byte-identical (reuse the
  `pre_spec27_traces.json.gz` fixture pattern).
- Energy balance closes: Σ heat in = Σ heat out + Δ stored energy, within 0.1%.
- `t_die` never exceeds `t_throttle` plus the hysteresis band by more than one
  state.
- Raising ambient by 10 °C never increases sustained throughput.
- A laptop profile throttles under a long fp32 matmul; an SXM profile with a
  liquid-cooled sink does not, for the same normalised load.
- `macDone` still ends at `N·N·N`; throttling changes time and energy, never
  the math.
- Engine purity test passes.

## Effort estimate with reasoning

XL. The code is modest (a few hundred lines), but the value depends on getting
the physics and the time-scale compression right and defensible. That means
deriving RC constants for seven profiles from public data, checking the
leakage model against literature, proving numerical stability of the
integrator over long dwells, and arguing the compression so it teaches the true
shape without implying wrong absolute times. Expect several long reasoning
passes (400k to 800k tokens) plus two or three days of implementation and
review.

## Risks

- Invented constants presented as fact. Mitigate with the `constants.py`
  discipline: every value named, sourced and labeled an estimate.
- Time compression misleads. State the scale on screen.
- Interaction with spec_27 (two dies) and tensor mode needs explicit decisions.
- The GPU frontend is inside the in-flight Visual set's no-touch zone today.

## Status history

- 2026-12-04: Proposed.
- 2026-12-04 20:00 ET check: still Proposed. The Visual set landed on `add-ai-factory-twins` (`aef1dbd`, merged at `41255e5`) without building this item, so any wait on it is lifted.
- 2026-12-06 00:00 ET check: **Implemented** in John's `8a5be8a` on `add-ai-factory-twins` ("Implement the DCI catalog (DCI-001 to DCI-055)"). Code confirmed at `GPU/backend/app/thermal.py`. The commit's record (`duet_claw_improvements/IMPLEMENTATION_2026-12-05.md`) says: Built, off by default. Differs from this spec or still missing: Every thermal constant is an estimate. Chained workloads and two dies are refused. No die tint.
