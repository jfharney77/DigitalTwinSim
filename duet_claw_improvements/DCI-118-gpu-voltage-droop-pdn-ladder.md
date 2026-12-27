# DCI-118 Voltage droop in the GPU twin: the edge where the lanes wake, a three-stage power-delivery ladder, and why a 184 ns ramp beats a 43 % guardband

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** XL, **Deep reasoning** (~400k to 700k tokens)
- **Added:** 2026-12-08

## Summary

spec_25 gave the GPU twin watts: every `SimState` carries `power_watts`,
and the trace has edges where the power jumps, the largest when the lanes
go from waiting on a LOAD to all doing math. The twin treats those watts as
if the supply delivered them instantly at a fixed voltage. A real chip
cannot: the current has to come through the package and board inductance,
so when hundreds of amps are demanded in a few nanoseconds the die's
voltage sags first (the "first droop", around 100 MHz), then again as the
package capacitors run down (second droop, a few MHz), then a third time
while the voltage regulator catches up (third droop, hundreds of kHz).
The chip has three answers, and the twin can price all three:

1. **Guardband:** run the supply high enough that the worst sag still
   leaves the minimum voltage. Costs dynamic power all the time, because
   power goes with V².
2. **Ramp:** wake the lanes over a time `t_r` instead of at once. Costs a
   little work per edge.
3. **Clock stretch:** a droop detector lengthens clock periods while the
   voltage is low, which also lowers the current. Costs time only during a
   droop, but has a trap (below).

The result, worked out below with an illustrative H100-class ladder, is
that a full-die step at once would sag 343 mV beyond the regulator's
intended load line, which no guardband can cover on a 0.8 V rail (43 %),
while waking the lanes over 184 ns keeps the extra sag inside a 12.5 mV
budget and costs about 0.01 % of throughput at a thousand full-die edges a
second. The physics behind that number is one line: **the overshoot of a
ramp through an inductance L is at most 2·L·ΔI/t_r**, independent of the
capacitance.

## Motivation

- The twin already says "a stalled die is not a free die" (spec_25) and
  shows thermal throttling (DCI-001). Neither says why the chip cannot
  simply switch all its lanes on: the answer is electrical and fast, and it
  is the reason real GPUs have power-ramp logic, droop detectors and
  adaptive clocks.
- Every number it needs is either in the twin (the watts at each edge, the
  lane counts) or a small set of labelled PDN constants per profile, in the
  same "illustrative, ratios honest" discipline as spec_25.
- It is a physically grounded power model at a scale the repo does not
  cover: the rack twins (PhysicsRackPower, Kyber 800 VDC, DCI-043's energy
  storage) work in seconds and milliseconds; this works in nanoseconds on
  one die.

## Current state

Read on `add-ai-factory-twins` at `8a5be8a`.

- `GPU/backend/app/models.py`: `Power(idle_w, lane_w, byte_w)` and
  `state_power_watts()`; `Thermal` with a leakage fraction (DCI-001). No
  voltage anywhere in the GPU twin.
- `GPU/backend/app/profiles.py`: power blocks, for example `H100-SXM`
  `Power(idle_w=60, lane_w=0.13, byte_w=6)` over 4,224 lanes and
  `B300-Blackwell-Ultra` `Power(idle_w=90, lane_w=0.22, byte_w=8)` over
  5,120 lanes.
- `GPU/backend/app/engine.py`: `power_watts` per state and the energy sum
  in `analyze()`.
- Running the unchanged engine (matmul, N = 8, tile 4, and N = 16, tile 8)
  on every profile: the largest power rise between consecutive states is
  96 W on H100-SXM and MI300X, 192 W on B300, 40 W on RTX-5090 and 12 W on
  the RTX-4060 laptop part, on the `idle → load` edge (the byte term), with
  9 such edges per trace. At these teaching sizes only a few hundred lanes
  work; the full-die edge (`lane_w × lanes`) is 549 W on H100-SXM, 1,126 W
  on B300, 506 W on RTX-5090 and 61 W on the 4060.
- "droop" appears in the repo only in `NvidiaKyber800VDC` (a droop-controlled
  DC bus, a different thing); "target impedance" and "decap" appear nowhere
  relevant, and the catalog has no PDN item.

## The model

### Variables and units

- `V` nominal core voltage (illustrative 0.80 V for the H100-class profile;
  NVIDIA does not publish it).
- `ΔI = ΔP / V`, the current step of an edge. Full-die H100 edge:
  549 W / 0.8 V = 686 A.
