# DCI-178 Forty drives in front of two 500 W processors: a front-bay NVMe thermal model in twinkit, adopted by DellPowerEdgeR7725, where the fan watts to keep the drives unthrottled grow as the 3.75th power of the inverse headroom, the binding part switches from processor to drives at about 16 to 18 W a drive, and fans held at the processors' need settle every drive at exactly that crossover power

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** XL, **Deep reasoning** (~400k to 700k tokens)
- **Added:** 2026-12-10

## Summary

No twin models an SSD getting hot. `git grep` on both branches finds no
NVMe composite temperature, no drive throttling and no drive preheat of the
processors' air, yet the repo has 2U servers with 24 to 40 front NVMe bays
(`DellPowerEdgeR7725`: "up to 40 E3.S Gen5 NVMe drives"; DCI-177's
R7725xd: 24 U.2). In those boxes the drives sit in the cold air first and
the processors breathe what the drives leave behind.

This item builds `twinkit/nvme_thermal.py`, a steady-state coupled model of
a drive row, two processor heat sinks and the fans, and adopts it in
`DellPowerEdgeR7725` behind unchanged defaults. Worked out below with a
scratch script (all constants estimates unless sourced), it gives four
results:

1. **The fan bill for unthrottled drives** grows as
   `((T_th − T_amb_1)/(T_th − T_amb_2))^(3/n)`: with n = 0.8 the fans need
   2.31 times the watts at 35 °C as at 25 °C (65.0 W against 28.1 W at
   20 W a drive).
2. **The binding part switches.** At light drive load the processors set the
   airflow; above a crossover drive power P\* (18.25 W at 25 °C, 16.48 W at
   35 °C) the drives do.
3. **The throttle fixed point.** If the fans are held at the processors'
   need and the drives throttle to stay below their limit, the drive power
   settles at exactly P\*. At 35 °C: each drive at 16.48 W (76.5 % of its
   active range), fans 31.4 W instead of 65.0 W.
4. **Drive heat is processor inlet heat.** 40 drives at 20 W raise the
   processors' inlet by 13.6 K at the drives' minimum airflow, which is why
   the processors' own airflow need rises with drive load.

## Motivation

- Dell's own R7725xd guide (Table 40) cuts processor power by ambient (no
  CPUs over 240 W at A3, none over 195 W at A4) and Table 43 qualifies the
  24-drive build at 35 °C with six fans. The drives' share of that air is
  never stated; this model makes it a computed quantity.
- KIOXIA's EDSFF E3 page (read 2026-12-10) gives E3.S 1T a 25 W maximum
  and E3.S 2T 40 W. Forty 1T drives at full write are up to 1,000 W, as
  much as two 500 W processors, in front of them.
- Every other thermal item in the catalog (DCI-001 die network, DCI-010
  R760 heat field, DCI-105 skin contact, DCI-108 CDU ride-through) is about
  processors, rooms or liquid. Storage is the gap.

## Current state

- `DellPowerEdgeR7725/backend/app/anatomy.py` has `e3s-nvme`, `fans`,
  `epyc-cpu1`, `epyc-cpu2` regions; `engine.py` lights `fans` as platform
  but has no temperature, airflow or fan power.
- `DellPowerEdgeR760Thermal/` and `PhysicsXR/` model processor heat sinks
  and fan laws; neither has drives as heat sources.
- `twinkit/` has `units.py` (DCI-030) to carry K, W, CFM and m³/s.

## Proposed design

### Physics

Air: heat P into volumetric flow Q raises air temperature by
ΔT = P / (ρ c_p Q). With ρ = 1.16 kg/m³, c_p = 1,007 J/(kg·K) and
1 CFM = 4.719 × 10⁻⁴ m³/s, ρ c_p = 0.5512 W/K per CFM, so
**ΔT [K] = 1.814 · P [W] / Q [CFM]** (the familiar 1.76 at denser sea-level
air).

Drive (one of N in a single row, all at room inlet T_amb, no drive-to-drive
preheat): composite temperature
T_c = T_amb + P_d · R(q), with per-drive flow q = η Q / N and a convective
resistance R(q) = R₀ (q₀/q)ⁿ. n ≈ 0.8 for turbulent flow over a plate,
≈ 0.5 for laminar flow in narrow channels; both are carried as cases.

