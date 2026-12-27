# The rugged battery in the cold (DCI-218)

Built from `duet_claw_improvements/DCI-218-rugged-battery-in-the-cold.md`. The
model is `twinkit/battery/cold.py`, the shift `backend/app/cold_shift.py`, the
independent check `tools/rugged_cold_tables.py`.

## Model

- **Voltage.** Three cells in series. Open-circuit volts per cell from an
  eleven-point curve, 3.00 to 4.20 V (estimate). Capacity 4.764 Ah, so the
  low-rate energy is Dell's 53.5 Wh.
- **Resistance.** `R(T) = 3 R25 exp[(Ea/Rg)(1/T - 1/298.15)] + R_fix`, with
  `R25` 30 mΩ, `Ea` 35 kJ/mol, `R_fix` 20 mΩ (estimates). At -29 °C the cell
  part is 22.7 times its 25 °C value. The catalog item writes 18.76; that is an
  arithmetic slip, and its own table (2.064 Ω) uses 22.7.
- **Constant power.** `P = (Voc - I R) I`, so
  `I = (Voc - sqrt(Voc² - 4 R P)) / (2 R)`, the root that goes to 0 with `P`.
- **Which limit binds.** Collapse is at `V = Voc/2`. The cut-off is 9.0 V and
  `Voc/2` never exceeds 6.3 V, so the cut-off binds first and the most the pack
  gives is `V_cut (Voc - V_cut) / R`.
- **Heat.** `m c dT/dt = I² R + f P - G (T - Ta)`, `m c` 270 J/K, `G` 0.30 W/K,
  time constant 900 s. Unloaded: `T = Ta + (T0 - Ta) exp(-t/900)`.
- **Charging** is refused below 0 °C (Dell, both manuals).

Not modelled: capacity lost to slow diffusion in cold cells (so results are
optimistic), differences between cells, and any pack heater. No Dell page read
mentions a heater.

## Dell's figures

Both manuals: pack discharge -20 to 70 °C, charge 0 to 50 °C, at most 0.265 kg.
RA13250 environment table: operation -29 to 63 °C. Notebookcheck reports Dell's
claim of a cold boot on battery down to -20 °C. The model's boot floor for a
full pack, -21.5 °C, rests on estimated constants and is not a check of that
claim. Operation at -29 °C relies on something the model does not have, and
Dell does not say what.

## Results

The tables of the catalog item are reproduced by `GET /api/coldtables` and by
the Runge-Kutta tool, and pinned in `backend/tests/test_cold.py`.

| Ea | R25 | G | 17 W needs | 26 W needs | warm spare at 17 W |
|---|---|---|---|---|---|
| 35 | 30 | 0.30 | -27.9 | -21.5 | 2.00 h |
| 30 | 30 | 0.30 | -34.9 | -27.9 | 2.43 |
| 40 | 30 | 0.30 | -22.3 | -16.5 | 1.45 |
| 35 | 25 | 0.30 | -30.4 | -24.3 | 2.26 |
| 35 | 40 | 0.30 | -23.7 | -17.1 | 1.50 |
| 35 | 30 | 0.15 | -27.9 | -21.5 | 2.59 |
| 35 | 30 | 0.60 | -27.9 | -21.5 | 1.21 |

A mass of 0.265 kg (Dell's maximum) in place of 0.27 leaves the thresholds and
the 2.00 h unchanged.

## The full shift, which the catalog item left to the twin

Both seated packs start at 30 °C and the air is -29 °C throughout. The second
pack sits idle for hours, so it cools like any spare: the item did not allow
for that, and it decides the result. Rugged 14, pocket-warm spares:

| Where the laptop's heat goes | Interruptions | Power first lost | Delivered of 118.4 Wh |
|---|---|---|---|
| Nowhere near a pack | 2 | 10,830 s, the step outdoors | 95.2 |
| A quarter to the supplying pack (the trace) | 2 | 15,102 s, in the first outdoor stretch | 115.4 |
| A quarter to each seated pack | 0 | never | 118.4 |

The first loss comes before any swap, so the spare policy does not cause it. A
20-minute vehicle spare gives the same totals as a pocket spare. A 90-minute
spare cannot boot the dead machine: 45.9 Wh delivered in the trace's case.

The item expected the 90-minute spare to fail on the 17 W load at the handover.
In the full run the machine is already off by then.
