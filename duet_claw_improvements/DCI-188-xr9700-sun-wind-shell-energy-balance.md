# DCI-188 Replace DellPowerEdgeXR9700's flat 8 K "sun" with an energy balance on the shell: absorbed sunlight by paint and orientation, wind-dependent convection and radiation to a sky colder than the air, a design day, and the finding that calm air (+8.3 K) matters more than the sun (+1.5 to +5.4 K) and that a dark box in still air misses the 46 °C rating by 6 K

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** XL, **Deep reasoning** (~400k to 700k tokens)
- **Added:** 2026-12-10
- **Tag:** Deep reasoning

## Summary

The XR9700 twin's one honest cost is the weather: a sealed box can only
reject heat to the outside air, so the hottest rated afternoon (46 °C, in
full sun) is the step with the least margin. Today that afternoon is
modelled as ambient + a constant `SOLAR_RISE_C = 8.0` K + 390 W x
0.05 K/W + 240 W x 0.08 K/W = 92.7 °C, headroom 2.3 K. The 8 K is labelled
illustrative and does not depend on the paint, the box's orientation, the
time of day or the wind, which are exactly the things an installer
controls or must plan for.

This item replaces the constant with a physically grounded two-node energy
balance on the shell, driven by a clear-sky design day, and calibrated so
that with no sun and a 1 m/s breeze it reproduces the twin's existing
0.05 K/W exactly. The engine's trace keeps its shape; the hot step gains a
"why" and the reader gains three sliders (paint, orientation, wind).

## The model

### Nodes and resistances

- Coolant node, temperature T_c. Heat in: the enclosure's sealed load Q
  (390 W on the hot step, from `heat_ledger`). Heat out: to the shell
  through the exchanger's internal resistance R_in (coolant to fin base,
  at full pump).
- Shell node, temperature T_s (aluminium, treated as isothermal: a 15 L
  cast box conducts far faster than its surfaces convect). Heat in: Q from
  the coolant plus absorbed sunlight q_sun. Heat out: convection from the
  finned area and long-wave radiation from the envelope.

Steady state:

    Q + q_sun = h_c(v) · A_c · (T_s − T_a) + ε σ A_r (T_s⁴ − T_sky⁴)
    T_c = T_s + Q · R_in
    T_si = T_c + Q_soc · R_plate

### Terms

- **Convection**: h_c(v) = 5.7 + 3.8 v W/m²K, v the wind speed in m/s
  (the McAdams / Watmuff flat-plate correlation used in Duffie & Beckman's
  solar engineering text; to be re-read before it goes in code). A_c is
  the effective finned area (area x fin efficiency), which the twin does
  not know and so calibrates (below).
- **Radiation**: ε = 0.9 (painted metal), A_r the outer envelope only
  (fins mostly see each other), T_sky = 0.0552 · T_a^1.5 (Swinbank's
  clear-sky correlation, kelvin): at 46 °C the sky is 41.6 °C, so even a
  shell at ambient radiates net heat out.
- **Sunlight**: q_sun = α · Σ_faces A_f · G_f(t). For each face,
  G_f = G_bn · max(0, cos θ_i) + D_h (1 + cos β)/2 + ρ_g G_h (1 − cos β)/2,
  with beam normal G_bn = 1353 · 0.7^(AM^0.678) (Meinel clear-sky), AM =
  1 / cos θ_z, D_h = 100 W/m² diffuse, ground albedo ρ_g = 0.2. Sun
  position from latitude, declination and hour angle (standard spherical
  astronomy). All of these are textbook approximations to be cited, and
  the panel must say "clear-sky estimate".
- **Design day**: T_a(t) = T_max − (DR/2)(1 − cos(2π(t − 15 h)/24)),
  T_max = 46 °C at 15:00 solar time, daily range DR = 14 K (a desert
  site). ASHRAE publishes an hourly fraction table that a later pass
  should use instead of the cosine.