- Three ladder stages k = 3 (regulator and bulk), 2 (package and board
  capacitors), 1 (die): series inductance `L_k`, series resistance `R_k`,
  shunt capacitance `C_k` with equivalent series resistance `r_k`.
- Per stage: characteristic impedance `Z_k = √(L_k / C_k)`, resonance
  `f_k = 1 / (2π √(L_k C_k))`, damping `ζ_k ≈ r_k / (2 Z_k)`.

### Circuit

An ideal source (the regulator's set point) feeds `R_3 L_3` into node 3
(`C_3` with `r_3`), then `R_2 L_2` into node 2, then `R_1 L_1` into node 1,
the die, where the load is a current source `I(t)`. With inductor currents
`i_k` and capacitor voltages `c_k` as state (deviations from the operating
point), and node voltages `v_3 = c_3 + r_3 (i_3 − i_2)`, `v_2 = c_2 + r_2
(i_2 − i_1)`, `v_1 = c_1 + r_1 (i_1 − I)`:

```
L_3 di_3/dt = −R_3 i_3 − v_3          C_3 dc_3/dt = i_3 − i_2
L_2 di_2/dt =  v_3 − R_2 i_2 − v_2    C_2 dc_2/dt = i_2 − i_1
L_1 di_1/dt =  v_2 − R_1 i_1 − v_1    C_1 dc_1/dt = i_1 − I
```

A linear time-invariant system `x' = A x + B I`, output `v_1 = C x + D I`.
Because it is linear, the droop scales exactly with ΔI: one simulation per
ramp shape serves every edge of every trace.

### Static part: the load line

At rest after an edge, `v_1 = −(R_1 + R_2 + R_3) ΔI`. Regulators set this
on purpose (adaptive voltage positioning), so the budget for the dynamic
part is the allowed band minus the load line:

```
ΔV_dyn = ε·V − R_tot·ΔI
```

With ε = 5 %, R_tot = 40 µΩ and ΔI = 686 A: ΔV_dyn = 40 − 27.5 = 12.5 mV.
The textbook target impedance `Z_t = ε V / ΔI` is 58.3 µΩ.

### One stage, a step

For a lossless stage (r = R = 0) and a step ΔI at t = 0, the die voltage is
`v(t) = −ΔI · Z · sin(ω t)`: the peak sag is `ΔI · Z` at a quarter period.
With damping ζ the peak is close to `ΔI · Z · exp(−ζ (π/2) / √(1 − ζ²))`.
Stage 1 here has Z_1 = 0.632 mΩ and ζ_1 = 0.16: 686 A × 0.632 mΩ ×
e^(−0.255) = 336 mV, against 343 mV from the full three-stage simulation.
So the first droop is the die capacitance against the package inductance,
and it is huge, because Z_1 is eleven times the target impedance.

### One stage, a ramp: the 2·L·ΔI/t_r bound

Let the current rise linearly from 0 to ΔI over `t_r`. For the lossless
stage, by superposition of the step response:

```
during the ramp (t ≤ t_r):   v(t) = −(ΔI Z / (ω t_r)) · (1 − cos ω t)
after the ramp  (t > t_r):   v(t) = −(ΔI Z / (ω t_r)) · (cos ω(t − t_r) − cos ω t)
```

The first is at most `2 ΔI Z / (ω t_r)`; the second has amplitude
`ΔI Z · |sin(ω t_r / 2)| / (ω t_r / 2)`, which is never larger. Since
`Z / ω = √(L/C) · √(LC) = L`:

```
|v_dyn| ≤ min( ΔI·Z ,  2·L·ΔI / t_r )
```

The capacitance has dropped out: a slow enough ramp is limited only by the
inductance, which is the circuit form of `L di/dt`, with a factor of 2 for
the ringing of an undamped stage. Inverting it gives the shortest safe
ramp for each stage:

```
t_r ≥ 2 · L_k · ΔI / ΔV_dyn
```

For the illustrative ladder below that is 109 ns for stage 1, 327 ns for
stage 2 and 2.18 µs for stage 3. These are single-stage bounds with no
damping; the coupled, damped ladder needs less (184 ns, below), and the
implementation must not present the bound as the answer.

### The illustrative ladder (H100-class)

| Stage | L | R | C | ESR | Z | f | ζ |
|---|---|---|---|---|---|---|---|
| 1 die and package | 1 pH | 10 µΩ | 2.5 µF | 0.2 mΩ | 0.632 mΩ | 100.7 MHz | 0.16 |
| 2 package and board | 3 pH | 10 µΩ | 1 mF | 33 µΩ | 0.055 mΩ | 2.91 MHz | 0.30 |
| 3 regulator and bulk | 20 pH | 20 µΩ | 20 mF | 19 µΩ | 0.032 mΩ | 252 kHz | 0.30 |

Every constant is illustrative, chosen so the three droops fall in the
frequency bands the literature describes and stages 2 and 3 sit at or below
the target impedance while the die stage does not (which is the usual
situation: the board can be designed to the target, the die capacitance is
what it is). The regulator stage stands in for a closed control loop; the
spec does not model the loop.

### Results (computed)

Simulated with an exact discretisation of the linear system (matrix
exponential with a first-order hold on the input; 0.01 ns steps to 2 µs,
1 ns to 40 µs, 50 ns to 600 µs). Full-die H100 edge, ΔI = 686 A.

| Ramp t_r | Peak sag | Beyond load line | Sum-of-bounds check |
|---|---|---|---|
| step | 370.3 mV | 342.9 mV | 461.6 mV |
| 10 ns | 120.6 mV | 93.2 mV | 164.7 mV |
| 30 ns | 56.8 mV | 29.3 mV | 73.2 mV |
| 100 ns | 45.2 mV | 17.8 mV | 65.1 mV |
| 184 ns | — | 12.5 mV (bisection) | — |
| 300 ns | 35.8 mV | 8.3 mV | 49.2 mV |
| 1 µs | 33.9 mV | 6.4 mV | 49.2 mV |
| 3 µs | 31.1 mV | 3.7 mV | 36.6 mV |
| 10 µs | 28.5 mV | 1.0 mV | 30.2 mV |

The check column is `R_tot ΔI + max_k min(ΔI Z_k, 2 L_k ΔI / t_r)`; the
simulated sag is below it on every row, which is consistent but not a
proof for the coupled ladder. The twin's own teaching-size edge (96 W on
H100 at N = 8, so 120 A) sags 343 × 120/686 = 60 mV beyond the load line as
a step, by linearity.

