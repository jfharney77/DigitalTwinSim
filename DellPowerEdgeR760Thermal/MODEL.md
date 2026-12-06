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