- **Geometry** (illustrative, consistent with Dell's "15 litre"): envelope
  0.40 x 0.30 x 0.125 m, so two broad faces of 0.12 m², two sides of
  0.0375 m², top and bottom 0.05 m², A_r = 0.415 m². Pole-mounted,
  vertical, broad faces either east-west or north-south.
- **Site**: 33.4° N at the June solstice (declination 23.45°), a hot,
  sunny, high-sun case.

### Calibration (keeps today's numbers)

Choose R_in = 0.01 K/W, then solve for A_c such that with no sun, v =
1 m/s and T_a = 46 °C, T_c − T_a = 0.05 K/W x 390 W = 19.5 K, the
twin's existing `R_SHELL_K_PER_W`. Result: **A_c = 2.24 m²** effective
finned area, combined outer resistance 0.041 K/W. So at the reference
breeze the new model reproduces 84.7 °C silicon without sun, exactly the
old model minus its 8 K.

### Transient check

Thermal mass C ≈ 8,000 J/K (about 6 kg of aluminium shell and exchanger
plus 0.5 L of coolant, illustrative). τ = C (R_out + R_in) ≈ **407 s**.
An explicit Euler run over two design days (dt = 30 s, stable since dt ≪
τ) peaks within 3 minutes of the quasi-steady peak and within 0.05 K of
it. So the box follows the weather; the only lag that matters is the
weather's own, and the engine can stay quasi-steady per step.

## Results (scratch script, deterministic)

Peak silicon temperature over the 46 °C design day, limit 95 °C:

| Wind | Paint (α) | Broad faces N-S | Broad faces E-W | Sun's share |
|---|---|---|---|---|
| 1 m/s | white 0.25 | 85.8 °C | 86.2 °C | +1.5 K |
| 1 m/s | mid gray 0.5 | 86.9 °C | 87.7 °C | +3.0 K |
| 1 m/s | dark 0.9 | 88.8 °C | **90.1 °C** | +5.4 K |
| calm 0 | white 0.25 | 94.6 °C | 95.2 °C | +2.3 K |
| calm 0 | dark 0.9 | 99.2 °C | **101.1 °C** | +8.2 K |
| 3 m/s | dark 0.9 | 80.6 °C | 81.5 °C | +3.2 K |

Without sun at 46 °C: 92.96 °C calm, 84.70 °C at 1 m/s, 78.28 °C at 3 m/s.
So going from a 1 m/s breeze to still air costs **8.3 K**, more than the
darkest paint's sunlight at that breeze (5.4 K). The absorbed sunlight on
the E-W box peaks at 15:00 at 133 W for dark paint (the west face takes
698 W/m² while the air is at its maximum), and at 14:00 to 14:45 for the
N-S box, whose sun peaks earlier with the top face.

Hottest design-day maximum for which the peak stays under 95 °C (E-W):

| Wind | α 0.25 | α 0.5 | α 0.9 |
|---|---|---|---|
| calm | 45.8 °C | 43.5 °C | 39.9 °C |
| 1 m/s | 54.5 °C | 53.1 °C | 50.7 °C |
| 3 m/s | 61.4 °C | 60.5 °C | 59.2 °C |

Reading: in this illustrative model, Dell's 46 °C rating in full sun holds
with any paint once there is a light breeze, and holds in dead calm only
for a near-white shell. The twin's 8 K constant happens to equal the
dark-box, calm-air case (8.2 K); it should say which case it is, or be
replaced by the balance.

## Data model

- `backend/app/weather.py` (pure):
  - `DesignDay(t_max_c, daily_range_k, latitude_deg, declination_deg,
    wind_ms, diffuse_wm2, albedo)`
  - `Shell(faces: dict[str, Face], absorptance, emissivity, a_conv_m2,
    r_in_k_per_w, heat_capacity_j_per_k)`, `Face(area_m2, azimuth_deg,
    tilt_deg)`
  - `sun_position(day, solar_hour) -> (zenith, azimuth) | None`
  - `face_irradiance(day, face, solar_hour) -> W/m²`
  - `absorbed_sun_w(day, shell, solar_hour)`
  - `shell_temperature(q_w, t_a, day, shell)`: Newton iteration on the
    quartic (converges in under 10 steps from T_a + 10 K; derivative
    h_c A_c + 4εσA_r T_s³ is always positive, so the root is unique)
  - `calibrate_a_conv(r_shell_ref, q_ref, t_ref, v_ref, shell)`: bisection
  - `design_day_peak(budget, day, shell, step_minutes=15)`: the worst
    quarter-hour and its silicon temperature
- `PowerOnState` gains optional `sun_watts`, `sky_c`, `shell_c`,
  `wind_ms` and `paint` (absent on the default trace's non-sun steps).

## Algorithm for the engine

1. Build the default `DesignDay` and `Shell` (white-gray α 0.5, E-W, 1 m/s)
   and calibrate A_c once at import from today's constants.
2. `loop_point` replaces `sink = ambient + SOLAR_RISE_C` with the shell
   balance at the step's ambient and the step's solar hour; pump control
   is unchanged (it acts on R_in through the flow fraction as today).
3. `max_ambient_c` becomes a bisection on T_max with `design_day_peak`.
4. The hot step reports the peak quarter-hour; its headroom changes from
   2.3 K to the new value (7.3 K at the default), and the golden digests
   are re-recorded in one reviewed commit.
5. A `weather` scenario with paint, orientation and wind knobs replays the
   hot step only.

## Implementation steps

1. Write `DellPowerEdgeXR9700/spec_shell_balance.md` with the equations,
   the calibration, the transient bound and both tables, and an independent
   `tools/xr9700_shell_tables.py` that reproduces them.
2. Re-read and cite the convection correlation, Swinbank, Meinel and the
   ASHRAE design-day fractions; replace the cosine day if the table is
   available.
3. Write `weather.py` with tests: calibration reproduces 84.70 °C at 1 m/s
   with no sun; energy closes (in = out to 0.01 W) at every quarter-hour;
   q_sun = 0 at night; monotone in α and decreasing in v.
4. Wire into `loop_point` and `max_ambient_c`; keep `SOLAR_RISE_C` only as
   a documented legacy constant used by a regression test.
5. Scenario, knobs and copy ("clear-sky estimate; paint, orientation and
   wind are the installer's levers").

## Acceptance criteria

- Both tables above reproduced by the independent tool and pinned in tests.
- Default trace's cold start, boot and evening steps unchanged; only the
  hot step's numbers move, with a one-line note in VERIFICATION or README.
- Heat identity `shellWatts == insideWatts` still holds on every step.
- No figure presented as Dell's that is not Dell's.

## Effort estimate with reasoning

XL, deep reasoning: the physics is standard but must be cross-checked
(sun geometry sign conventions, sky temperature, calibration uniqueness,
transient stability), two tables must be reproduced independently, and
the golden digests change, which needs careful review. Expect several
hundred thousand tokens of derivation and verification.

## Risks

- Every constant here is a textbook approximation or an illustration; the
  copy must not imply this is Dell's thermal data.
- Calm-air natural convection on finned surfaces can be weaker than
  5.7 W/m²K, which would make the calm cases worse; the panel should show
  the correlation's range.
- A changed headroom on the hot step may read as a contradiction of
  Dell's rating; the copy must say the rating is Dell's and the paint and
  wind dependence is the model's.

## Status history

- 2026-12-10: Proposed (12:00 ET slot). Tables from a deterministic scratch
  script (quasi-steady at 15-minute steps, transient checked with Euler);
  all constants illustrative or textbook, none Dell's.
- 2026-12-10: Approved. John wrote "Approve all" in the channel at 03:25
  UTC on 2026-12-11, covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
