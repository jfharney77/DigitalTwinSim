# When the energy pack stops covering the save (DCI-363)

The write trace has two pack states, new (800 J) and aged (70% of it), and no
clock between them. `backend/app/pack.py` puts a calendar there and asks what
one decision, the voltage the cells are charged to, does to it. It is served at
`GET /api/pack-life` and drawn on the use-case page. The write trace does not
read it; `/api/write` and both failure scenarios are byte-identical.

Two implementations compute every figure below: `backend/app/pack.py` and
`tools/pack_tables.py`, which shares no code with it.
`backend/tests/test_pack.py` compares them.

## What is Dell's, a cell maker's, and an estimate

**Dell's (PERC13 and PERC12 User's Guide, June 2025, Rev. A00, read
2026-12-18 from the third-party mirror this component already cites; the
passages on the Energy Pack were read, not the whole guide):**

- for the supercapacitor Energy Pack the Transparent Learn Cycle "is performed
  after every system cold boot (DC Cycle) operation and after every 24 hours"
  (a battery pack: every 90 days);
- its typical completion time for a supercapacitor "is within 5 to 10 minutes";
- "Virtual disks stay in the write-back mode during a TLC operation";
- during it "the Energy Pack will be discharged to calibrate and gauge the
  capacity. After the cycle is completed, the Energy Pack will charge back up
  to full capacity";
- the event "Energy pack below charge threshold": capacity under the threshold
  "may result from an energy pack learning cycle indicating it is approaching
  the end of life. Virtual drives transition to the write-through mode until
  corrected", with the action "Replace the Energy Pack";
- the configuration utility shows the pack's temperature, voltage, design
  capacity, full and remaining capacity, charge cycle count and next learn
  cycle time, as field names with no values.

Searched for in the guide's text and not found: "farad", "joule",
"capacitance" and "cells" (no match each), and any number with a unit on or
beside a line that mentions the energy pack, the supercapacitor or charging,
other than the learn-cycle periods and durations above. So no capacity, cell
count, charge voltage or threshold value was found, and the cache preservation
passage gives no save time.

So the learn period is Dell's, and the policy Dell describes is a recharge to
full. **The "just enough" policy is this twin's what-if, not something Dell
describes the H975i doing.** The fixed full-charge row is the nearest to the
guide, on the assumption that "full capacity" means the cell's rated voltage.

Not read: the Dell shop page this component cites (en-sg, 403-bdnr). To curl it
returned a script shell without the product's name; rendered in a browser it
redirected to the accessories landing page with "The page you tried cannot be
found". Two guessed Broadcom document URLs returned 404. Broadcom's SAS5132W
product brief (already cited) was fetched and searched for "capacit" and
"energy": no match.

**A cell maker's (KYOCERA AVX, SCC series datasheet TDS-SC-0001 Rev 11, read
2026-12-18).** A different maker's cell, not the H975i's:

- rated 2.7 V to 65 °C, or 2.3 V to 85 °C;
- qualification load life: 1,000 h at 65 °C and rated voltage, with capacitance
  at least 70% of specification and resistance at most 200%; cycle life test:
  500,000 cycles between rated and half-rated voltage at 25 °C;
- "the industry standard for supercapacitor end of life": resistance at 200%,
  capacitance down 30%;
- resistance typically jumps at first and then levels off (paraphrased);
- the two 100 F parts list a maximum DC resistance of 10 and 14 mΩ at 10 ms and
  12 and 18 mΩ at 5 s; the 25 part rows parsed from the datasheet go from 100 F
  to 300 F with no 150 F part;
- a chart, "Estimated Lifetime at Various Voltages", read by eye from a
  log-scale image: at rated voltage about 12 years at 40 °C, 4.2 at 50 °C, 1.55
  at 60 °C, 0.6 at 70 °C and 0.16 at 85 °C; at 40 °C about 17.5 years at 90% of
  rated voltage, 27 at 80% and 43 at 70%.

**Estimates: everything else in the reference pack.** Two 150 F, 14 mΩ cells
in series, a 2.0 V converter cut-off, 90% converter efficiency, 1,500 h to the
end of rated life at 65 °C and 2.7 V, ten years at 25 °C, ageing that doubles
per 0.2 V a cell, 20% capacitance fade and doubled resistance at the end of
rated life, and a 10% guard. The 15 W save and the 384 J arm line are the
trace's own illustrative figures (`engine.SAVE_WATTS`,
`arm_threshold_joules()`).

## The model

### Usable energy at constant power

N cells in series, each C farads and R ohms: C_s = C/N, R_s = N·R. The
converter delivers P_out at efficiency η, so the stack supplies
P_in = P_out/η. With open-circuit voltage V and current I,

    (V − I·R_s)·I = P_in        dV/dt = −I/C_s

