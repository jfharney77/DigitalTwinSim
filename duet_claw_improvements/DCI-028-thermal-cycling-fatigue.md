# DCI-028 Thermal-cycling fatigue: how a training job's stalls wear the GPU's solder

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented
- **Effort:** XL, **Deep reasoning** (~400k to 700k tokens)
- **Added:** 2026-12-04

## Summary

Add a fatigue ledger to PhysicsCompute. Every time a GPU's junction
temperature swings (a checkpoint pause, a data-starved stall, an idle gap
between jobs), the solder joints between the package and the board expand and
contract against each other, and each swing spends a little of their life.
The ledger counts those swings from the twin's own `gpu_temp_hot_c` trace by
rainflow counting, weighs each with a Norris–Landzberg acceleration model,
sums them by Miner's rule, and reports **wear per day in reference cycles**:
how many "one 45 K swing at 85 °C peak per day" cycles the day's operation is
worth. The lesson it makes computable: the same job, on the same GPUs, can
age the solder 25 times faster on air than on liquid, and a short pause of
less than one thermal time constant costs a small fraction of a long one.

## Motivation

- PhysicsCompute already has everything the physics needs: per-position GPU
  junction temperatures on a 1 s tick (`DT = 1.0` in `engine.py`),
  first-order thermal dynamics (`gpu_tau = 20 s`), air and liquid thermal
  resistances (`gpu_r_th_sxm = 0.05 K/W`, `gpu_r_th_liquid = 0.018 K/W`), and
  workload events (`set-workload`, `set-data-feed`) that produce real swings.
  It throws the temperature history away after drawing it.
- The twin's air-versus-liquid lesson (`air-vs-liquid` preset) is told only
  in watts and peak temperature. Durability is the half of the liquid-cooling
  argument that operators care about and nobody in the repo models: searched
  both branches for Coffin–Manson, Norris–Landzberg, rainflow, Arrhenius and
  thermal cycling, and found none (the hits for "solder" and "fatigue" are
  descriptive text in anatomy and catalog files).
- It is distinct from every existing reliability item: DCI-001 is the die's
  steady thermal network and throttling, DCI-004 is fan bearing wear and PSU
  noise in iDRAC, DCI-008 is storage MTTDL, DCI-023 is flash write
  amplification, and DCI-012 is the throughput cost of stragglers. None counts
  cycles or damage.
- It connects two existing lessons: DCI-012's synchronous-training stalls and
  PhysicsAIFactory's checkpoint discipline each create power swings; this item
  prices those swings in hardware life.

## Current state

- `PhysicsCompute/backend/app/engine.py`: per tick, `t_gpu[p] += (t_ss -
  t_gpu[p]) * DT / C("gpu_tau")` with `t_ss` from inlet or coolant plus
  `R_th × P`. `SimState` carries `gpu_temp_hot_c`, `gpu_temp_cool_c`,
  `gpus_throttled`.
- `PhysicsCompute/backend/app/constants.py`: every constant has `value`,
  `unit`, `source`, `estimated`, `blurb`; thermal resistances and `gpu_tau`
  are marked estimated.
- `PhysicsCompute/backend/app/models.py`: `EventAction` has `set-workload`,
  `set-data-feed`, `kill-psu` and cooling events; scenarios run up to 7200 s.
- `PhysicsCompute/backend/app/labs.py` and `validation.py` exist for labs and
  rules.

## The physics

### 1. Swing amplitude from a periodic load (closed form)

A first-order node with time constant τ, driven by a square wave between a
hot steady state and a cool one ΔT_ss apart, with period P and stall fraction
d (stall length s = dP), settles to a periodic orbit with peak-to-peak swing

    ΔT_pp = ΔT_ss · (1 − e^{−dP/τ}) · (1 − e^{−(1−d)P/τ}) / (1 − e^{−P/τ})

Two limits carry the lesson. If both the run and the stall are long compared
with τ, ΔT_pp → ΔT_ss: a full swing. If the stall is short, s ≪ τ, ΔT_pp ≈
ΔT_ss · s/τ: the swing shrinks in proportion to the pause, so a 10 s pause
with τ = 20 s costs well under half a full swing.

For the twin's 1 s Euler update the exact discrete form replaces e^{−n/τ} by
(1 − 1/τ)^n; tests use the discrete form.

ΔT_ss comes from the twin: ΔT_ss = R_th · (P_hot − P_stall), where the stall
power is `stall_power_fraction` × fed power for a data-starved stall, or idle
power for a true pause. On air SXM at 1000 W fed versus ~100 W idle,
ΔT_ss ≈ 0.05 × 900 = 45 K; on liquid, 0.018 × 900 ≈ 16 K.

### 2. Counting cycles from an arbitrary trace

Real traces are not square waves, so the engine counts cycles by **rainflow
counting** (ASTM E1049-85, four-point method):

