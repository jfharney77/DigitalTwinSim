# How hot the 64 optics run, and what the fans pay (DCI-158)

As built on 2026-12-10. Code: `backend/app/thermal.py` (pure), served at
`GET /api/thermal`; panel `frontend/src/components/ThermalPanel.tsx` on the
trace page; independent check `scripts/thermal_tables.py`; tests
`backend/tests/test_thermal.py`.

## Model

Inlet air `T_in`; fan speed `s` in (0, 1]; flow `V(s) = V_max s`; fan power
`P_f(s) = P_fmax s³` (affinity laws); `ρc_p` of air; module power `P_m`;
case-to-air resistance `R(s) = R_1 s^−n`; case limit `T_max`.

- **Port-side intake** (ports to the cold aisle): `T_c(s) = T_in + P_m R_1 s^−n`.
- **Port-side exhaust** (ports to the hot aisle): the optics breathe air the
  ASIC and board (`Q_a`), the supplies (`Q_p`) and the fans have heated:
  `T_c(s) = T_in + (Q_a + Q_p)/(ρc_p V_max s) + P_fmax s²/(ρc_p V_max) + P_m R_1 s^−n`.

## Results

1. **Intake has a closed form.** `T_c` is strictly decreasing in `s`, so the
   least speed is `s* = (P_m R_1 / (T_max − T_in))^(1/n)`, and the inlet
   ceiling is `T_max − P_m R_1` = 45 °C. Pinned against bisection at every
   0.5 K from 15 to 50 °C.
2. **Exhaust is convex with one interior minimum.** `a/s` (a > 0), `b s²`
   (b > 0) and `c s^−n` (c > 0, n > 0) are each convex on s > 0, so their sum
   is; it tends to infinity at both ends, so the slope crosses zero once, at
   `s_min`. With the inputs below `s_min ≈ 1.87`, outside the fan range, so
   `T_c` falls on (0, 1] and bisection finds the least feasible speed
   uniquely. If `s_min ≤ 1` (the slope at `s = 1` is positive:
   `2 P_fmax > (Q_a + Q_p) + n P_m R_1 ρc_p V_max`), running the fans faster
   than `s_min` heats the optics; the feasible set is `[s_lo, s_hi]` with
   `s_hi ≤ 1`, and the controller still takes `s_lo`. A test builds such a
   case (a 4 kW fan wall).
3. **Feasible set.** For each direction the speeds that keep every module
   at `T_max` form an interval, empty above the inlet ceiling (45 °C intake,
   35.3 °C exhaust). `fan_speed_for` returns its lower end or None.
4. **Energy.** Annual fan energy sums `P_fmax s_lo(T_in)³ × hours` over inlet
   bins; one 27 °C bin until DCI-079's climate bins exist.

## Inputs

| Input | Value | Basis |
|---|---|---|
| Maximum power, F | 4,987 W | Dell quick reference guide |
| Maximum power, FL | 4,207 W | Dell quick reference guide |
| Modules | 64 | Dell |
| `P_m` | 25 W | estimate (linear-drive about 16 W, retimed up to about 30 W) |
| `P_fmax` | 800 W | estimate, anchored on the 780 W F−FL gap |
| `Q_p` | 5 % of 4,987 W = 249 W | estimate |
| `Q_a` | 4,987 − 800 − 1,600 − 249 = 2,338 W | by difference |
| `V_max` | 0.30 m³/s | estimate |
| `ρc_p` | 1,168 J/(m³·K) | air at 30 °C |
| `R_1` | 1.0 K/W | estimate |
| `n` | 0.8 (0.5 laminar bound) | estimate |
| `T_max` | 70 °C | typical module case range; estimate |

No source could replace an estimate. Dell publishes no Z9964F-ON spec sheet
found (fans, airflow, operating range); the search found only the Z9864F-ON's.
Arista's 1.6T optics FAQ returned a browser challenge and Nokia's 1.6T DR8 LPO
page returned 403, so no module datasheet was read.

## Table (n = 0.8)

| T_in | Intake s, fan W | Exhaust s, fan W | Exhaust preheat |
|---|---|---|---|
| 20 °C | 0.42, 59 | 0.61, 183 | 12.9 K |
| 25 °C | 0.48, 88 | 0.70, 273 | 11.7 K |
| 27 °C | 0.51, 105 | 0.74, 325 | 11.2 K |
| 30 °C | 0.56, 137 | 0.82, 434 | 10.6 K |
| 35 °C | 0.66, 227 | 0.99, 766 | 9.7 K |
| 40 °C | 0.80, 404 | infeasible | — |
| 45 °C | 1.00, 800 | infeasible | — |

`scripts/thermal_tables.py` (a 1e-5 grid search) reproduces every cell to
0.01 in `s` and 1 W. With n = 0.5: 31 and 229 W at 27 °C, 106 and 750 W at
35 °C. Intake fans at 35 °C for 16, 20 and 30 W modules: 42, 98 and 449 W.
At 27 °C the 768 switches of the 131,072-endpoint fabric spend about
1,480 MWh a year more on fans facing the hot aisle. The liquid FL saves the
whole fan wall, 105 W at 27 °C with ports to the cold aisle; the 780 W gap
between Dell's figures is the worst case (the model's 766 W at 35 °C exhaust
sits in the 735 to 800 W band).

## Where the build differs from the spec

- **Exhaust watts are 1 to 6 W lower** (325 against 328 at 27 °C, 766 against
  772 at 35 °C). The spec computed `Q_a` with 780 W of fans subtracted while
  running an 800 W fan wall; the twin subtracts 800 W so the energy balance
  closes on Dell's 4,987 W. Ceilings (45 and 35.3 °C) are unchanged.
- **Separate endpoint.** The spec put a `thermal` block on `/api/fabric`; the
  twin serves `GET /api/thermal` so the trace response and its size budget
  are unchanged.
- **The independent script lives in the twin** (`scripts/thermal_tables.py`),
  not in `tools/`.
- **One representative cage**, one inlet bin, independent of the FL's
  coolant side, as the spec's risks say.
