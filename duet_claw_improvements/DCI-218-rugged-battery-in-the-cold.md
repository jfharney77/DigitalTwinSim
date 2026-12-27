# DCI-218 The rugged battery in the cold, for DellProRugged14 and the Rugged 13: cell resistance that rises about 19-fold by −29 °C, a constant-power load that collapses when the pack cannot supply it, I²R self-heating and a 15-minute thermal time constant, so a cold-soaked full pack cannot deliver the 26 W boot below about −21 °C in the base case (−28 °C in the most generous row) and the hot-swap only keeps the machine on if the spare is warm

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** XL, **Deep reasoning** (~400k to 700k tokens)
- **Added:** 2026-12-11

## Summary

`DellProRugged14` treats a pack as 53.5 Wh that any load can draw down at
any rate. That is right on a mild day and wrong in the cold, which is
exactly where rugged laptops are sold: StorageReview reports the new Dell
Pro Rugged 13 Extreme as operating from **−29 °C** (DCI-217). A Li-ion
cell's internal resistance rises steeply as it cools, a laptop draws
constant *power* (so a sagging voltage pulls more current, which sags it
further), and the pack warms itself by I²R. Those three facts decide
whether the twin's hero claim, "the machine never turns off", survives a
winter shift.

This item builds that model once, in `twinkit`, and applies it to the
Rugged 14 shift and the Rugged 13. Headline results with the base-case
estimates below (every constant is labelled):

| Pack temperature | Pack resistance | Most power at full charge | at 50 % | at 20 % |
|---|---|---|---|---|
| 25 °C | 0.110 Ω | 294.5 W | 181.6 W | 135.0 W |
| 0 °C | 0.348 Ω | 93.2 W | 57.5 W | 42.7 W |
| −10 °C | 0.609 Ω | 53.2 W | 32.8 W | 24.4 W |
| −20 °C | 1.127 Ω | 28.7 W | 17.7 W | 13.2 W |
| −29 °C | 2.064 Ω | **15.7 W** | 9.7 W | 7.2 W |

- A **cold-soaked full pack at −29 °C cannot boot** (26 W needs the pack
  at −21.5 °C or warmer) **or run outdoors** (17 W needs −27.9 °C). In the
  cab (8.5 W) it runs 4.91 h and delivers 41.8 of 53.5 Wh before the
  voltage limit, 5.43 h and 46.1 Wh if a quarter of the laptop's own heat
  reaches the pack.
- **A warm spare works.** A pack taken from an inner pocket at 30 °C into
  −29 °C carries the 17 W outdoor load for **2.00 h** (34.0 Wh) with no
  heat from the laptop and 2.71 h (46.0 Wh) with a quarter of it, against
  3.06 h at 25 °C.
- **A spare left in the vehicle stops being useful fast.** Unloaded, a 30
  °C pack in −29 °C air cools with a 15-minute time constant: it can no
  longer boot the machine after **31 minutes** and can no longer carry the
  outdoor load after **59 minutes**.
- The boot threshold is above −29 °C in **every** row of the sensitivity
  table (−27.9 °C in the most generous), so Dell's −29 °C rating implies
  something this model leaves out (a pack heater, a lower-power boot path,
  cells specified for cold, or a start from warm). The twin must say that
  plainly and not invent which one.

## Motivation

The hot-swap is the Rugged 14 twin's whole argument, and the cold is where
field crews most need it. Today the twin cannot show the most common
winter failure (a spare that was carried cold), and its pack ledger would
cheerfully deliver 53.5 Wh at −29 °C. A physically grounded pack model is
also reusable: PhysicsClient's laptops (DCI-063 ages packs but never
cools them), DCI-212's Pro Max 18 Plus and the Pro Rugged 13 (DCI-217) all
need the same three effects.

## Current state

- `DellProRugged14/backend/app/engine.py` (`add-ai-factory-twins`
  `5a22ed8`): `PACK_WH_FULL` 53.5; loads boot 26 W for 25 s, cab 8.5 W,
  outdoors 17 W (illustrative); ledger subtracts watt-hours from the
  feeding bay with no voltage, current or temperature.
- `twinkit/` has no battery module; DCI-063 (Approved) models calendar and
  cycle ageing with Arrhenius in temperature but no discharge physics;
  DCI-093 (Approved) models UPS discharge in PhysicsRackPower.
- Nothing on either branch models cold discharge, constant-power
  collapse, self-heating or a charge lockout.

## Proposed design

### Model

A pack of `S = 3` cells in series (Dell: 3-cell, 53.5 Wh).