The save runs until the converter's input U = V − I·R_s falls to V_min, or
until no real current solves the first equation (V² < 4·R_s·P_in).

Writing the first equation in U gives I = P_in/U and V = U + P_in·R_s/U, so

    dt = −C_s·(U/P_in − R_s/U)·dU
    t_run = C_s·[ (U₀² − U_end²)/(2·P_in) − R_s·ln(U₀/U_end) ]
    U₀ = (V₀ + √(V₀² − 4·R_s·P_in))/2
    U_end = max(V_min, √(R_s·P_in))

and E_use = P_out·t_run. √(R_s·P_in) is the maximum-power point; it lies above
V_min only when R_s > V_min²/P_in, 0.24 Ω for the reference pack. That is a
fade of 7.57 rated lives; while write-back is on the reference pack's fade
stays near 3.1 at most (about 116 mΩ a stack), so the converter floor ends the
run in every table below. A test covers the other branch. `pack.py` uses this
closed form. `tools/pack_tables.py` integrates dV/dt in time by classical
Runge-Kutta and finds the cut-off by bisection inside the last step.

**Lemma 1.** As R → 0, E_use → η·½·C_s·(V₀² − V_min²). Proof: U₀ → V₀,
U_end → V_min, and the logarithm term carries the factor R_s. Tested at R = 0
and R = 10⁻⁹ Ω.

### Ageing

Age is equivalent hours τ at a reference temperature and the rated voltage:

    dτ/dt = AF(T, V) = 2^((T − T_ref)/ΔT) · 2^((V − V_rated)/ΔV)
    C(τ) = C₀·(1 − a·√(τ/τ_eol))        R(τ) = R₀·(1 + b·τ/τ_eol)

Reference pack: T_ref = 65 °C, τ_eol = 1,500 h, ΔT = 40/log₂(87,600/1,500) =
6.82 °C, ΔV = 0.2 V, a = 0.2, b = 1. Cycle wear is not in the law: a daily
learn cycle for 15 years is about 5,600 cycles.

### The decision

Write-back is allowed while E_use ≥ 384 J. At each learn cycle, every 24 hours,
the controller measures C and R (exactly, in this model) and the charge
voltage is set.

- **Fixed:** always V_fix. Write-back ends at the first learn cycle with
  E_use(C, R, V_fix) < 384 J. Fixed 2.7 V is the recharge to full.
- **Just enough (what-if):** the least V* with E_use(C, R, V*) ≥ 384·(1 + g) J,
  by bisection. Write-back ends at the first learn cycle where V* would exceed
  the rated voltage.

`pack_life` steps a calendar one learn cycle at a time. The tool treats the
learn cycle as continuous: a fixed voltage's life is the fade at which it
crosses the line divided by its ageing rate, and just-enough's life is
∫ τ_eol/AF(T, V*(f)) df by Simpson's rule.

## Results, reference pack

Lives are served and shown to two decimals and never rounded a second time
(14.15 is 14.146 rounded once; one decimal taken from it would read 14.2).

Usable energy of a new pack (J), with the no-resistance limit beside it:

| Charge a cell | Usable | No resistance |
|---|---|---|
| 2.7 V | 786.6 | 849.2 |
| 2.5 V | 648.7 | 708.8 |
| 2.3 V | 521.8 | 579.1 |
| 2.1 V | 405.9 | 460.4 |

At the end of rated life and full charge: 579.7 J, 73.7% of new. The trace's
literals are 800 J and 70%; a test holds them within 3% and 5 points of the
model. A pack held at full charge at 40 °C is down to the trace's aged 560 J
after 2.54 years.

Least charge for a new pack: 2.060 V a cell with no guard, 2.130 V at 10%,
2.197 V at 20%, 2.262 V at 30%.

Years of write-back, 24-hour learn cycle (the continuous figure from the tool
in brackets):

| Pack | Fixed 2.7 V | Fixed 2.5 V | Fixed 2.3 V | Just enough, 10% guard |
|---|---|---|---|---|
| 35 °C | 11.33 (11.33) | 14.15 (14.15) | 12.64 (12.64) | 25.51 (25.51) |
| 40 °C | 6.81 (6.81) | 8.51 (8.51) | 7.60 (7.60) | 15.35 (15.34) |
| 45 °C | 4.10 (4.10) | 5.12 (5.12) | 4.57 (4.57) | 9.23 (9.23) |
| 50 °C | 2.47 (2.46) | 3.08 (3.08) | 2.75 (2.75) | 5.55 (5.55) |