Throttle: the drive keeps T_c ≤ T_th (its thermal-management threshold; an
estimate until a Gen5 datasheet's WCTEMP or host thermal-management TMT1 is
read). Active power above idle is P_d = P_idle + f (P_max − P_idle),
f ∈ [0, 1], and the drive's throughput is taken proportional to f (an
estimate stated in the copy).

Processor: T_j = T_amb + ΔT_pre + P_cpu · R_h(q_h), with
ΔT_pre = 1.814 · N P_d / Q (all drive heat mixes before the sinks) and
R_h(q_h) = R_h0 (q_h0/q_h)ⁿ, q_h = η_c Q / 2.

Fans: P_fan = P_ref (Q / Q_ref)³ (fan laws at fixed system impedance).

### Results (closed forms, checked by scratch script)

**Lemma 1 (drive airflow).** Unthrottled at P_d needs
q ≥ q_min = q₀ (P_d R₀ / (T_th − T_amb))^(1/n), so
Q_min = (N/η) q_min and P_fan ∝ (T_th − T_amb)^(−3/n).
With n = 0.8 the exponent is 3.75; with n = 0.5 it is 6 (35 vs 25 °C:
2.31× and 3.81×).

**Lemma 2 (processor airflow).** Q_cpu(P_d) solves
T_amb + 1.814 N P_d / Q + P_cpu R_h(η_c Q/2) = T_j,max. The left side is
decreasing in Q, so bisection finds the unique root; Q_cpu increases with
P_d through the preheat term.

**Theorem 1 (crossover).** Q_min(P_d) grows like P_d^(1/n) from 0 and
Q_cpu(P_d) is positive at P_d = 0 and grows more slowly (through a 1/Q
preheat term), so they cross once at P\*; below it the processors bind,
above it the drives.

**Theorem 2 (throttle fixed point).** Hold the fans at the processors' need
and let the drives throttle. The pair Q = Q_cpu(P_d), P_d = P_allowed(Q)
(inverse of Lemma 1) is satisfied by (Q_min(P\*), P\*), and by Theorem 1's
single crossing it is the only solution, so the iteration converges to the
crossover power. Scratch iteration from P_d = P_max reached it in 11 steps.

### Worked table (scratch script; every constant an estimate except ρ c_p)

N = 40, P_idle 5 W, P_max 20 W (sustained write, under the 25 W E3.S 1T
maximum), T_th 75 °C, R₀ 1.6 K/W at q₀ 3 CFM, n 0.8, η 0.85,
Q_ref 150 CFM at P_ref 180 W, two 500 W processors, T_j,max 95 °C,
R_h0 0.10 K/W at 30 CFM per sink, η_c 0.8.

| Ambient | Drive W | Q drives | Q processors | Q set | Fan W | Binds | Preheat |
|---|---|---|---|---|---|---|---|
| 25 °C | 5 | 14.3 | 55.7 | 55.7 | 9.2 | processors | 6.5 K |
| 25 °C | 10 | 34.0 | 61.9 | 61.9 | 12.7 | processors | 11.7 K |
| 25 °C | 20 | 80.8 | 74.2 | 80.8 | 28.1 | drives | 18.0 K |
| 35 °C | 5 | 18.9 | 67.2 | 67.2 | 16.2 | processors | 5.4 K |
| 35 °C | 10 | 44.9 | 74.5 | 74.5 | 22.1 | processors | 9.7 K |
| 35 °C | 20 | 106.8 | 88.8 | 106.8 | 65.0 | drives | 13.6 K |

Crossover: 18.25 W / 72.1 CFM at 25 °C; 16.48 W / 83.8 CFM at 35 °C.
Fixed point at 35 °C: Q 83.8 CFM, fans 31.4 W, P_d 16.48 W, f 0.765,
preheat 14.3 K.

### Data model