**Open-circuit voltage.** `V_oc(z) = S · OCV(z)` with a per-cell NMC
table (estimate, to be replaced by a cited curve): 3.00, 3.45, 3.55,
3.62, 3.68, 3.74, 3.82, 3.90, 3.99, 4.08, 4.20 V at state of charge
`z = 0, 0.1, …, 1`, linear between points. Capacity `Q` is set so the
low-rate energy at 25 °C equals Dell's 53.5 Wh: `Q = 53.5 / (S · ∫OCV dz)
= 4.764 Ah` (mean 3.743 V a cell).

**Resistance.** `R(T) = S · R25 · exp[(Ea / Rg)(1/T − 1/298.15 K)] +
R_fix`, base case `R25 = 30 mΩ` a cell, `Ea = 35 kJ/mol`, `R_fix = 20
mΩ` (contacts, fuse, protection FETs). Ratio at −29 °C: `exp(4,209.8 ×
0.000742) = 18.76` for the cells.

**Constant-power load.** The system asks for power `P`. With terminal
voltage `V = V_oc − I R` and `P = V I`:

```
I = (V_oc − sqrt(V_oc² − 4 R P)) / (2 R)       (the stable root)
```

No real current exists when `V_oc² < 4 R P` (**collapse**). The pack
protection cuts off at `V_cut = S × 3.0 V = 9.0 V` (estimate), which binds
before collapse because `V_cut > V_oc / 2` everywhere on the table. So
the most power the pack can give is

```
P_avail(T, z) = V_cut · (V_oc(z) − V_cut) / R(T)
```

(the first table above), and the threshold temperature for a load `P` at
charge `z` is the root of `P_avail(T, z) = P`, found by bisection.

**Heat.** One lumped node: `m c dT/dt = I² R + f P − G (T − T_a)` with
`m = 0.27 kg`, `c = 1,000 J/kg·K`, `G = 0.30 W/K` to ambient through the
chassis, and `f` the share of the laptop's own dissipation that reaches
the pack (0 and 0.25 shown). Time constant `τ = m c / G = 900 s`. An
unloaded spare cools as `T(t) = T_a + (T_0 − T_a) e^{−t/τ}`, so the time
to fall to a threshold `T*` is `τ ln[(T_0 − T_a) / (T* − T_a)]`: 31.0
min to −21.5 °C and 59.1 min to −27.9 °C from 30 °C in −29 °C air.

**Charge lockout.** Charging below a pack temperature `T_chg` (0 °C,
estimate; commonly cited to avoid lithium plating) is refused; the
ledger records "charge refused, pack too cold" instead of adding energy.
Dell's own figure, if its manual gives one, replaces the estimate.

### Data model

`twinkit/battery/cold.py`:

```python
@dataclass(frozen=True)
class PackModel:
    cells_series: int = 3
    capacity_ah: float          # derived from the nameplate Wh
    ocv_table: tuple[float, ...]
    r25_cell_ohm: float = 0.030
    ea_j_per_mol: float = 35_000
    r_fixed_ohm: float = 0.020
    v_cut_cell: float = 3.0
    mass_kg: float = 0.27
    heat_capacity: float = 1000.0
    g_to_ambient: float = 0.30
    t_charge_min_c: float = 0.0
    provenance: dict[str, str]  # each constant: "Dell", "datasheet", "estimate"

@dataclass
class PackState:
    soc: float
    temp_c: float

