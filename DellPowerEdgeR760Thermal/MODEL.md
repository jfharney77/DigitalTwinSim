# The illustrative air field (DCI-010)

`backend/app/airfield.py` paints the air between the parts on the thermal map.
It is a teaching picture built on the engine's own numbers. It is not CFD, and
nothing in it feeds back into the engine.

## What goes in

Per tick the engine hands over (`engine.simulate_air`):

- the effective inlet temperature `T_in` and the total mass flow `m` (kg/s);
- which fans are dead;
- the heat each source is releasing to the air this tick, in watts. These are
  the engine's released heats (`cpu_rel`, `gpu_rel`, `drive_rel` and the
  board lag split by power), so they sum to `air_heat_w`, and they lag the
  electrical power while the metal warms.

Sources are the anatomy's rectangles: drive bay, the live fans (equal shares
of the fan watts), DIMM banks, CPUs, the riser, the OCP card, and "planar"
(the fixed platform watts, spread over the board between the fan wall and the
power supplies). PSU conversion loss stays outside the path, as in the engine.

## Equations

The map is cut into 12 lanes (two behind each of the six fans, read from the
fan rectangles) and 40 columns.

1. **Lane flow.** Lane `r` has weight 1 behind a live fan and
   `air_dead_lane_flow_fraction` (0.25, estimate) behind a dead one. Its flow
   is `m_r = m * w_r / sum(w)`. The lanes always add up to `m`.
2. **Deposit.** A surface gives heat to the air sweeping it at a rate
   `m_r cp eps_r (T_surface - T_air)`, with effectiveness
   `eps_r = 1 - exp(-NTU_r)`. So a source's watts are shared between the
   cells it covers in proportion to overlap area times the lane conductance

       g_r = w_r * eps(NTU_r) / eps(NTU_live),
       NTU_r = air_heatsink_ntu * w_r ** (n - 1),

   where `n = heatsink_flow_exponent` (0.65, the engine's own: a fin's `hA`
   scales as flow to the `n`, so `NTU = hA / (m cp)` scales as flow to the
   `n - 1`). Cell `(r, c)` receives `Q_s * overlap * g_r / sum(overlap * g)`.
   With no dead fan every `g_r` is 1 and this is the uniform-by-area deposit.
   The temperature difference `T_surface - T_air` is taken as the same in
   every lane a source covers; that approximation keeps the field linear in
   the watts (see "Wire format").

   `air_heatsink_ntu` (0.7, estimate) is derived from the model's constants:
   if half of `cpu_r_th_hp` (0.145 K/W) is fin-to-air convection, `hA` is
   `1 / 0.0725 = 13.8 W/K` at `heatsink_ref_cfm`; one processor's share of
   that air is `120 * 0.6 / 2 = 36 CFM = 0.0204 kg/s`, so `m cp = 20.5 W/K`
   and `NTU = 0.67`. The same value is used for every source.

   Why not uniform by area alone: then a lane with a quarter of the flow
   rises four times as much. After kill-a-fan that put 91 °C air behind a
   processor the engine reads at 85 °C, which the second law forbids. With
   the conductance split the dead lane's air rises by
   `eps_dead / eps_live = 1.35` times a live lane's, and kill-a-fan's hottest
   air is 66.6 °C.
3. **Advection.** A cell holds the temperature of the air arriving at it.
   Crossing column `c`, lane `r` warms by `Q[r][c] / (m_r * cp)`.
4. **Sideways mixing.** After each column, neighbouring lanes swap a mass flow
   `x = air_lateral_mix_fraction * min(m_r, m_r+1)` (0.08, estimate). Lane `r`
   changes by `-x (T_r - T_r+1) / m_r` and lane `r+1` by `+x (T_r - T_r+1) /
   m_r+1`. The energy moved is the same in both directions, so mixing cannot
   change the flow-weighted mean. With a fraction of at most 0.5 the update
   cannot overshoot.

## What follows, and is tested (`backend/tests/test_air_field.py`)

- **First column is the inlet**, exactly, in every lane.
- **Energy at every column:** `sum_r m_r cp (T[r][c] - T_in)` equals the heat
  deposited upstream of column `c`. No source reaches the last column, so the
  flow-weighted mean of the last column is `T_in + air_heat / (m cp)`, which is
  the engine's `exhaust_c`. This holds on every tick, not only at steady state.
  Individual rear cells differ from the exhaust reading; that difference is
  the picture. The acceptance check "last column equals exhaust" is therefore
  tested on the flow-weighted mean.