1. Reduce the temperature series to reversals (local extrema), dropping
   plateaus and monotone runs; discard reversals smaller than a hysteresis
   gate h (default 0.5 K) so sensor-scale noise is not counted.
2. Push reversals on a stack; whenever the last four points a, b, c, d satisfy
   |c − b| ≤ |b − a| and |c − b| ≤ |d − c|, record a full cycle of range
   |c − b| and mean (b + c)/2, with its peak max(b, c), and remove b and c.
3. At the end, each remaining adjacent pair is a half cycle.

Checked while writing this spec: rainflow on a simulated six-period trace
(τ = 20 s, P = 600 s, 60 s stall, 40 → 85 °C) returns six equivalent full
cycles of mean range 42.9 K, against 42.8 K from the closed form.

### 3. Damage per cycle (Norris–Landzberg)

Cycles to failure for a solder joint follow a modified Coffin–Manson law with
frequency and peak-temperature terms. Written as an acceleration factor
against a reference cycle (ΔT_ref, f_ref, T_max,ref):

    N_f(ΔT, f, T_max) / N_ref = (ΔT_ref/ΔT)^n · (f/f_ref)^m
                                · exp[(E_a/k)(1/T_max − 1/T_max,ref)]

with temperatures in kelvin and f in cycles per day. Default parameters, all
marked estimated with their literature source in `constants.py`:

| Constant | Value | Source to cite (to be re-read before building) |
|---|---|---|
| `fatigue_n` | 2.65 | Pan et al. 2005, SAC305 lead-free solder |
| `fatigue_m` | 0.136 | same |
| `fatigue_ea_over_k` | 2185 K | same |
| `fatigue_ref_dt` | 45 K | chosen reference: one full air swing |
| `fatigue_ref_f` | 1 per day | chosen reference |
| `fatigue_ref_tmax` | 85 °C | chosen reference |
| `fatigue_gate_k` | 0.5 K | engine choice, not physics |

The original Norris–Landzberg (1969) tin-lead values (n ≈ 1.9, m = 1/3,
E_a/k = 1414 K) are kept as a second, selectable set so the lab can show how
much the answer depends on the solder.

The frequency f for each counted cycle is taken from the scenario as a whole
(counted full cycles per day of simulated time), a standard simplification;
the spec records it as one.

### 4. Accumulation (Miner's rule) and the reported number

Damage in reference cycles over the run:

    D = Σ_i w_i · N_ref / N_f(ΔT_i, f, T_max,i)
      = Σ_i w_i · (ΔT_i/ΔT_ref)^n · (f_ref/f)^m · exp[(E_a/k)(1/T_max,ref − 1/T_max,i)]

with w_i = 1 for a full cycle and 0.5 for a half. The headline is D scaled to
one day: `wear_ref_cycles_per_day = D × 86400 / duration_s`. The twin never
converts this to years, because N_ref for a real package is not published in
a usable form; it is a comparative number, and the UI says so.

### 5. Worked numbers (computed while writing this spec)

τ = 20 s, ΔT_ss 45 K on air and 16 K on liquid, T_max 85 °C on air and an
illustrative 60 °C on liquid, SAC305 parameters:

| Cooling | Period | Stall | Swing | Cycles/day | Wear (ref cycles/day) |
|---|---|---|---|---|---|
| Air SXM | 600 s | 60 s | 42.8 K | 144 | 64.0 |
| Air SXM | 600 s | 10 s | 17.7 K | 144 | 6.2 |
| Air SXM | 1800 s | 60 s | 42.8 K | 48 | 24.8 |
| Air SXM | 120 s | 6 s | 11.7 K | 720 | 8.2 |
| Liquid | 600 s | 60 s | 15.2 K | 144 | 2.6 |
| Liquid | 600 s | 10 s | 6.3 K | 144 | 0.25 |

Readings: liquid cuts wear about 25× for the same job (smaller swing and a
cooler peak); shortening a stall from 60 s to 10 s cuts wear about 10×
because it no longer completes a swing; checkpointing every 30 minutes
instead of every 10 cuts wear about 2.6×. The engine must reproduce these to
within 5 % on the matching synthetic scenarios.

## Proposed design

### Data model

```python
class FatigueCycle(CamelModel):
    range_k: float
    mean_c: float
    peak_c: float
    weight: float          # 1.0 full, 0.5 half
    damage_ref: float      # this cycle's contribution in reference cycles

class FatigueLedger(CamelModel):
    position: str          # "hot" or "cool" GPU position
    cycles: list[FatigueCycle]   # capped at 200 largest, rest summarized
    full_cycles: float
    max_range_k: float
    damage_ref: float
    wear_ref_cycles_per_day: float
    parameter_set: Literal["sac305", "snpb"]
```