def p_avail(model, state) -> float
def threshold_temp(model, power_w, soc) -> float
def step(model, state, power_w, ambient_c, f, dt_s) -> tuple[PackState, StepResult]
# StepResult: current_a, terminal_v, heat_w, delivered_wh, limit ("", "cutoff", "collapse")
```

### Algorithm

Explicit Euler with `dt = 1 s` for the trace (the result moves by under 0.01
% against `dt = 0.1 s`: 1.99956 h against 1.99972 h for the warm spare),
the current from the closed-form root each step, stop at the first
`cutoff` or `collapse`. An independent RK4 integrator in
`tools/rugged_cold_tables.py` regenerates every table to 0.01 h and
0.1 Wh; `P_avail` and the cooling times are checked against their closed
forms.

### Results to pin (base case)

Cold-soaked full pack, pack starts at ambient:

| Ambient | 8.5 W, f 0 | 8.5 W, f 0.25 | 17 W, f 0 | 17 W, f 0.25 | 26 W, f 0 |
|---|---|---|---|---|---|
| 25 °C | 6.21 h, 52.8 Wh | 6.23 h, 52.9 Wh | 3.06 h, 52.1 Wh | 3.09 h, 52.6 Wh | 1.98 h, 51.4 Wh |
| 0 °C | 6.03 h, 51.3 | 6.11 h, 51.9 | 2.91 h, 49.5 | 3.02 h, 51.3 | 1.85 h, 48.1 |
| −10 °C | 5.85 h, 49.7 | 5.99 h, 50.9 | 2.77 h, 47.1 | 2.94 h, 50.0 | 1.75 h, 45.5 |
| −20 °C | 5.52 h, 46.9 | 5.77 h, 49.0 | 2.56 h, 43.6 | 2.82 h, 48.0 | 1.58 h, 41.0 |
| −29 °C | 4.91 h, 41.8 | 5.43 h, 46.1 | **will not start** | **will not start** | **collapses** |

Warm spare (30 °C) into −29 °C: 8.5 W 4.96 h / 5.47 h (f 0 / 0.25); 17 W
2.00 h / 2.71 h.

Warming at the cab load first (a machine already running, for example
from the other bay): a cold-soaked full pack at −29 °C reaches `P_avail ≥
17 W` after 6.9 min at 8.5 W with f 0 and 1.8 min with f 0.25, because the
17 W threshold (−27.9 °C) sits just above the ambient. It never reaches
the 26 W boot capability this way: the most it offers on the way down is
17.8 W (f 0) and 25.3 W (f 0.25), because its charge falls as it warms.

### Sensitivity (the unknowns)

| Ea | R25 a cell | G | 17 W needs | 26 W needs | warm spare at 17 W |
|---|---|---|---|---|---|
| 35 kJ/mol | 30 mΩ | 0.30 W/K | −27.9 °C | −21.5 °C | 2.00 h |
| 30 | 30 | 0.30 | −34.9 | −27.9 | 2.43 |
| 40 | 30 | 0.30 | −22.3 | −16.5 | 1.45 |
| 35 | 25 | 0.30 | −30.4 | −24.3 | 2.26 |
| 35 | 40 | 0.30 | −23.7 | −17.1 | 1.50 |
| 35 | 30 | 0.15 | −27.9 | −21.5 | 2.59 |
| 35 | 30 | 0.60 | −27.9 | −21.5 | 1.21 |

The 17 W verdict at −29 °C flips with the constants; the boot verdict and
"a warm spare runs 1.2 to 2.6 h, not 3" do not.

### What the twin shows

- A **`cold-shift` scenario** in `DellProRugged14`: the same schedule at
  −29 °C with three spare policies (pocket-warm, vehicle for 20 min,
  vehicle for 90 min), starting with both seated packs warm from the cab
  (a cold-soaked machine would not boot at all). The 90-minute spare
  (−28.9 °C) cannot take the 17 W outdoor load at the handover itself, so
  `powerInterruptions` reads 1 there; the 20-minute spare (−13.5 °C) and
  the pocket spare can. How far each gets after that, and whether the
  shift needs a third spare in the cold, is for the twin's full run to
  report: a pack in −29 °C air delivers 34 to 46 Wh at 17 W, not the
  50 Wh the mild shift draws from pack B, so the mild schedule should
  not be assumed to hold.
- Per-bay temperature and `P_avail` as new trace fields, a thermometer on
  each bay in `PowerMapView`, and the boot threshold drawn as a line.
- The Rugged 13 (DCI-217) uses the same model with its own loads.

## Implementation steps

1. Read the Rugged 14 and Rugged 13 owner's manuals for battery
   operating and charging temperature ranges and any heater; record in
   `sources.json`. Replace estimates where Dell gives figures.
2. Write `DellProRugged14/spec_cold.md` with the derivations above
   (root choice, `V_cut > V_oc/2` so cutoff binds first, the cooling
   closed form) and the sensitivity table.
3. Write `twinkit/battery/cold.py` and `tools/rugged_cold_tables.py`
   (RK4), with pytests pinning both results tables and the sensitivity
   table to the stated rounding.
4. Thread `PackState` through the Rugged 14 ledger behind a `climate`
   parameter (default `mild` keeps today's trace byte for byte), then
   the `cold-shift` scenario, UI thermometers and the threshold line.
5. Tour beat: "the spare in the truck" with the question before it.

## Acceptance criteria

- Default trace unchanged (golden digest).
- Every table in this spec is reproduced by the twin and by the
  independent RK4 tool within the stated rounding.
- No pack ever delivers power above `P_avail`; no charge is accepted
  below `T_chg`; the per-pack energy ledger still closes.
- Every constant shows its provenance; the copy states that Dell's −29
  °C rating relies on something outside the model and does not name it
  unless Dell does.

## Effort estimate with reasoning

XL, deep reasoning: the electrochemistry is simplified on purpose, and
the work is in making it honest: choosing a defensible OCV curve and
activation energy from the literature, proving the cutoff-before-collapse
condition, building an independent integrator, sweeping the unknowns and
writing a scenario whose verdicts survive the sweep. About 3 to 4 days of
design and verification plus the manual reading, with long token-heavy
derivation and checking passes.

## Risks

- Real cells lose available capacity in the cold through diffusion as
  well as resistance; a single Arrhenius resistance understates that and
  makes the cold tables optimistic. Say so on the page.
- The pack's thermal path depends on the chassis; `G` and `f` are guesses
  and move the warm-spare runtime by a factor of two (table above).
- Dell may fit a pack heater; if the manual says so, model it rather than
  leave the boot verdict standing.

## Status history

- 2026-12-11: Proposed (12:00 ET slot). `DellProRugged14` README and
  `engine.py` read on `add-ai-factory-twins` 5a22ed8; −29 °C from
  StorageReview's report of the Rugged 13 Extreme (read 2026-12-11). Every
  table from a deterministic scratch script (Euler, 1 s; checked at 0.1 s).
  First cold-weather item in the catalog.
- 2026-12-11: Approved. John wrote "approve all new features" in the
  channel at 04:17 UTC on 2026-12-12, covering every item then marked
  Proposed; priority unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