```python
@dataclass(frozen=True)
class DriveRow:  n: int; p_idle_w: float; p_max_w: float; t_throttle_c: float
                 r0_k_per_w: float; q0_cfm: float; exponent: float; share: float
@dataclass(frozen=True)
class SinkPair:  p_cpu_w: float; tj_max_c: float; r0_k_per_w: float
                 q0_cfm: float; share: float
@dataclass(frozen=True)
class Fans:      q_ref_cfm: float; p_ref_w: float
@dataclass(frozen=True)
class Operating: q_cfm: float; fan_w: float; drive_w: float; throttle: float
                 tc_c: float; tj_c: float; preheat_k: float; binds: str
def operate(row, sinks, fans, t_amb, demand_w, policy) -> Operating
```

`policy` is `"cool-drives"` (raise fans to Lemma 1's need) or
`"hold-fans"` (fans at Lemma 2's need; drives throttle, solved by the
Theorem 2 iteration with a tolerance and an iteration cap that raises if
exceeded).

### Algorithm

1. `q_drive(P)` closed form; `q_cpu(P)` bisection on [10, 1,000] CFM to
   1e-6.
2. `crossover()` bisection on P in [P_idle, P_max] of q_drive − q_cpu.
3. `operate()`: for `cool-drives`, Q = max(q_drive(demand), q_cpu(demand));
   for `hold-fans`, iterate P ← P_allowed(q_cpu(P)) from demand until the
   change is below 1e-9 W, then clamp to [P_idle, demand].
4. A seeded Monte Carlo over ±30 % on every estimated constant reports how
   often the binding part flips at 15 W and 20 W, so the copy can say how
   robust the switch is.

## Implementation steps

1. Read a Gen5 E3.S and a Gen5 U.2 datasheet for power by workload, WCTEMP /
   CCTEMP and thermal-management behaviour; read Dell's R7725 and R7725xd
   thermal tables for drive-related rows; replace estimates where sources
   exist and mark the rest.
2. Write `twinkit/spec_nvme_thermal.md` with Lemmas 1 and 2 and Theorems 1
   and 2 proved, and an independent `tools/nvme_thermal_tables.py` that
   recomputes the table above.
3. Write `twinkit/nvme_thermal.py` with units from `twinkit/units.py`; tests
   pin the table rows to 0.1, the 3/n exponent, the crossover and the fixed
   point equal to the crossover.
4. In `DellPowerEdgeR7725`, add an optional `thermal` block to each state
   (off by default so golden digests do not move), and a `drives-heat-the-
   processors` scenario at 25 and 35 °C.
5. Draw airflow, drive temperatures and the binding badge on the R7725 map;
   offer the same module to DCI-177.

## Acceptance criteria

- The table above is reproduced by two independent implementations.
- For any constants, `operate(..., "hold-fans")` returns a drive power equal
  to `crossover()` whenever the demand exceeds it, within 1e-6 W.
- Fan watts ratio between two ambients equals the Lemma 1 power law to 1e-9.
- Every constant is sourced or labelled an estimate in code and copy, and
  the copy says throughput ∝ f is an assumption.
- Existing R7725 tests and golden digests pass unchanged.

## Effort estimate with reasoning

XL, deep reasoning. The proofs, the two implementations that must agree,
the sensitivity sweep and the datasheet reading are long, careful passes;
the code itself is a few hundred lines.

## Risks

- **Constants dominate.** R₀, n, η and the throttle threshold are all
  estimates; the conclusions most robust to them (the power law, the
  crossover existence, the fixed point) are the ones the copy leads with.
- **Drives do not mix perfectly before the sinks.** Real ducts route some
  drive air around the processors; η_c and a mixing fraction cover it.
- **Throttle behaviour is firmware.** Real drives step through power states
  rather than throttle continuously; a stepped variant can follow.

## Status history

- 2026-12-10: Proposed (04:00 ET slot). Table, crossover and fixed point
  from a scratch script; E3.S power limits from KIOXIA's EDSFF E3 page;
  R7725xd ambient limits from its technical guide Rev. A03.
- 2026-12-10: Approved. John wrote "Approve all" in the channel at 03:25
  UTC on 2026-12-11, covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