- **Dead-fan pocket.** With the same watts and the same total flow, the lanes
  behind the dead fan warm more than any other lane at every column past the
  heat. There is no special case: setting the dead-lane fraction to 1 removes
  the pocket.
- **Conductance limits.** No dead fan: every `g_r = 1`. As NTU grows, every
  `eps` tends to 1, `g_r` tends to `w_r`, and every lane leaves at the surface
  temperature (no pocket in the air). As NTU tends to 0, `g_r` tends to
  `w_r ** n`, the largest pocket the model can draw (rise ratio
  `0.25 ** -0.35 = 1.62`). A fully blocked lane (`w = 0`) takes no heat.
- **Second law.** On every fifth tick of every guided scenario, no air cell is
  hotter than the hottest part the engine reports (CPU, GPU or drive).
- **The NTU constant matches its derivation** from the other constants.
- **Hand calculations.** 100 W over the full-height planar source into
  0.05 kg/s gives `100 / (0.05 * 1005) = 1.990 K` in every lane at any mixing.
  With mixing off, the OCP card (y 40 to 45) puts `(45 - 42.17) / 5 = 56.7 %`
  of its heat into lane 11, which carries one twelfth of the air.

## Wire format

Every step is linear in `Q_s / (m cp)`, so

    T[r][c] = T_in + sum_s rise_s * shape_s[r][c],   rise_s = Q_s / (m cp)

where `shape_s` depends only on geometry, the dead-fan set and the fixed
constants, and
`sum_s rise_s = exhaust - inlet`. `POST /api/airfield` sends the shapes once
per dead-fan set and nine rises per tick (about 115 kB for a 900 s run, where
every cell of every tick would be about 2 MB). The frontend performs only that
sum (`frontend/src/airField.ts`). A test checks the sum against the direct
computation to 1e-9. The field is a separate endpoint so `/api/simulate` is
byte-identical to what it was; its digests are pinned in the same test file.

## What it does not capture

- It is not CFD: no pressure field, no recirculation inside the chassis, no
  shroud geometry. Lanes are straight pipes with a little leakage.
- The engine's temperatures do not depend on which fan died, only on how many
  are alive. The pocket is drawn; the CPU behind it is not made hotter by it.
  The CPU ring closes only through the engine's chassis-wide airflow loss.
- The engine's own zone model splits airflow 60/40 between a CPU lane and a
  riser lane in parallel. The field lays the same watts out by map position
  instead, so its local values need not equal the engine's `front_out` or
  `lane_b_out`; only the inlet and the mean exhaust agree by construction.
- The three field constants are estimates with no published R760 figure
  behind them. The dead-lane fraction ignores backflow through a stopped
  rotor. One NTU, fixed at the reference airflow, serves every source and
  every fan speed; in a real chassis it falls as the fans speed up.
- The surface-to-air difference is taken as equal across the lanes a source
  covers, so the split ignores that a lane arriving warmer picks up less.
  The second-law check above is a test of the result, not a guarantee of the
  method.
- In a one-socket build all DIMM heat is drawn in bank A and all processor
  heat in CPU 1, because the map has no separate one-socket layout.
- Heat is uniform over each rectangle; a real heatsink releases it at its fins.

## Throttle margins

The limits are `cpu_throttle_c` (98 °C) and `gpu_throttle_c` (92 °C) in
`constants.py`, both estimates, read by the frontend from `/api/constants`,
with `throttle_warn_margin_c` (8 K, a display choice). `frontend/src/margin.ts`
computes one `Margin` object per part; the instrument bar draws its `used`
fraction and the map ring its `remaining` fraction, and `used + remaining = 1`.

# Aisle mode: where recirculation comes from (DCI-078)

`Environment.recirculation_mode = "aisle"` (default `"fixed"`) replaces the
recirculation dial with a pressure and flow balance of one contained cold
aisle. The balance is `twinkit/aisle.py`; its derivation, the uniqueness
and monotonicity proofs and the recomputed worked table are in
[`spec_aisle.md`](spec_aisle.md). It is a lumped single-pressure model of an
aisle, a mental model and not CFD, and the instruments say so beside every
recirculation figure.

