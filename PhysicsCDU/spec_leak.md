# PhysicsCDU: a slow leak found from the expansion tank's pressure (DCI-123)

A sealed coolant loop keeps its pressure with an expansion tank: a gas
cushion that the coolant squeezes as it warms. Lose coolant and the
cushion grows and the pressure falls. But the coolant also grows by about
0.10 L per kelvin, and the cushion's own temperature follows the room, so
load and weather move the pressure as much as a weeping fitting does. This
is the arithmetic of reading the tank as a ledger, four detectors that
correct for more and more of it, and seeded tables of what each can see.

Code: `backend/app/inventory.py` (pure). Tables: `scripts/cdu_leak_tables.py`
(`--write`, about 20 minutes) into `backend/tests/leak_tables.json` and
`inventory.THRESHOLDS_L` / `THRESHOLDS_REALISTIC_L`. Tests:
`backend/tests/test_inventory.py`. Page: `#leak` (`POST/GET /api/leak`).
It runs on its own one-minute clock over days; the 1 s engine, its traces
and its digests are untouched.

**Every tank, alarm and sensor figure is an estimate.** Dell publishes no
expansion-tank, precharge, alarm or sensor data for the C7000 CDU or the
IRC (`INVENTORY_CONSTANTS`, `GET /api/leak/constants`, all labelled). The
coolant's density, and so its expansion, comes from Dow's 30 % propylene
glycol table in `twinkit/fluids.py`, the same table the 1 s engine reads.

## 1. The tank

The coolant's mass `m` is fixed at fill (200 L at 20 °C). At mean
temperature `T_m` it occupies `V_L(T_m) = m/ρ(T_m)`. The rigid loop
(pipes, manifolds, plates) holds `V_rigid`; the rest sits in the tank,
under gas at the tank's temperature `T_g` (the room, not the coolant):

    V_liquid,tank = V_L(T_m) − V_leaked − V_rigid
    V_gas         = V_t − V_liquid,tank
    P             = nR·(T_g + 273.15) / V_gas            (absolute)
    dV/dP         = nRT / P²

Tank 12 L precharged to 1.0 bar(g) in a 24 °C room, filled with 20 °C
coolant to 1.5 bar(g). Mean coolant = 32 °C supply + 0.55 × the loop rise
(220 kW / 22.64 kW/K = 9.72 K at full load). The engine and the spec agree
on every figure:

| State | Mean coolant | Pressure | Liquid in tank | dV/dP |
|---|---|---|---|---|
| Cold, 24 °C | 24.00 °C | 1.596 bar(g) | 2.743 L | 3.547 L/bar |
| Idle (8 %) | 32.43 °C | 1.845 bar(g) | 3.548 L | 2.957 L/bar |
| Full (220 kW) | 37.34 °C | 2.027 bar(g) | 4.054 L | 2.614 L/bar |

One kelvin of gas moves the full-load pressure 0.0102 bar, which is what
27 mL of lost coolant does.

With hose compliance `c` (the realistic bench, an estimated 0.05 L/bar)
the rigid volume becomes `V_rigid + c(P − P_fill)` and `P` is the positive
root of `cP² + (g₀ − cP_fill)P − nRT = 0`, `g₀` the gas volume with rigid
hoses.

## 2. The leak, and when it becomes a fault

A pinhole of diameter `d`, discharge coefficient 0.6, at gauge pressure
`p`: `q = C_d·(πd²/4)·√(2p/ρ)`. At 2.0 bar(g) and Dow's ρ at 32 °C
(1022 kg/m³): 0.02 mm 0.224 mL/min, 0.05 mm 1.40, 0.1 mm 5.59, 0.2 mm 22.4.
*The spec prints 0.225 / 1.41 / 5.62 / 22.5: its density was about
1010 kg/m³. With 1010 the formula gives its figures to 0.3 %.* In the
bench the rate falls as `√(p/2 bar)` as the tank empties.

Low-pressure alarm at an estimated 1.2 bar(g), which leaves 1.084 L in the
tank. The margin to it is 2.969 L at full load but only 1.658 L cold:
shutting down contracts the coolant by 1.31 L, so **a leak trips first on
the next cold restart**.

| Leak (start) | Hours to cold-restart trip | Hours to full-load trip |
|---|---|---|
| 0.2 mL/min | 138 | 247 |
| 1.4 mL/min | 19.7 | 35.3 |
| 5.6 mL/min | 4.9 | 8.8 |
| 22.5 mL/min | 1.23 | 2.20 |

(At the constant starting rate, so short. On the default bench the 0.2
mL/min leak, slowing as √p, takes 150 h and 286 h.)

## 3. Four detectors

Each estimates the lost volume from measurements,

    leaked_est = V_L(T̂_m) − V_rigid − (V_t − nR(T̂_g + 273.15)/P_meas),
    T̂_m = T_s + f̂·(T_r − T_s),

and differs in what it measures:

| Detector | Mean coolant | Gas temperature | Split f̂ |
|---|---|---|---|
| A: pressure only | fixed mid value | fill room | — |
| B: coolant mid-point | measured supply and return | fill room | 0.5 |
| C: plus gas temperature | measured | measured | 0.5 |
| D: calibrated split | measured | measured | learned |

A wrong split costs `β·V·(f − f̂)·Δrise` of apparent leak on every load
step (0.10 L/K × 0.05 × 9.7 K ≈ 50 mL at f̂ = 0.5 against the true 0.55).
D learns `f̂` by regressing B-with-gas's residual on the measured rise over
a leak-free week: slope/(β·V) is the correction. On seed 1 it learns
0.551.