`SimResponse` gains `fatigue: list[FatigueLedger]` computed once after the
trace (post-processing, so the per-tick engine is unchanged), plus
`fatigue_closed_ref` (damage of cycles closed so far) and
`fatigue_open_ref` (the residual half cycles) on each `SimState`, from
running the same counter on the prefix, so the counter grows during
playback.

### Algorithm

1. Run the existing tick loop unchanged; keep the hot and cool GPU
   temperature series.
2. `rainflow(series, gate)` as above (pure, about 40 lines, in a new
   `fatigue.py`).
3. `damage(cycles, f, params)` from section 4.
4. Prefix values for playback: incremental rainflow over reversals so the
   whole trace stays O(n) rather than O(n²).

### Invariants (tests)

- Rainflow conserves the trace: twice the weighted sum of counted ranges
  (Σ 2·w_i·range_i) equals the total variation of the gated reversal series,
  because each full-cycle extraction shortens the path by exactly twice its
  range.
- A constant temperature yields no cycles and zero damage.
- A synthetic square-wave scenario yields one full cycle per period with range
  equal to the discrete closed form within 0.5 K.
- Damage is monotone: increasing any cycle's range or peak never lowers D.
- The reference cycle alone gives exactly 1.0 reference cycle.
- Closed-cycle prefix damage is non-decreasing over the trace; at the last
  step, closed plus residual half-cycle damage equals the ledger's total.
  (Residual half cycles can merge as the trace grows, so only the closed part
  is guaranteed monotone; the card shows the residual separately.)
- The six worked numbers above are reproduced within 5 %.

### UI

A small "Solder wear" card in the counters panel: wear per day in reference
cycles, full cycles counted, largest swing, and a bar comparing this run
with the comparison preset (the twin already pairs presets through
`compare_preset_id`). A lab: "Change only the data-feed pattern and halve the
wear without lowering tokens per second."

## Implementation steps

1. Write `PhysicsCompute/spec_fatigue.md`: the derivation above, the
   parameter sources re-read from the primary papers, and the explicit list of
   simplifications (single f per scenario, Miner linearity, no dwell-time
   term, die-level temperature used for the joint). Get it reviewed.
2. `fatigue.py` with `rainflow`, `closed_form_swing`, `damage`, and the
   tests above, before touching the engine.
3. Add the constants with sources and `estimated=True`.
4. Wire the ledger into the response and the prefix counter into `SimState`.
5. Add two presets: "checkpoint every 10 min" and "checkpoint every 30 min",
   using `set-workload` events.
6. Counters card and the lab, after the in-flight Visual set lands.

## Acceptance criteria

- All invariants pass, including the worked-number table.
- The `air-vs-liquid` comparison shows a wear ratio between 10× and 40× with
  the default parameters, and the UI states it is comparative, not a lifetime.
- Switching to the tin-lead parameter set changes the ratio, and the card says
  which set is in use.
- No existing PhysicsCompute test changes.

## Effort estimate with reasoning

XL, **Deep reasoning** (~400k to 700k tokens). The code is small (a few
hundred lines), but the work is getting the model honest: re-reading the
solder-fatigue literature for parameters that apply to a flip-chip GPU on an
organic substrate, deciding which temperature the joint actually sees (the
twin has junction, not joint, temperature, and the board side lags), checking
that the closed form, the discrete form and rainflow agree, and writing the
limits so a learner cannot read the number as a lifetime. Each of those needs
long derivation and verification passes.

## Risks

- **Over-reading.** Real GPU reliability is dominated by many mechanisms;
  solder fatigue is one. The card says "solder-joint wear only, comparative".
- **Parameter sensitivity.** The exponent n dominates; a 10 % change in n
  changes the air/liquid ratio noticeably. Mitigation: two parameter sets
  and a stated range.
- **Wrong temperature.** The joint swings less than the junction. Applying a
  fixed attenuation is a guess; the spec keeps the junction swing and says so.
- **Frontend timing.** The UI card waits for the in-flight Visual set; the
  backend and tests do not.

## Status history

- 2026-12-04: Proposed. Closed form, rainflow and worked numbers computed
  while writing the spec.
- 2026-12-04 20:00 ET check: still Proposed. The Visual set landed on `add-ai-factory-twins` (`aef1dbd`, merged at `41255e5`) without building this item, so any wait on it is lifted.
- 2026-12-06 00:00 ET check: **Implemented** in John's `8a5be8a` on `add-ai-factory-twins` ("Implement the DCI catalog (DCI-001 to DCI-055)"). Code confirmed at `PhysicsCompute/backend/app/fatigue.py`, `MODEL.md`. The commit's record (`duet_claw_improvements/IMPLEMENTATION_2026-12-05.md`) says: Built. Differs from this spec or still missing: Liquid helps 4 to 8 times, not 10 to 40. No lab (three-lab pin).