## How the engine uses it

The R760 stands for a row of `row_servers` identical servers.

- **Supply.** `Q_c = supply_ratio × row_servers × 6 fans × CFM per fan`
  (converted to m³/s): the cooling units' air as a fraction of what the
  row's fans move at 100% rpm in free air. At `supply_ratio ≥ 1` the aisle
  can never be starved, because no fan speed pulls more than that.
- **Fan curve.** `Q_nom` is the row's free-delivery flow at 100% rpm with
  this server's live fans and impedance (drive and DIMM penalties, blocked
  intake), `ω = rpm / 100`, and the shut-off pressure at full speed is
  `aisle_fan_shutoff_pa`. So at `p = 0` the servers pull exactly the
  engine's own airflow.
- **Each tick**, before the powers: the row's heat is `row_servers ×` the
  heat this server's air carried on the previous tick (`air_heat_w`, so PSU
  loss stays outside, as everywhere in the engine); the aisle is solved at
  this tick's fan speed; the inlet is the aisle's mixed inlet; and the
  server's mass flow and CFM are scaled by `Q_s / (ω Q_nom) = √(1 + p/(a ω²))`,
  the flow its fans deliver against the aisle pressure. The one-tick lag on
  the heat is the same lag the dial has on the exhaust.
- **The fan controller is unchanged.** It still integrates the die
  temperature error. That is how the loop closes: a starved aisle warms the
  inlet, the die warms, the fans speed up, and everything extra they pull is
  exhaust.
- **Resting speeds.** Whenever the settings change (workload, fans alive,
  throttle clamp, supply, gaps, row size, inlet, blockage, altitude), the
  engine searches the steady fan speeds the controller can rest at
  (`aisle_stable_speeds`, `spec_aisle.md` §5.2). Two or more set
  `aisle_bistable` and log it once.
- **A dark server** stands for a dark row: no heat, no fans, the inlet is
  the supply and the whole supply leaks out as bypass.

The trace of an aisle-mode run is `AisleSimState` (or `SpareAisleSimState`
with hot spare): `SimState` plus `aisle_pressure_pa`, `recirc_pct`,
`recirc_m3s`, `bypass_m3s`, `aisle_supply_m3s`, `aisle_server_m3s` and
`aisle_bistable` (on the wire the `_m3s` fields are `...M3S`). A fixed-mode
run emits plain `SimState`, and `Environment` omits the four aisle settings
from its serialization while they are all at their defaults, so every
fixed-mode answer kept its golden digest.

## What is tested

`twinkit/tests/test_aisle.py`: the unique root for 10,000 random parameter
sets with residual below 10⁻⁹ m³/s; `T_out = T_s + P/(ρc_pQ_c)` to 10⁻⁹ K in
the starved branch at any ω; the closed form equals the mixing computation;
`T_in` nondecreasing in ω; the seven table rows to the printed precision;
the least operating point equals the first fixed point the grid finds.
`backend/tests/test_aisle_mode.py`: fixed mode untouched; with
`supply_ratio ≥ 1` the recirculation is 0 on every tick of every preset and
workload, with a fan killed and the intake blocked; each tick's inlet is the
balance of the previous tick's heat; the settled exhaust is the closed form;
the aisle mass balance on every tick; the guided scenario's narration
numbers; bistability reported where the scan finds it.

## Sourced figures and estimates

| Figure | Value | Basis |
|---|---|---|
| Fan shut-off at 100% rpm, one server | 150 Pa | estimate. Siddarth et al., ITHERM 2018, measured flow reversal in a 60 mm server fan above 0.61 inH2O (152 Pa); no R760 figure is published |
| Discharge coefficient of the gaps | 0.61 | estimate: the sharp-edged orifice range 0.6 to 0.63 (Wikipedia, "Orifice plate"), applied to gaps that are not sharp-edged orifices |
| Default leak area for a row of 20 | 0.03 m² | estimate sized from Arghode's ~10% bypass at 6.2 Pa, as reported by Tatchell-Evans et al., Applied Energy 186 (2017), which also gives 2 to 20 Pa as the aisle pressures recommended in white papers and up to 20% bypass through racks |
| Row size | 20 | estimate: about twenty 2U servers in a 42U rack |
| Supply ratio reference | the row's free-air flow at 100% rpm | model definition |
| Servers raise fan speed against aisle pressure | qualitative | Moss and Curtis, "IT Equipment Response to External Pressure", Dell white paper, 2009: fan speed is the response, a speed change shifts the fan curve up and to the right, and a tightly contained rack's pressure "can exacerbate the amount of recirculation" (https://i.dell.com/sites/csdocuments/Business_solutions_whitepapers_Documents/en/us/equipment-response-pressure.pdf) |