The alarm statistic is the last hour's mean estimate minus the mean of
the 24 hours that ended an hour before that hour began. A leak `q`
running long enough adds `q × 810 min` to it (the distance between the
windows' centres), so **the slowest leak a threshold `h` can see is
`h/810`**, and D's alarm saturates at that lag.

## 4. Seeded tables

Method (the spec's): one-minute steps; jobs at 8, 60, 90 and 100 %
utilisation with probabilities 0.15, 0.2, 0.3, 0.35 and exponential
durations of mean 3 h; the room ±1 K a day; sensors σ 0.003 bar, 0.05 K
on coolant, 0.1 K on the tank. `h` is the median of eight seeded leak-free
years' maxima (seeds 1 to 8). Delays are over 20 seeded leaks (seeds 101
to 120) started at a random minute on day 4, capped at 14 days. The
generator is xorshift64* with Box–Muller normals (`inventory.Rng`), not
the spec's, so the seeds differ.

**Ideal** (the truth is the detectors' own model):

| Detector | σ | h | h/810 | 0.2 mL/min | 1.4 | 5.6 | 22.5 |
|---|---|---|---|---|---|---|---|
| A | 174.9 mL | 526.2 mL | 0.650 mL/min | 42.9 h median, 146.8 h worst | 6.12 h | 2.25 h | 0.92 h |
| B | 26.6 mL | 76.0 mL | 0.094 | 6.91 h | 1.40 h | 0.63 h | 0.30 h |
| C | 18.8 mL | 49.7 mL | 0.061 | 4.05 h | 1.11 h | 0.55 h | 0.27 h |
| D | 9.3 mL | 5.58 mL | 0.0069 | 0.93 h | 0.35 h | 0.17 h | 0.08 h |

Against the spec (A 530 / B 75 / C 50 / D 5.4 mL; delays 55, 7.0, 2.0,
0.90 h for A and 0.91, 0.35, 0.20, 0.10 h for D): every threshold is
within 3.3 %, and σ within 1 %. Delays are within the spec's ±10 % for
most cells but not all: A's 0.2 mL/min median is 42.9 h against 55 h
(which the spec itself calls luck: the rate is under A's own minimum, and
an alarm comes when a load swing lines up with the leak), and the fast-leak
cells for D are 5 and 10 minutes against 6 and 12, a minute's resolution.
`test_the_ideal_table_is_near_the_specs` holds them to 25 % or two minutes.

**Realistic** (the truth adds 0.05 L/bar hose compliance, a 35 s transit
lag in the mean temperature, 0.1 %/year pressure-sensor drift and 0.15 L
of post-fill degassing with a 48 h time constant; thresholds from
leak-free years after a three-day commissioning hold):

| Detector | σ | h | h/810 | 0.2 mL/min | 1.4 | 5.6 | 22.5 |
|---|---|---|---|---|---|---|---|
| A | 172.1 mL | 517.7 mL | 0.639 mL/min | 42.9 h, 146.8 h worst | 6.10 h | 2.25 h | 0.92 h |
| B | 26.4 mL | 67.5 mL | 0.083 | 5.29 h | 1.12 h | 0.56 h | 0.27 h |
| C | 18.3 mL | 41.6 mL | 0.051 | 3.16 h | 0.91 h | 0.45 h | 0.22 h |
| D | 13.2 mL | 14.9 mL | 0.018 | 0.93 h, 1.88 h worst | 0.34 h | 0.16 h | 0.07 h |

The four terms the spec asked for cost D most: its threshold nearly
triples (the transit lag puts a short transient into every load step,
and compliance changes the gain the detector assumes), and its slowest
visible leak goes from 0.007 to 0.018 mL/min. Its median delays barely
move. B and C come out slightly *better* (thresholds 11 % and 16 %
lower). Compliance, which lowers the pressure swing per litre, is the
likely reason; the tables do not separate it from the other three terms.

**Ordering.** Thresholds, σ, minimum rates and median delays fall A > B >
C > D at every rate in both modes. The spec asked for the ordering "on
every seed": that is false for fast leaks. A is last on every seed, but at
22.5 mL/min B, C and D alarm minutes apart and on 1 seed of 20 a load step
hands one of them the lead (`test_a_fast_leak_re_runs_to_the_table`, which
also re-runs the 22.5 mL/min column exactly).

## 5. The bench

`GET /api/leak` is the default request: seed 1, 0.2 mL/min from hour 80,
16 days. D flags it 1.08 h after it starts; C at 4.2 h, B at 5.8 h; A not
until 132 h. Nothing false-alarms before the leak. The cold-restart margin
reaches zero 150 h after the leak begins and the full-load margin 286 h
after it: the order the margins table predicts. With the realistic truth
(and its own thresholds) D flags it at 1.2 h and C false-alarms once at
hour 77, before the leak. The page draws the statistic against each
threshold, the tank against the alarm line, and the three margins. It is
not a graded lab: the lab framework grades an engine Scenario, and this
runs on a different clock.

## 6. What it leaves out

- The gas is ideal and does not dissolve; the degassing term is a fixed
  0.15 L with a time constant, not a solubility model.
- One room temperature for the tank, no sun on it, no altitude.
- The leak is a pinhole into air; a leak into a drip tray with a moisture
  sensor (Dell's headline IRC response) is the fast path and is not here.
- The loads are a synthetic job mix, not a measured hall.
