# Where UPS runtime comes from (DCI-093)

Behind `RackConfig.battery_model` (`"linear"` by default) and an optional
`RackConfig.generator`. Code: `backend/app/battery.py` (pure) and the UPS block
of `engine.simulate`. Tests: `backend/tests/test_battery.py`; the units check
(`tests/test_units.py`) runs `battery.py` in quantity mode as well.

## KiBaM

Total charge Q (Ah) in two wells, available y1 (width c) and bound y2
(width 1 - c), heads h1 = y1/c, h2 = y2/(1-c). Current comes from y1 only:

    dy1/dt = -i + k (h2 - h1),   dy2/dt = -k (h2 - h1)

At constant i, with k' = k / (c (1 - c)) and y0 = y1 + y2 (Manwell and McGowan;
re-derived: d(h2 - h1)/dt = -k' (h2 - h1) + i/c, solve, integrate y1):

    y1(t) = y1 e^(-k't) + (y0 k' c - i)(1 - e^(-k't))/k' - i c (k't - 1 + e^(-k't))/k'
    y2(t) = y2 e^(-k't) + y0 (1 - c)(1 - e^(-k't)) - i (1 - c)(k't - 1 + e^(-k't))/k'

`kibam_step` is this exact update; y1 + y2 falls by exactly i t, which
`test_delivered_charge_never_exceeds_q_and_rest_never_adds_charge` checks along
with the rest step (i = 0) conserving charge.

## Constant power and the root

Per cell E = E_empty + (E_full - E_empty) h1/Q, V = E - R i, and V i = P_cell =
P_load / (eta n). So R i^2 - E i + P = 0. Delivered power V i = E i - R i^2 is a
parabola in i with its maximum E^2/(4R) at i = E/(2R): the smaller root is on
the rising side, where more current gives more power; the larger is past the
maximum, where a controller asking for more power would draw more current and
get less, an unstable operating point. The engine uses the smaller root,
written 2P/(E + sqrt(E^2 - 4RP)) to avoid cancellation. With E^2 < 4RP there is
no root: collapse. The run ends at the first of y1 <= 0 ("empty"), V < V_cut
("cutoff") or collapse.

## Constants

| Constant | Value | Basis |
|---|---|---|
| `kibam_c`, `kibam_k_per_h` | 0.43, 0.62 /h | fitted (grid search, log error) to the CSB HR1234W constant-current table to 1.70 V/cell, 10 to 90 min (2008 datasheet, mirror read 2026-12-10). RMS error 3.5%, worst 4%: 10.5 / 14.8 / 19.4 / 28.6 / 59.2 / 93.3 min against 10 / 15 / 20 / 30 / 60 / 90. The same fit gives 19.5 h at the 20 h rate to 1.75 V. |
| `r_spec_ohm_ah` | 0.0269 Ohm Ah | HR1234W "approx. 19 mOhm" per 12 V block, 8.5 Ah, six cells |
| `end_voltage_v` | 1.70 V | one of the table's end voltages; real UPSs choose their own |
| `ocv_full_v`, `ocv_empty_v` | 2.15, 1.95 V | estimates |
| `cells_per_string` | 24 | estimate, every tier; per-model string voltage not read |
| `r_aging_slope` | 2.5 | estimate: R x (1 + 2.5 (1 - capacity)); no ohmic-trend source read |

Calibration not in the fit: the datasheet's constant-power rating, 34.3 W per
cell for 15 min to 1.67 V, comes out 14.9 min (within the spec's 15%); its
73 W five-minute rating comes out 6.2 min (24% long). No APC Smart-UPS runtime
chart was read, so the spec's calibration against a UPS chart is not done;
the CSB check stands in for it.

Lithium: no fitted constants, so a lithium pack with `battery_model = "kibam"`
runs the linear model and validation rule `battery-model` says so.

## The spec's tables, with its illustrative constants

`test_the_spec_runtime_table_with_its_illustrative_constants` reproduces all
twelve rows (c 0.46, k 0.32 /h, r_spec 0.05, 1.6 x R at 0.76), at 0.5 s and
1 s steps, and `test_the_spec_rate_capacity_table` the rate table. Recovery
(`test_recovery_after_a_rest`): extra minutes 0.3, 1.3, 3.1 and 6.5 as the
spec; charge left after the second run 49, 46, 39, 35% (spec 49, 45, 38, 35:
within a point).

## On the engine's constants

The `old-batteries` case (500 Wh, 0.76, 2,000 W): the panel 13.9 min, linear
10.6 min, kinetic 4.43 min. **The spec's headline of about 1 minute does not
hold on the cited resistance**: the datasheet's cell is about half the
spec's illustrative 0.05 Ohm Ah, so the aged pack starts at 1.96 V under load,
not 1.76 V. The 4.43 min figure still depends on the estimated aging slope;
with no aging rise it is longer. Power limit for that pack: about 6.2 kW.

## Generator

`GeneratorConfig(start_s 10, crank_s 15, rest_s 15, attempts 3,
fails_first_attempts, ats_transfer_s 2, walk_in_s 5)`. A first attempt that
succeeds is ready at `start_s`; each failure cranks then rests; a later attempt
that succeeds is ready at the end of its crank (the twin's convention, so two
failures give 75 s). Failing every attempt locks out at 75 s. Ready, then the
transfer switch, then the UPS walks its input onto the generator linearly, the
battery carrying the rest. Demand = ready + transfer + walk-in / 2. Sources,
all secondary: Type 10 = power restored within 10 s (Caterpillar EP News on
NFPA 110-2016; Cummins PowerHour FAQ); three cranking periods of at most 15 s
with 15 s between (UFGS 16263A, written to NFPA 99 and 110); Kohler's manual
describes the same 75 s cycle as its default. NFPA 110 itself was not read.
`ats_transfer_s` and `walk_in_s` are estimates.

## Not modelled

Coup de fouet, temperature's short-term effect on capacity, rate-dependent end
voltage, charge acceptance beyond a cap on the available well (the charger
fills y1 up to c Q and the bound well refills by diffusion).
