# The shell balance (DCI-188)

Built from `duet_claw_improvements/DCI-188-*.md`. Code: `backend/app/weather.py`
(pure) and `backend/app/engine.py`. Independent check:
`python3 tools/xr9700_shell_tables.py` (imports nothing from the backend).

Everything here is a textbook approximation or an illustration. None of it is
Dell thermal data. The one Dell figure is the -40 to 46 °C rating.

## Equations

Coolant node: the sealed load `Q` (390 W on the hot step) leaves through
`R_in`. Shell node: aluminium, taken as isothermal.

    Q + q_sun = h_c(v) A_c (T_s - T_a) + eps sigma A_r (T_s^4 - T_sky^4)
    T_c  = T_s + Q R_in
    T_si = T_c + Q_soc R_plate          (240 W, 0.08 K/W)

| Term | Value | Basis |
|---|---|---|
| h_c(v) | 5.7 + 3.8 v W/m²K | McAdams flat-plate wind correlation |
| T_sky | 0.0552 T_a^1.5 (kelvin) | Swinbank clear sky; 41.6 °C at 46 °C air |
| eps, A_r | 0.9, 0.415 m² | painted metal, outer envelope (illustrative) |
| beam | 1353 · 0.7^(AM^0.678), AM = 1/cos z | Meinel clear sky |
| diffuse, albedo | 100 W/m², 0.2 | illustrative |
| faces | 2 x 0.12, 2 x 0.0375, 2 x 0.05 m² | a 0.40 x 0.30 x 0.125 m, 15 L box |
| site | 33.4° N, declination 23.45° | June solstice, illustrative |
| day | 46 °C maximum, 14 K range, ASHRAE hourly profile | see below |

Each face: `G = beam max(0, cos i) + D (1 + cos tilt)/2 + rho GHI (1 - cos tilt)/2`,
`GHI = beam cos z + D`. `q_sun = alpha · sum(area · G)`; zero at night.

The pump is unchanged as a thermostat. On the sunlit step it acts on `R_in`
(standing on the shell's temperature); shaded steps keep the old
coolant-to-air resistance of 0.05 K/W.

## Calibration

`R_in = 0.01 K/W`. `A_c` is solved by bisection so that with no sun, a 1 m/s
breeze and 46 °C air the coolant sits 0.05 K/W x 390 W = 19.5 K above the
air. Result: **A_c = 2.239 m²**, and silicon 84.70 °C, the old model without
its 8 K.

## Design day

The spec proposed a cosine day and asked for ASHRAE's hourly fractions if
they could be had. They are hard-coded in EnergyPlus
(`WeatherManager.cc`, `DefaultTempRangeMult`), read on 2026-12-11, so the
engine uses them. The cosine day remains as `DesignDay(profile="cosine")`.
The two differ by at most 0.3 K in any cell below.

## Transient bound

C = 8,000 J/K (about 6 kg of aluminium and 0.5 L of coolant, illustrative);
time constant about 407 s. Explicit Euler over two design days at dt = 30 s
peaks within 0.05 K and three minutes of the quasi-steady peak, so the engine
stays quasi-steady.

## Tables (corrected model, ASHRAE day)

Peak silicon on the 46 °C design day, limit 95 °C:

| Wind | Paint (alpha) | Broad faces N-S | Broad faces E-W | Sun's share (E-W) |
|---|---|---|---|---|
| 1 m/s | white 0.25 | 86.0 | 86.3 | +1.6 K |
| 1 m/s | gray 0.5 | 87.3 | 87.9 | +3.2 K |
| 1 m/s | dark 0.9 | 89.3 | 90.4 | +5.7 K |
| calm | white 0.25 | 94.9 | 95.4 | +2.4 K |
| calm | dark 0.9 | 99.9 | 101.6 | +8.6 K |
| 3 m/s | dark 0.9 | 81.0 | 81.7 | +3.4 K |

Without sun at 46 °C: 92.96 calm, 84.70 at 1 m/s, 78.28 at 3 m/s. Losing a
1 m/s breeze costs 8.3 K, more than any paint's sunlight at that breeze.

Hottest design-day maximum that stays under 95 °C (E-W):

| Wind | white | gray | dark |
|---|---|---|---|
| calm | 45.6 | 43.3 | 39.5 |
| 1 m/s | 54.4 | 52.9 | 50.5 |
| 3 m/s | 61.3 | 60.4 | 59.0 |

## Where this differs from DCI-188

- **Ground light on the bottom face.** The spec's scratch script left it out:
  it gives 133 W for the dark box at 15:00 where the model the spec states
  gives 140 W. The west face (698 W/m²) agrees. With the term left out the
  tool reproduces every cell of both spec tables exactly (`asSpecified`).
  The twin keeps the term, because the underside of a pole-mounted box does
  see the ground. The default headroom is 7.1 K, not the spec's 7.3 K.
- **Dead calm.** The spec says the rating holds in still air "only for a
  near-white shell". Corrected, only a white box with its broad faces north
  and south holds it, by 0.1 K; white east-west is 95.4 °C.
- **The old 8 K** matched the dark box in calm air (8.6 K corrected).
- **Only the sunlit step uses the balance.** "Replaces `sink = ambient +
  SOLAR_RISE_C`" and "only the hot step's numbers move" are both met: the
  shaded steps never had that term.

## Limits

Natural convection from real finned surfaces in still air can be weaker than
5.7 W/m²K, which would make the calm cases worse. The sun is clear-sky: no
cloud, no shading, no reflections off nearby walls.