At 40 °C on just enough the charge is 2.13 V new, 2.18 V after one year, 2.28 V
after five and 2.43 V after ten. It ends at 15.35 years with the pack at the
rated voltage and 422.3 J, still over the 384 J line: what ran out is the
guard.

Guard at 40 °C: no guard 21.36 years, 10% 15.35, 20% 10.96, 30% 7.75.

Best fixed voltage at 40 °C with no guard: 2.44 V on a 0.01 V grid (2.437 V by
golden-section search in the tool), 8.66 years. Held to the same 10% guard as
just-enough: 2.51 V, 6.54 years.

Learn period as a what-if, just enough at 10% guard and 40 °C: 15.35 years at
Dell's 24 hours, 15.36 weekly, 15.45 monthly, 15.71 quarterly. The longer
period reads longer because the pack sits at a stale, lower voltage, and it
pays for that out of the guard. The lowest usable energy between two learn
cycles at 50 °C is 420.5 J daily, 417.3 J weekly, 398.7 J quarterly and 375.9 J
half-yearly, which is under the 384 J arm line. With no guard even the daily
cycle dips under it (382.5 J).

Replacement forecast at 40 °C from the first two years of learn cycles: for a
pack that ages as modelled the model's date, the fitted date and the outcome
are all 15.35 years. For a pack with τ_eol = 1,000 h (half again as fast) the
model's date is still 15.35 years, the fit gives 10.23 and the outcome is
10.23. The measurements carry no noise, so the fit is exact by construction;
this shows the mechanism, not its accuracy.

## Lemma 2, in three parts

The catalog spec asked to prove or refute: life falls with temperature; for a
fixed temperature life has one best fixed voltage; and just-enough ages no
faster than any fixed policy that still has write-back.

**Temperature (proved).** AF factors into a temperature term and a voltage
term, and neither policy looks at the temperature. So every policy's fade
trajectory at T₁ is its trajectory at T₂ with time scaled by 2^((T₁−T₂)/ΔT),
and life at 40 °C is 2^(10/6.82) = 2.76 times life at 50 °C for every policy,
up to one learn cycle. Life is therefore decreasing in temperature. On a log
axis the four lines are parallel, which is why the chart uses one.

**One best fixed voltage (checked numerically, not proved).** On a 0.01 V grid
from 2.00 to 2.70 V the continuous life rises to 2.44 V and falls after it,
with no second rise. Under 2.06 V a new pack does not cover the arm line at
all.

**Just-enough against fixed voltages (true with no guard, false with one).**
With g = 0, a fixed voltage that still has write-back at fade f satisfies
V_fix ≥ V*(f), so its fade rate is at least AF(V*(f)). Both fades start at 0
and the just-enough fade obeys f′ = AF(V*(f)), so by comparison of scalar
equations the fixed pack's fade is never behind. The fixed pack dies at a fade
no larger than the one where V* reaches the rated voltage, so just-enough
outlasts it. Checked against all 71 grid voltages on the calendar: 21.36 years
against at most 8.67.

With a guard the premise fails: a fixed voltage barely over 384 J is below
V*(f), which is sized for 384·(1 + g) J. At g = 30% just-enough lasts 7.75
years and the best unguarded fixed voltage 8.66. The two tie at a guard of
26.9% (26.8% in the tool). At the spec's 10% the claim holds at every tabulated
temperature, and by the temperature result it holds at every temperature.

## The same pack on a cell maker's chart

Three points read from the KYOCERA AVX chart fix a second calibration: 12 years
at 40 °C and 2.7 V; 0.16 year at 85 °C (so ΔT = 7.22 °C); 43 years at 40 °C and
70% of rated voltage (so ΔV = 0.44 V). End of life is taken as 30% fade and
doubled resistance, the datasheet's stated industry standard; reading the
chart's lifetime as that point is this twin's interpretation. The fit runs 4 to
14% longer than the five other points read from the chart, so these lives are,
if anything, long.

| Pack | Fixed 2.7 V | Fixed 2.5 V | Fixed 2.3 V | Just enough, 10% guard |
|---|---|---|---|---|
| 35 °C | 30+ | 30+ | 19.37 | 30+ |
| 40 °C | 23.75 | 20.25 | 11.99 | 29.52 |
| 45 °C | 14.70 | 12.53 | 7.42 | 18.27 |
| 50 °C | 9.10 | 7.76 | 4.59 | 11.31 |

The two calibrations disagree on what matters:

- life at 40 °C and full charge is 23.75 years, not 6.81;
- full charge is the best fixed voltage, so there is no interior optimum;
- just-enough gains about a quarter (11.31 against 9.10 years at 50 °C), not
  more than double.

On this chart the pack does not limit a server at 40 °C under either policy.
The reference pack's headline rests on its 0.2 V doubling step and its
1,500-hour rated life, and both are estimates.

