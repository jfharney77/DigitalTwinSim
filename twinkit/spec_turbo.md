# twinkit.turbo: the turbo budget, the heatsink and the rail (DCI-173)

One processor, the Core Ultra 9 285K, in three boxes. `twinkit/turbo.py` is
the model, `twinkit/tests/test_turbo.py` holds it to the closed forms, and
`tools/turbo_tables.py` recomputes the tables below without importing it.

## Sourced and estimated

| Input | Value | Where it comes from |
|---|---|---|
| Processor base power, PL1 | 125 W | Intel product brief and ARK for the 285K |
| Maximum turbo power, PL2 | 250 W | Intel product brief and ARK |
| PL1 recommended equal to base power; PL2; Tau as the averaging constant of PL1's exponentially weighted moving average | definition | Intel, Core Ultra 200S datasheet volume 1, "Package Power Control" (edc.intel.com, read 2026-12-11 through a summarising fetcher) |
| Maximum junction temperature | 105 C | Intel ARK |
| Tau | 56 s | estimate. No default for this processor was found: the datasheet's Tau page defines it and gives no number in the part that could be read, and the volume 1 PDF answered 403 |
| Idle package power | 10 W | estimate |
| R_jc, junction to heatsink | 0.15 K/W | estimate |
| Heatsink heat capacity | 360 to 1,200 J/K | estimate |
| Heatsink to air, R_ha | from the cooler's name | modelling choice, below |
| Regulator efficiency | 0.90 | estimate |
| Leakage constants (15 W at 60 C, e-fold 40 K) | sensitivity only | guesses; off in every trace |

## Model

State: the running average `Pbar` and the heatsink temperature `T_h`.

    L_turbo   = PL2
    L_budget  = PL1 if Pbar >= PL1 else PL2
    L_thermal = (Tj_max - T_h) / R_jc
    L_rail    = I_rail * 12 * eta
    P = min(demand, L_turbo, L_budget, L_thermal, L_rail)

    tau * dPbar/dt = P - Pbar
    C_h * dT_h/dt  = P - (T_h - T_in) / R_ha
    T_j = T_h + P * R_jc

A cooler sold as "X W" is read as holding the junction at 105 C with 35 C air
at X watts: `R_ha = (Tj_max - 35 - X * R_jc) / X`. That fixes its steady state
at its own name, which is circular; a published thermal resistance should
replace it.

## Closed forms

    turbo length        t_b  = tau * ln((Pb - P0) / (Pb - PL1))
    after an idle gap   Pbar = Pidle + (PL1 - Pidle) * exp(-g / tau)
    to the junction     t_th = R_ha C_h * ln((T_ss - T_h0) / (T_ss - (Tj_max - P R_jc))),  T_ss = T_in + P R_ha
    sustained           min(PL1, (Tj_max - T_in) / (R_jc + R_ha), L_rail)

With tau = 56 s and idle 10 W: 250 W lasts 36.53 s, 194.4 W (one 18 A rail)
lasts 54.72 s. After a 30 s pause the average is 77.3 W and the next 250 W
burst lasts 18.1 s; after 60 s, 49.4 W and 26.5 s.

## Coolers

| Cooler | R_ha (K/W) | C_h (J/K) | R_ha C_h (s) |
|---|---|---|---|
| Slim 65 W | 0.927 | 360 | 334 |
| Slim 125 W | 0.410 | 550 | 226 |
| 7 R1 1U | 0.410 | 450 | 184 |
| Tower T2, 250 W class | 0.130 | 1,200 | 156 |

## Boxes, all-core from idle with 35 C air

| Box | Limiters in order | At 600 s |
|---|---|---|
| Tower T2, PL1 = PL2 = 250 W | turbo | 250 W, Tj 104 C |
| Tower T2, 125 / 250 | turbo, budget at 36.5 s | 125 W, Tj 70 C |
| 7 R1 1U | turbo, budget at 36.5 s | 125 W, Tj 104 C |
| Slim 125 W cooler | turbo, budget at 36.5 s | 125 W, Tj 102 C |
| Slim 125 W, one 18 A rail | rail 194.4 W, budget at 54.7 s | 125 W |
| Slim 65 W cooler | turbo, budget at 36.5 s, thermal at 122.2 s | 65 W, Tj 105 C |
| Slim 65 W, one 18 A rail | rail, budget at 54.7 s, thermal at 129.1 s | 65 W |

Two readings of the 65 W row. The heatsink takes over at 122 s while the
package still draws 125 W; the watts then fall towards 65 W with a time
constant near 46 s (98 W at 150 s, 70 W at 240 s), so "65 W after two
minutes" is where it is heading, not where it is at 122 s. And the budget
beats the heatsink to the first handover by 0.4 s (36.5 s against 36.9 s),
which is inside the uncertainty of every estimate above.

## Leakage, as a sensitivity

`P_leak(T) = 15 W * exp((T - 60) / 40)` gives about 46 W at 105 C and a loop
gain `(R_jc + R_ha) dP_leak/dT` of 1.24 on the 65 W cooler, leaving about
19 W of switching power. The constants are guesses, so leakage is off and no
page states a clock from it.

## Clock

With leakage off, `f / f_turbo ~ (P / P_turbo)^(1/3)`: 0.79 at 125 W, 0.64 at
65 W. An estimate.
