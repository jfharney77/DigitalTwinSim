# The sealed-shell model, worked by hand

One lumped shell at temperature `T_s` in air at `T_a`. In steady state:

    P_cpu + P_backlight + P_platform + α·A_face·G  =  h·A·(T_s − T_a)  +  ε·σ·A·(T_s⁴ − T_a⁴)

Constants and their sources are in `backend/app/constants.py`; estimates are marked there and in the README.

## Geometry

The box is 301 x 208 x 29.6 mm (Dell).

    A      = 2·(0.301·0.208 + 0.301·0.0296 + 0.208·0.0296) = 0.155349 m²
    A_face = 0.301·0.208 = 0.062608 m²

## The backlight

A Lambertian panel at luminance `L` emits `π·L·A_panel` lumens. The 12-inch 16:10 panel is 0.2585 x 0.1615 m, 0.041748 m². At the 22 lm/W efficacy estimate:

    P_backlight(200 nits)   = π · 200 · 0.041748 / 22 = 1.1923 W
    P_backlight(1,200 nits) = 7.1539 W

## Readability

Ambient contrast ratio, with reflectance `R` = 0.018 and native contrast `CR` = 1,000 (both estimates):

    ACR = (L + R·E/π) / (L/CR + R·E/π)

Solving ACR = 3 for `L`: `L = 2·R·E/π / (1 − 3/CR)`. In direct sun, `E` = 100,000 lux, the glare is `R·E/π` = 572.96 nits, and `L` = 1,145.92 / 0.997 = **1,149.4 nits**, nearly all of the panel's 1,200.

## A steady state by hand: the shade stretch

Shade, `T_a` = 25 °C, breeze `h` = 15 W/m²K, no sun, screen at the 200-nit comfort floor, processor at 12 W, platform 3 W:

    heat in = 12 + 1.1923 + 3 = 16.1923 W

Heat out at a trial `T_s`:

    h·A    = 15 · 0.155349 = 2.33023 W/K
    ε·σ·A  = 0.9 · 5.670374e-8 · 0.155349 = 7.92798e-9 W/K⁴

At `T_s` = 30.0 °C (303.15 K, against 298.15 K):

    convection = 2.33023 · 5.0 = 11.6512 W
    radiation  = 7.92798e-9 · (303.15⁴ − 298.15⁴) = 7.92798e-9 · 5.4356e8 = 4.3093 W
    total      = 15.9605 W, short of 16.1923 by 0.2318 W

At `T_s` = 30.1 °C:

    convection = 2.33023 · 5.1 = 11.8842 W
    radiation  = 7.92798e-9 · 5.5470e8 = 4.3977 W
    total      = 16.2819 W, over by 0.0896 W

Interpolating linearly between the two: `T_s` = 30.0 + 0.1 · 0.2318 / (0.2318 + 0.0896) = **30.072 °C**. The engine's bisection gives 30.072 °C (convection 11.8193 W, radiation 4.3730 W); the two agree to 0.001 °C, inside the 0.1 °C the spec asks for. `tests/test_engine.py::test_model_md_hand_computed_steady_state` pins it.

## The sun stretch, and where the 8.2 W comes from

`T_a` = 35 °C, `h` = 15, face irradiance 500 W/m² (estimate), absorptance 0.8 (estimate):

    sun on the face = 0.8 · 0.062608 · 500 = 25.04 W

What the shell can shed at the 48 °C skin limit (estimate):

    convection = 2.33023 · 13 = 30.29 W
    radiation  = 7.92798e-9 · (321.15⁴ − 308.15⁴) = 12.85 W
    capacity   = 43.14 W

Less the sun (25.04 W), the platform (3 W) and the backlight at 1,149.4 nits (6.85 W):

    left for the processor = 43.14 − 25.04 − 3 − 6.85 = 8.25 W

That is the screen-first answer. Clock-first holds 12 W and leaves the backlight 43.14 − 25.04 − 3 − 12 = 3.10 W, which is 520 nits and an ACR of 1.91.

## The time constant

    τ = m·c / (h·A + 4·ε·σ·A·T_s³)

With 1.31 kg (Dell) and 900 J/(kg·K) (estimate), τ is between 3.6 and 8 minutes across the stretches. Each stretch is at least 30 minutes, more than three time constants, so the shell is within 5% of the steady state by the end of it, and the trace reports that steady state.

## The tilt at which the limit releases

Nothing binds when the shell's capacity covers the full request. In the sun stretch:

    sun allowed = 43.14 − 3 − 6.85 − 12 = 21.29 W
    on the face = 21.29 / (0.8 · 0.062608) = 425 W/m²

Sunlight on the face is `G·cos θ`, so the release angle is `arccos(425 / G)`: **64.8 degrees** for a 1,000 W/m² sun (where the trace's 500 W/m² is θ = 60 degrees) and **31.8 degrees** for a 500 W/m² sun met square-on. The engine finds it by bisection (`release_angle`). Diffuse sky light and ground reflection are left out.