## Checks

- `backend/tests/test_pack.py`: the tables above; the lemmas; the cut-offs (a
  stack at the converter floor, a stack past the maximum-power limit, and a
  0.3 Ω stack where the maximum-power point ends the run, against a direct
  sum); the trace literals; every numeric constant has a basis, only the learn
  period is put down to Dell, and just-enough is worded as a what-if at all
  five reading levels; `/api/write` still says 800 J and 560 J.
- Against the tool: usable energy within 0.01 J on the table and 0.02 J on four
  aged or resistive packs; least voltages within 0.0001 V; fixed-voltage lives
  within 0.003 year by the same definition, and the calendar within one learn
  cycle and the two-decimal rounding of that; just-enough within 0.015 year
  (the calendar is the longer), and a weekly calendar within 0.05.
- `python3 tools/pack_tables.py` prints the tables in about 30 seconds.

## What the model leaves out

- A save in a cold server. Resistance is higher when cold and the model has one
  temperature.
- Error in the learn cycle's measurement.
- The learn cycle's own discharge. Dell's guide says write-back stays on while
  the pack is discharged for gauging; how deep that discharge goes is not
  stated and is not modelled.
- Cells in one stack ageing unequally, and balancing.
- The resistance "jump then level" the datasheet describes; here it grows
  linearly.
- Pack temperature is an input, not derived from the chassis.
- When just-enough reaches the rated voltage the pack still holds 422 J. A
  controller that then held the rated voltage would keep write-back somewhat
  longer. That extra time is not computed.

The 10% guard stands in for the first four. It is not sized against them.

## What would falsify it

- The premise of the what-if, already. Dell's guide describes a recharge to
  full capacity after each learn cycle. If the H975i never varies its charge
  voltage, only the fixed columns describe it.
- A published H975i pack capacity, cell count or charge voltage that puts a new
  pack's usable energy far from 787 J, or a save energy far from 307 J.
- Cell data showing capacitance fade that is not close to √time, or resistance
  growth far from linear over the range used (to 3.6 times new at 15 years).
- A voltage sensitivity near the KYOCERA AVX chart's 0.44 V per doubling rather
  than 0.2 V. That alone removes most of the gain, as the second table shows.
- Field data on when PERC packs are replaced. Under the reference calibration a
  full-charged pack at 40 °C loses write-back at about 7 years; under the chart
  calibration at about 24.

## Where this differs from the catalog spec

| Catalog spec | Here | Why |
|---|---|---|
| Weekly learn cycle; "the controller's real learn-cycle cadence ... unpublished" | 24 hours | Dell's guide states it. Every calendar figure moves by 0.03 year or less. |
| The controller chooses its charge voltage | Just-enough is labelled a what-if | Dell's guide: after a learn cycle the pack "will charge back up to full capacity". |
| 40 °C row 6.8 / 8.5 / 7.6 / 15.4 years | 6.81 / 8.51 / 7.60 / 15.35 | Within the spec's ±0.1 year. The last is 15.35, which is 15.3 or 15.4 depending on how it is rounded; shown as 15.35. |
| 35 °C just-enough "20 +" | 25.51 | The spec did not run that far. |
| Best fixed voltage 2.45 V, 8.7 years | 2.44 V (2.437 V), 8.66 years | Recomputed on a 0.01 V grid and by golden-section search. |
| Lemma 2: just-enough ages no faster than any fixed policy still in write-back | True with no guard; false with a guard above 26.9% | See above. The spec's own 30% row (7.8 years) is under its best fixed voltage (8.7). |
| Just-enough with a guard compared with a fixed voltage with none | Both shown; like for like the best fixed voltage is 2.51 V, 6.54 years | The spec's comparison favours the fixed voltage. |
| Tool: closed form in the R → 0 limit plus a Runge-Kutta check | Backend: exact closed form with resistance. Tool: Runge-Kutta. | The exact form exists, so the two implementations differ in method throughout. |
| Derive `PACK_NEW_J` and `PACK_AGED_FRACTION` from `pack.py`, or test them | Tested (within 3% and 5 points) | Deriving them would change `/api/write`. |
| One calibration | Two | A datasheet read today contradicts the estimated voltage step and rated life. |
| Find a Dell or Broadcom statement on the pack | Dell's guide read for the learn cycle and recharge; no capacity, cell count or voltage in it; no Broadcom document read | Two guessed Broadcom URLs were 404. A bounded attempt, not a search. |
| `DellPERC13/docs/spec_pack_ageing.md` | `DellPERC13/spec_pack_ageing.md` | Where the other components keep theirs. |
| Pack temperature from DCI-178's front-bay model | An input | Not used here. |