## Where it differs from the spec

- `supply_ratio` is measured against the row's free-air flow at **full**
  fan speed, not against a design flow at a design rise. The acceptance line
  "with `supply_ratio ≥ 1`, recirculation is 0 on every tick" only holds for
  a reference no fan speed can exceed. Typical operating ratios are
  therefore 0.4 to 0.7, and the guided scenario steps 0.60 → 0.42 where the
  spec wrote 1.07 → 0.78.
- The R760's controller integrates die temperature; it is not a static map
  of inlet temperature, so bistability is a search over its resting speeds
  (`spec_aisle.md` §5.2), not a grid of `Φ(ω) − ω`.
- With a flow-source supply an oversupplied, nearly sealed aisle holds tens
  of pascals (47 Pa at 0.60 and 0.01 m² in the guided scenario), above the 2
  to 20 Pa Tatchell-Evans cite. That pressure pushes air through the servers
  and lets their fans idle. A real cooling unit would not hold it; the
  number is the model's, and the follow-up is a fan curve for the supply.

# Power cap (TI-104)

`Scenario.power_cap_w` (default none) or a `set-power-cap` event (watts; 0 or
no value removes it). A run with neither emits plain `SimState` and its trace
is unchanged; a capped run emits `CappedSimState` (with `powerCapW`,
`capClampPct`, `capHeadroomW`, `capUnmet`).

## What Dell documents about iDRAC's cap

From the iDRAC9 User's Guide, version 3.00.00.00 (read on 2026-12-12 from a
third-party mirror; newer versions were not read):

- the power threshold limits cover AC and DC consumption; capping is a
  licensed feature;
- with the policy enabled, system performance is adjusted to keep consumption
  close to the threshold, so as not to exceed it;
- below the minimum recommended threshold, iDRAC may not hold the cap.

Dell KB 000202926 adds that the cap is on AC load and may be exceeded for a
time under high demand.

Neither says **which parts are slowed, whether fans are ever held back, how
fast it responds, or what the minimum cap is** for an R760. So the following
are this model's assumptions, not iDRAC behaviour.

## What the model does

Each tick, after the thermal clamps:

1. `P_cpu` and `P_gpu` are the thermally clamped powers times the cap clamp,
   never below their idle draw. Nothing else is multiplied.
2. Wall watts over the cap: the clamp steps down 2% a second. Once it is
   holding something back it aims 15 W under the cap.
3. It steps back up 0.2% a second only after 30 s with the wall at least 35 W
   under the cap.
4. Over the cap with everything at idle: `capUnmet`, logged once per episode
   with the excess.

| Constant | Value | Basis |
|---|---|---|
| `power_cap_step_down` | 0.02 per s | estimate |
| `power_cap_step_up` | 0.002 per s | estimate |
| `power_cap_guard_w` | 15 W | estimate |
| `power_cap_hysteresis_w` | 20 W | estimate |
| `power_cap_release_s` | 30 s | estimate |

The slow release and the guard are there because the default fan law rings:
with a fast release the cap and the fans kept each other moving, a swing of
about 100 W with a period near a minute. A sweep of 252 capped runs (three
builds, seven inlets, six cap levels, the integral and scheduled-PI fan laws,
3,600 s each) ended with no run over its cap. It was a sweep, not a proof.

Consequences to know:

- The cap never clamps the fans, but a low cap leaves less heat, so the fan
  loop can then ask for less speed than in the uncapped run.
- A cap the turbo window trips stays slightly on afterwards when the settled
  draw is inside the guard band (the guided run holds 3% at 22 °C).
- `perfLostPct` and the throttle banner stay thermal only. The cap reports
  watts; real capping steps processor power states, so performance lost is
  not linear in watts.