### Prices

Dynamic power goes with V². Holding a guardband g (raising V by g at all
times so that V − sag stays above the minimum) costs `(1 + g/V)² − 1` of
the dynamic power, always.

| Policy | Extra sag to cover | Guardband | Dynamic power cost | Work cost at 1,000 full-die edges/s |
|---|---|---|---|---|
| Step, guardband only | 330 mV | 330 mV (41 % of V) | +99 % (not a real option) | 0 |
| 30 ns ramp + guardband | 16.8 mV | 16.8 mV | +4.2 % | 0.0015 % |
| 184 ns ramp | 0 | 0 | 0 | 0.009 % |
| 1 µs ramp | 0 | 0 | 0 | 0.05 % |

The work cost of a linear ramp is `t_r / 2` of full-die time per edge (the
lanes come up evenly), so 184 ns × 1,000 / 2 = 92 µs per second. "Extra sag"
is the sag beyond the load line minus the 12.5 mV budget.

### The stretcher's trap

A droop detector that halves the clock (and so roughly halves the current)
while the die voltage is more than 20 mV below the load line, and restores
the full clock the moment it is not, was simulated on the same ladder. On a
step it cut the peak from 343 to 158 mV beyond the load line, but it did
not then settle: each restore was a new step of ΔI/2, which tripped it
again, and for about 20 µs (the regulator stage's settling time) the die
ran stretched or chattered near 75 % of its demanded current. A stretcher
needs hysteresis and a ramped release (release over at least the stage-1
bound, about 109 ns here) or it re-creates the edge it is protecting
against. The implementation must re-derive this with a proper event-driven
integration before the twin teaches it; the result above came from a
fixed-grid decision every 0.01 ns to 2 µs and every 1 ns after, which is
coarse for a switching rule.

## Proposed design

### Data model

```python
class PdnStage(CamelModel):
    name: str
    l_h: float; r_ohm: float; c_f: float; esr_ohm: float

class Pdn(CamelModel):
    vdd_v: float                     # illustrative
    tolerance: float = 0.05          # ε
    stages: list[PdnStage]           # regulator first, die last
    ramp_ns: float = 0.0             # lane wake ramp; 0 = step
    stretch: Literal["off", "naive", "hysteresis"] = "off"
```

`GpuProfile.pdn: Pdn | None = None`; `None` keeps every trace and digest
unchanged.

New `SimState` fields, filled only when `pdn` is set and the workload asks
for it (`Workload.pdn: bool = False`): `edge_amps`, `droop_mv`,
`droop_beyond_loadline_mv`, `guardband_needed_mv`. New `Summary` fields:
`worst_droop_mv`, `min_safe_ramp_ns`, `guardband_power_cost`,
`ramp_work_cost`.

### Algorithm

1. Build `A, B, C, D` once per profile and cache the unit-step and
   unit-ramp responses on the fixed three-resolution grid (pure function of
   the profile; no clock).
2. For each state with a power rise, `ΔI = ΔP / V`; the droop is the cached
   unit response's minimum times ΔI (linearity). Falls give overshoot and
   are recorded the same way.
3. `min_safe_ramp_ns` by bisection on the cached ramp responses between the
   largest and smallest single-stage bounds.
4. The stretcher runs as a separate, event-driven simulation (it is
   nonlinear), only for the `Summary`, never per state.

`engine.py` stays pure: numpy is not a dependency today, so the
integration is written with a small fixed-size matrix exponential
(Padé or scaling-and-squaring on 6 x 6 matrices in plain Python), tested
against a closed form.

### View

A droop strip under the Counters panel: die voltage against the nominal
and the minimum, a ramp slider, and the guardband-versus-ramp table for the
current profile.

## Implementation steps

1. Write `GPU/spec_32_voltage_droop.md` with the ladder equations, the
   ramp bound derivation, the damped single-stage peak and the stretcher
   result, each re-derived independently and the tables re-computed by a
   committed `tools/gpu_pdn_tables.py`.
2. Cite at least one public source for the three-droop picture and for
   power-gating wake-up ramps (a vendor or conference paper), and label
   every ladder constant illustrative per profile.
3. Write `GPU/backend/app/pdn.py` (pure): the 6 x 6 matrix exponential,
   unit responses, the bound, the bisection. Tests: the lossless single
   stage matches `ΔI·Z·sin ωt` to 0.1 %; the ramp bound holds on a grid of
   (L, C, t_r); linearity (doubling ΔI doubles the droop); the H100 table
   above to 0.5 mV.
4. Add `pdn` to the H100, B300, RTX-5090, MI300X and 4060 profiles, with
   ratios argued in comments as spec_25 did for watts.
5. Wire the `SimState` and `Summary` fields behind `Workload.pdn`; check the
   golden digests are unchanged with it off.
6. The stretcher simulation with hysteresis, after re-deriving the trap.
7. The droop strip and a three-beat tour ("the step", "the ramp", "the
   guardband bill").

## Acceptance criteria

- With `pdn` off, every existing GPU test and golden digest passes
  unchanged.
- The lossless single-stage check, the ramp-bound property test and the
  linearity test pass.
- The H100 table reproduces: 343 mV beyond the load line as a step,
  within 12.5 mV at 184 ns (± 5 ns), 8.3 mV at 300 ns.
- The view shows that the full-die step cannot be guardbanded on this
  ladder and that a ramp of a few hundred nanoseconds costs under 0.05 % of
  throughput at a thousand edges a second.
- The README labels the ladder constants and the core voltage as
  illustrative, and the derived conclusions as the twin's reasoning.

## Effort estimate with reasoning

XL, three to four days and a heavy reasoning budget. The derivations must
be redone and checked independently (the ramp bound, the damped peak, the
coupled ladder against the single-stage bounds), the stretcher result must
be re-established with an event-driven integrator before it is taught, a
pure-Python 6 x 6 matrix exponential needs careful testing, and five
profiles need defensible illustrative ladders. Typing is a day; the rest is
verification.

## Risks

- **Illustrative constants dominate the absolute numbers.** The ratios
  (step versus ramp, ramp versus guardband) are robust; the 184 ns is not
  a fact about any real GPU. The UI must say so on the strip.
- **The regulator is a passive stand-in.** A real regulator's control loop
  shapes the third droop; the spec models it as an LC stage. Overstating it
  would mislead.
- **Teaching-size edges are small.** At N = 8 the twin's edges are 12 to
  192 W; the full-die edge is a separate, labelled "what if the whole die
  woke at once" case, not something the trace does.
- **No numpy in engines.** A hand-written matrix exponential is a place for
  bugs; the closed-form tests guard it.

## Status history

- 2026-12-08: Proposed. `models.py`, `profiles.py`, `engine.py` and
  `spec_25_power_model.md` read on `8a5be8a`; the edge powers come from
  running the unchanged engine on every profile. The ladder results come
  from a short script (exact discretisation with first-order hold, three
  grid resolutions) and a bisection for the 184 ns ramp; the closed forms
  were checked against the simulation (damped single-stage estimate 336 mV
  against 343 mV simulated). The stretcher trap was seen in a first
  fixed-grid run and is marked to re-derive.
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing pdn.py and DroopStrip.tsx. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
