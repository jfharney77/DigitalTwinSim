# Suction pressure, NPSH and sub-atmospheric high points (DCI-318)

Will the CDU's pumps cavitate? This document derives what `backend/app/npsh.py`
computes, proves the two monotonicity results the tests rely on, and lists
where the DCI-318 spec's figures did not survive the twin's own numbers or a
source. Every table between `<!-- table:... -->` markers is written by
`tools/cdu_npsh_tables.py`, an implementation that shares no code with the
backend (Antoine where the backend interpolates NIST's rows, linear where it
uses a Lagrange polynomial on Dow's densities, scans and Euler steps where it
has closed forms). `backend/tests/test_npsh.py` compares the two and fails if
a table here drifts:

    python3 tools/cdu_npsh_tables.py --check
    python3 tools/cdu_npsh_tables.py --write

Dell publishes no C7000 pump curve, suction pressure, expansion tank or vent.
Every pump, tank, strainer, vent and membrane figure below is an estimate.
What is claimed is the mechanism and the order of the terms. Read from
sources: the standard atmosphere, water's vapour pressure, the coolant's
density and composition, the definition of NPSH3, the Hydraulic Institute's
margin ratios, and the shape of one maker's measured NPSH curve.

## 1. The loop and where its pressure is fixed

The loop, in the order the coolant meets it: pumps, exchanger and CDU piping,
supply manifold, tray banks, return manifold, strainer, suction pipe, pumps.
The strainer model (TI-045) already gives three pressure drops, all as flow
squared: the strainer (10 kPa clean at 340 L/min, times a load multiplier
`m`), the exchanger and piping (50 kPa), and the rack (50 kPa per branch at
60 L/min, 64 kPa with five banks). Their sum is the pump head, 124.2 kPa on
the standard build. This item adds no second strainer and no second head: it
reads those. The spec's 5 kPa of suction pipe is taken out of the 50 kPa, not
added to the loop.

A closed loop of liquid has no absolute pressure of its own. The expansion
tank sets it, at the one point where the tank joins (the point of no
pressure change): the gas in the tank is the only compressible thing in the
loop, so starting or stopping the pumps cannot change the pressure there.
Everywhere else the pressure is the tee's, plus or minus friction and
height.

## 2. NPSH available

With the tee at the pump suction, upstream of the strainer:

    p_suction = p_atm(h) + p_tank,g − Δp_strainer − Δp_pipe
    NPSHa     = (p_suction − p_v(T_return)) / (ρ g)

**Atmosphere.** `p_atm(h) = 101.325 (1 − 2.25577e-5 h)^5.25588` kPa
(`twinkit.air`): 101.3 kPa at sea level, 83.5 at 1,600 m, 70.1 at 3,000 m.

**Vapour pressure.** Water's is NIST's saturation table, 10 to 100 °C in 5 K
steps, with ln p linear in 1/T between rows; the tool uses the Antoine
equation and the two agree within 0.6 %. The coolant is 30 % propylene glycol
by volume, which Dow's own table makes 30.6 % by weight, so water's mole
fraction is 0.9055 (the spec said 0.905). Raoult's law then gives the
mixture; the glycol's own vapour pressure is two orders smaller and is left
out.

<!-- table:vapour -->
| T °C | Water (Antoine) kPa | Coolant (Raoult) kPa |
|---|---|---|
| 42 | 8.18 | 7.41 |
| 55 | 15.70 | 14.22 |
| 60 | 19.87 | 17.99 |
| 70 | 31.09 | 28.15 |
<!-- /table -->

*The Raoult bound.* The spec asked for a measured vapour-pressure table or a
bound. No table for the product was found; Dow's data sheet does print the
boiling point of the 30 % by weight solution at 101 kPa, 102.2 °C (216 °F).
At 102.2 °C water's vapour pressure is 109.6 kPa, so water's activity in the
solution is 101.325 / 109.6 = 0.925 against a mole fraction of 0.908: an
activity coefficient of 1.018. The sheet prints whole degrees Fahrenheit, so
the coefficient is between 1.008 and 1.029. Raoult's law is therefore low by
about 2 %, which at 55 °C is 0.3 kPa or 0.03 m of NPSH. The hard upper bound
is pure water, 10 % higher, 0.15 m at 55 °C. The twin shows the Raoult figure
and the pure-water figure side by side and keeps the coefficient at 1.

**Density.** From `twinkit.fluids` at the return temperature: 1,018.5 kg/m³
at 42 °C, 1,010.8 at 55 °C. The spec used ρg = 9.98 kPa/m throughout; at
55 °C it is 9.91, which is why the warm rows below read up to 0.11 m more
than the spec's.

**Monotonicity.** NPSHa is linear in the tank's pressure and in room pressure
with slope 1/ρg, and linear in the suction loss with slope −1/ρg (property
tests). In temperature the spec asked for "monotone decreasing", and that is
false as stated:

    d(NPSHa)/dT = [ −p_v'(T) + β (p_suction − p_v) ] / (ρ g)

The second term is the coolant getting lighter, so that the same pressure is
more metres. NPSHa falls with temperature only where `p_v' > β (p_s − p_v)`.
At 10 °C, `p_v'` is 0.07 kPa/K and β is 4e-4 /K, so a loop more than about 180 kPa
above its vapour pressure gains head as it warms; at 30 °C the threshold is about
460 kPa. The tests pin the counter-example (11 °C against 10 °C at 200 kPa)
and the property from 30 °C up. As a pressure, `p_suction − p_v` always
falls.

### The spec's first table

Three pumps installed, the design flow asked for, the tank's gauge pressure
as stated. "Flow²" is the spec's pump need, 2.0 m at 113 L/min growing as
flow squared with the survivors at 170 L/min each; "measured shape" is the
twin's (section 3) at the flow and speed its pump law gives.

<!-- table:cases -->
| Case | p_atm kPa | Suction loss kPa | NPSHa m (spec) | NPSHr m, flow² (spec ratio) | Ratio, flow² | Per pump L/min at speed | NPSHr m, measured shape | Ratio |
|---|---|---|---|---|---|---|---|---|
| design | 101.3 | 15 | 22.92 (22.9) | 2.00 (11.5) | 11.46 | 113.3 at 79% | 2.00 | 11.46 |
| warm-altitude | 83.5 | 15 | 20.62 (20.5) | 2.00 (10.2) | 10.31 | 113.3 at 79% | 2.00 | 10.31 |
| charge-lost-clean | 83.5 | 15 | 5.48 (5.4) | 2.00 (2.7) | 2.74 | 113.3 at 79% | 2.00 | 2.74 |
| charge-lost-loaded | 83.5 | 45 | 2.45 (2.4) | 2.00 (1.22) | 1.23 | 113.3 at 79% | 2.00 | 1.23 |
| charge-lost-loaded-pump | 83.5 | 45 | 2.45 (2.4) | 4.50 (0.54) | 0.55 | 164.8 at 100% | 3.71 | 0.66 |
| charge-lost-sea-pump | 101.3 | 45 | 4.25 (4.2) | 4.50 (0.94) | 0.94 | 164.8 at 100% | 3.71 | 1.15 |
| charge-kept-pump | 83.5 | 45 | 17.59 (17.5) | 4.50 (3.9) | 3.91 | 164.8 at 100% | 3.71 | 4.74 |
<!-- /table -->

The tank's charge is worth 15 m, more than every other term together. A lost
charge alone leaves a ratio of 2.7. A lost charge, a loaded strainer and
1,600 m leave 1.2, under the 1.3 line, and losing a pump then takes the
survivors under 1. On the measured shape the last step is 0.66 where the
spec had 0.54, and the sea-level row is 1.15 where the spec had 0.94: at sea
level the survivors do not cavitate.

### Onset temperatures

The return temperature at which the margin is lost, charge gone, at 1,600 m
(backend: bisection; tool: a 0.01 K scan).

<!-- table:onsets -->
| Condition | Onset °C | Spec |
|---|---|---|
| loaded-cavitation | 60.9 | 61.0 |
| loaded-margin | 52.7 | 52.0 |
| clean-margin | 80.2 | 80.0 |
| pump-failed-quadratic | none | none |
| pump-failed-measured | none | none |
<!-- /table -->

With one pump failed there is no temperature low enough on either law.

### The tank's pressure with temperature

Boyle's law on the gas, held at room temperature, as the coolant expands:
`p = p_fill · V_g / (V_g − ΔV)`. The spec took `ΔV = V_loop β ΔT` with β =
5e-4 /K; a typed coolant property is not allowed in this repository
(`tools/fluid_audit.py`), and none is needed: `ΔV = V_loop (ρ(20 °C)/ρ(T) − 1)`
from the same density table. The spec's loop was 150 L; the twin's is 200 L
(`loop_volume_l`), which is the default.

<!-- table:tank -->
| Gas L | Loop L | 32 °C | 42 °C | 55 °C | Spec's β = 5e-4 /K |
|---|---|---|---|---|---|
| 25 | 150 | 158.6 | 166.8 | 181.2 | 159, 168, 179 |
| 25 | 200 | 161.6 | 173.0 | 193.4 | 163, 174, 191 |
| 12 | 150 | 168.7 | 187.8 | 225.2 | 170, 190, 220 |
| 12 | 200 | 175.5 | 203.1 | 261.4 | 178, 206, 253 |
<!-- /table -->

A warmer loop gains pressure, which pays for part of its higher vapour
pressure, and a 12 L tank on a 200 L loop gains over 100 kPa (the model caps
it at an estimated 400 kPa relief setting). A tank with its charge lost is
modelled as room pressure at the tee.

## 3. What the pumps need

A maker publishes NPSH3: the NPSH at which the pump's head has already fallen
3 % (ANSI/HI 9.6.1). The spec proposed `NPSHr = NPSHr₀ (Q/Q₀)²` and asked for
it to be checked against a measured curve and replaced if it failed. It
fails.

**The measured curve.** Fristam's FP 722 at 3,500 rpm with a 145 mm impeller
(a 2 inch by 1.5 inch end-suction pump, 20 to 127 gpm) has its NPSH REQUIRED
curve drawn on page 40 of the maker's curve book. Read at eleven flows from a
390 dpi rendering, scaled against the page's own axes:

    gpm   21    45    50    60    70    80    90    100   110   120   127
    ft    2.36  2.96  3.11  3.49  3.92  4.41  5.01  5.67  6.45  7.29  7.92

<!-- table:curve -->
| Quantity | Value |
|---|---|
| Floor a, ft | 2.21 |
| Quadratic b, ft/gpm² | 3.51e-04 |
| Worst residual of a + bQ², ft | 0.05 |
| Worst residual of bQ² alone, ft | 2.11 |
| Growth from 60 to 90 gpm, measured | 1.44 |
| Growth from 60 to 90 gpm, flow² | 2.25 |
| Floor share at 95 gpm | 0.410 |
<!-- /table -->

A floor plus a quadratic fits to 0.05 ft, the reading error. A pure quadratic
through the origin misses by over 2 ft, and from 60 to 90 gpm the need grows
1.44 times where flow squared says 2.25. So the twin's shape is
`g(x) = N (f + (1 − f) x²)` with `x = Q/Q_bep`. The page shows no efficiency
curve, so the best-efficiency flow of the 722 is an estimate, 95 gpm, where
the floor is `f = 0.410` of the whole. One curve from one maker is one
curve: the floor share is an estimate with a measured shape behind it, and
the pure quadratic is kept as an upper bound and shown beside it everywhere.
The curve does not reach run-out, so the rise near run-out the spec mentions
is not in the fit.

**Variable speed.** The affinity laws scale flow with speed `n` and head,
NPSH included, with `n²`: `NPSH3(Q, n) = n² g(Q / n)`. With the shape above,

    NPSH3(Q, n) = N ( f n² + (1 − f) (Q / Q_bep)² )

The floor follows speed and the rest follows flow. (A pure quadratic has no
`n` left in it at all, which is another way to see what it leaves out.)
`Q_bep` is taken as 170 L/min, the design flow shared by two pumps, and `N`
is set so that the design point, three pumps at 113 L/min and 79 % speed,
needs the spec's 2.0 m: `N = 3.85 m`.

<!-- table:survivors -->
| Installed | Running | Per pump L/min | Speed % | NPSHr m | Flow² law m |
|---|---|---|---|---|---|
| 3 | 3 | 113.3 | 79.3 | 2.00 | 2.00 |
| 3 | 2 | 164.8 | 100.0 | 3.71 | 4.23 |
| 3 | 1 | 210.0 | 100.0 | 5.04 | 6.87 |
| 2 | 2 | 164.8 | 100.0 | 3.71 | 4.23 |
| 2 | 1 | 210.0 | 100.0 | 5.04 | 6.87 |
<!-- /table -->

The spec had each survivor at 170 L/min needing 4.5 m. The twin's pump law
gives two pumps 329.5 L/min at most, 164.8 each, so the flow-squared figure
is 4.23 m and the measured shape gives 3.71 m.

**Proof that the need rises with every failed pump.** With `k` pumps running
the twin's law gives `Q_max(k) = Q₁ k^a ρ(k)` with `a = 0.65` and `ρ(k)` the
strainer's reach factor `√((1 + r/k²)/(1 + x + r/k²))`, `x ≥ 0`. The
controller delivers `Q(k) = min(Q_set, Q_max(k))` at speed
`n(k) = Q(k)/Q_max(k)`.

1. `ρ(k)` does not increase with `k`: `(1 + d)/(1 + x + d)` rises with
   `d = r/k²`, and `d` falls as `k` rises.
2. Flow per pump `q(k) = min(Q_set/k, Q₁ k^(a−1) ρ(k))`. Both arguments fall
   strictly as `k` rises (`a < 1`, and step 1), so `q(k)` falls strictly:
   fewer pumps, more flow each.
3. Speed `n(k) = min(1, Q_set / Q_max(k))`. `Q_max(k)` rises with `k`
   whenever `k^a ρ(k)` does; over `k = 1, 2, 3` and every strainer load from
   1 to 20 the tests check this directly. So `n(k)` does not rise with `k`.
4. `NPSH3` is strictly increasing in `q` and non-decreasing in `n`. With
   steps 2 and 3, `NPSH3(k − 1) > NPSH3(k)`.

`test_need_rises_with_every_failed_pump` checks flows, speeds and needs over
setpoints 200 to 400 L/min, loads 1 to 20 and 1 to 6 banks, and the tool
repeats it on its own pump law (smallest step found: 0.40 m).

## 4. When the ratio falls below 1: the break-off flow

At NPSHa = NPSH3 the head is 3 % down by definition, and below that a
centrifugal pump's head collapses steeply: the head-against-NPSH curve is
close to vertical. The twin treats it as vertical. A cavitating pump set
delivers the flow at which what it needs equals what is available. Both
sides are quadratic in the total flow `Q`:

    (p_tee − K Q² − p_v) / ρg  =  N ( f n² + (1 − f) (Q / (k Q_bep))² )

    Q*² = (p_tee − p_v − ρg N f n²) / (K + ρg N (1 − f) / (k Q_bep)²)

with `K` the suction-side loss coefficient (or the whole loop's, for a
discharge-side tank). The difference of the two sides falls strictly with
`Q`, so the crossing is unique; with a non-positive numerator no flow is
possible. The engine evaluates the state at the flow the controller asked
for (that is the ratio the trace reports), and if the ratio is under 1 it
delivers `min(Q, Q*)`. The heat solve then runs on that flow as it does on
any other, so the ledger is untouched. The tool finds the same flow by
bisection on the margin (303.3 L/min against the engine's 303.1 in the
guided scenario).

This is an estimate of a consequence, with one sided error: real pumps lose
head progressively from well above NPSH3 (HI's guideline notes cavitation
exists above it), and the damage that matters, noise and eroded vanes, is
not modelled at all. In the guided scenario the modelled cost is 8 L/min and
0.3 K of silicon. Vapour pressure is read at the previous tick's return
temperature and the tank at the mean of supply and that return, a one-second
lag. Dissolved gas comes out of solution before vapour forms and makes real
loops noisy earlier; it is not modelled.

## 5. The tank on the discharge side

Piped to the pump's discharge, the tank fixes the outlet, and the inlet sits
a whole pump head below it: `p_suction = p_tee − head`. Moving the tee
changes nothing else (`test_swapping_the_tee_changes_nothing_else` diffs
every field of two traces).

<!-- table:placement -->
| Tank | Pump head kPa | Pump inlet kPa abs |
|---|---|---|
| Suction side, 150 kPa | 124.2 | 236.3 |
| Discharge side, 150 kPa, the twin's head | 124.2 | 127.1 |
| Discharge side, 150 kPa, the spec's head | 250.0 | -13.7 |
| Discharge side, 300 kPa, the spec's head | 250.0 | 136.3 |
| Discharge side, 50 kPa, the twin's head | 124.2 | 27.1 |
<!-- /table -->

Where that arithmetic gives an inlet below the coolant's vapour pressure
(one bank at 200 L/min needs a head of several hundred kPa), the liquid
column has broken: the trace reports the vapour pressure at the inlet, no
NPSH available, and a break-off flow of whatever the charge can still feed.
The generated-scenario property test found this case; the placement table
keeps the raw arithmetic.

The spec assumed a 250 kPa pump head and concluded that a discharge-side
tank at 150 kPa "cavitates at any temperature" (−13.7 kPa absolute, which is
its arithmetic and is pinned). The twin's own loop loses 124.2 kPa, so the
same tank leaves the inlet at 127 kPa absolute and a ratio of 6.9: it does
not cavitate. The acceptance criterion "swapping `tank_location` makes
`cavitating` true at every running step" does not hold at the spec's own
charge and is not met there. What does hold: the swap costs one pump head
less the suction losses (109 kPa, 11 m), and at the fill pressure the
Hydraulic Institute calls typical for a closed system, 30 to 70 kPa, that is
decisive. At 50 kPa and 1,600 m a suction-side tank gives a ratio of 6.0 and
a discharge-side tank cavitates on every running step. The `tank-on-discharge`
lab is built on that case.

## 6. High points, and fittings

With no pump running the pressure at a height `z` above the tee is
`p_tee − ρ g z`. At 2.5 m:

<!-- table:high-point -->
| Case | Top of rack against the room, kPa |
|---|---|
| charged-sea | +125.1 |
| lost-sea | -24.9 |
| lost-1600 | -24.9 |
<!-- /table -->

Below room pressure, automatic air vents and seals draw air in. The spec
expected running friction to lift the top, so that the problem would appear
only when the pumps stop. With the tee at the pump suction upstream of the
strainer, as the spec's own NPSHa formula has it, the only friction between
the return manifold's top and the tee is return piping the twin does not
model, so the top reads the same running or stopped, and a loop that has
lost its charge is below the room at the top all the time. That is the
conservative reading and it matches practice: a closed loop is filled to its
static height plus a margin for exactly this reason. With the tank on the
discharge the running top is lower still, by the exchanger and rack losses.

**Local cavitation at a fitting.** The cavitation index at a fitting is
`σ = (p_local − p_v) / (½ ρ v²)`, and a quick-disconnect or balancing valve
starts to cavitate at an incipient value taken as 2 (an estimate, 1.5 to 3).
A bank's 60 L/min through a 25.4 mm bore is 2.0 m/s and 2.0 kPa of velocity
head, so at any ordinary pressure σ is above 40. The lowest-pressure fitting
is a return-side one at the top of the rack, at
`p_suction + Δp_suction − ρ g z`. The pump reaches its limit at
`p_suction − p_v = NPSH3·ρg` and the fitting at `p_local − p_v = σ_i·½ρv²`,
so the fitting goes first only if

    z > (Δp_suction + NPSH3·ρg − σ_i·½ρv²) / ρg

<!-- table:fittings -->
| Case | Height above the tee at which a fitting goes first, m |
|---|---|
| clean | 3.12 |
| loaded | 6.14 |
| clean-60pct | 1.12 |
<!-- /table -->

At the design flow the pump cavitates before any fitting in a 2.5 m rack. At
60 % flow with a clean strainer the suction loss and the pump's need are
both small, and a fitting above 1.1 m would go first. The engine does not
act on this; it is a table.

## 7. Air drawn in while the pumps are stopped

Let `u` be the height of the liquid surface above the level at which the
column balances the tee's gauge pressure, `u₀ = z − p_tank,g/ρg`. The top is
`ρ_l g u` below the room. Air enters through a vent seat of area `A`
(0.8 mm², an estimate) as orifice flow, and the surface falls in risers of
cross-section `A_r` (two 47 mm headers, 34.7 cm²):

    dV/dt = C_d A √(2 ρ_l g u / ρ_air),   du/dt = −(dV/dt) / A_r

so `d√u/dt = −c / (2 A_r)` with `c = C_d A √(2 ρ_l g / ρ_air)`: the square
root of the head falls linearly, the columns drain in `t_d = 2 A_r √u₀ / c`,
and `V(t) = A_r (u₀ − (√u₀ − c t / 2A_r)²)`. The tool integrates the same
equation in 20 ms steps, and also with compressible (isentropic nozzle)
flow, which is up to 15 % slower early on and drains the same volume.

<!-- table:ingress -->
| Altitude m | Stop s | Air L | Compressible flow, L | Share of the loop % | Head left, mixed |
|---|---|---|---|---|---|
| 0 | 30 | 2.68 | 2.39 | 1.34 | 0.83 |
| 0 | 60 | 4.87 | 4.47 | 2.44 | 0.70 |
| 0 | 120 | 7.76 | 7.47 | 3.88 | 0.51 |
| 0 | 300 | 8.67 | 8.67 | 4.34 | 0.46 |
| 1600 | 30 | 2.93 | 2.54 | 1.46 | 0.82 |
| 1600 | 60 | 5.25 | 4.74 | 2.63 | 0.67 |
| 1600 | 120 | 8.11 | 7.80 | 4.05 | 0.49 |
| 1600 | 300 | 8.67 | 8.67 | 4.34 | 0.46 |
<!-- /table -->

A two-minute stop with the charge lost lets in most of the 8.7 L the columns
hold. "Head left" assumes that air mixed evenly through the 200 L loop and a
pump that loses head linearly to nothing at 8 % gas (an estimate, 5 to 15 %;
no correlation was read). Arriving as one slug it passes the pumps in under
two seconds at full flow, during which they make no head at all. The engine's
restart does not model either: these are tables, served by `/api/npsh`, and
joining them to the ride-through restart (DCI-108) is not built.

## 8. The precharge as a forecast

A membrane tank loses gas by permeation. With a first-order loss the gas
left is `e^(−λt)`, and at fixed temperatures the tank's absolute pressure is
proportional to it, so the time to reach the tee pressure `p_need` at which
the ratio is 1.3 is `ln(p₀/p_need)/λ`. If room pressure alone gives the
margin there is no date.

<!-- table:forecast -->
| Case | 2 %/year | 5 %/year | 10 %/year |
|---|---|---|---|
| design | none | none | none |
| hard | 57.1 | 22.8 | 11.4 |
| hard-pump-failed | 45.6 | 18.2 | 9.1 |
<!-- /table -->

Years until the ratio crosses 1.3, from a 150 kPa fill with 25 L of gas on
the 200 L loop. λ is an estimate with no maker's figure behind it, so the
row is a range. The use is the trend: a pressure sensor most CDUs have, read
at a fixed temperature, gives the date. The tool steps the charge down a day
at a time and agrees within 0.2 years.

## 9. What is in the engine

`scenario.loopPressure` (site altitude, fill pressure, gas volume, loop
volume, tank side, height of the top, charge lost at the start), opt-in and
dropped from dumps while unset, like the manifold. Events `lose-tank-charge`
and `restore-tank-charge`; `load-strainer` and `clean-strainer` are
`set-strainer` by another name. Step fields: `tankKpaG`, `suctionKpaAbs`,
`vapourKpa`, `npshaM`, `npshrM`, `npshrQuadraticM`, `npshRatio`,
`cavitating`, `npshLimitedLpm`, `highPointKpaAbs`, `highPointBelowRoom`,
`roomKpaAbs`. The guided scenario `lost-charge-at-altitude` and the lab
`tank-on-discharge` use them. Without `loopPressure` no trace changes
(`test_nothing_changes_without_the_opt_in` and the golden digests).

Not in the engine: local cavitation at fittings, air ingress and its effect
on restart, and the permeation forecast (sections 6 to 8) are functions and
tables only.

## 10. Where this differs from the DCI-318 spec

| Spec | Built | Why |
|---|---|---|
| ρg = 9.98 kPa/m in every row | Dow's density at the return temperature (9.91 at 55 °C) | NPSHa rows read 22.92, 20.61, 5.47, 2.45, 2.45, 4.24, 17.58 m against 22.9, 20.5, 5.4, 2.4, 2.4, 4.2, 17.5: up to 0.11 m, over the 0.05 m acceptance. On the spec's ρg the tool is within 0.06 m. |
| `NPSHr ∝ Q²` | floor plus quadratic, floor following speed² | The one measured curve read refuses the pure quadratic (1.44 against 2.25 from 60 to 90 gpm). The quadratic is still reported, as an upper bound. |
| Survivors at 170 L/min need 4.5 m | 164.8 L/min; 3.71 m (4.23 m on flow²) | The twin's pump law gives two pumps 329.5 L/min, not 340. |
| Charge lost, loaded, one failed: 0.54 at 1,600 m and 0.94 at sea level | 0.66 and 1.15 | Same two reasons. At sea level the survivors do not cavitate. |
| Onsets 61, 52 and 80 °C | 60.9, 52.7 and 80.2 °C (the backend: 60.8, 52.6, 80.2) | Density, and NIST's rows against Antoine. |
| NPSHa "monotone decreasing in temperature" | false in metres below about 20 to 30 °C at high pressure; true as a pressure | Section 2. The counter-example is pinned. |
| Margin ratio "1.1 to 1.3 for this kind of service" (ANSI/HI 9.6.1) | 1.3 kept as the twin's warning line; HI's 1.1 served beside it | As read, 1.3 is the allowable-region ratio for cooling-tower and small boiler-feed pumps; general industrial is 1.05 and 1.1 with 0.6 and 1.0 m least margins; for closed building loops HI says NPSH is generally not a concern. |
| β = 5e-4 /K, 150 L loop | density ratio from the table; 200 L default | No typed coolant property; the twin's loop is 200 L. On 150 L the tool gives 158.6, 166.8 and 181.2 kPa and the backend 158.7, 167.5 and 181.5 (linear against polynomial density) where the spec had 159, 168 and 180. |
| Pump head 250 kPa; a discharge-side tank at 150 kPa cavitates at any temperature | head 124.2 kPa from the strainer model; that tank does not cavitate (ratio 6.9) | Section 5. The spec's −13.7 and 136 kPa are pinned as arithmetic. The lab uses a 50 kPa fill at 1,600 m, where it does. |
| The high point is a problem when the pumps stop | below the room running as well, once the charge is lost | Section 6: nothing modelled lifts it. |
| `LoopPressureConfig` on `CduConfig`, with `strainer_dp_clean_kpa` and `strainer_load` | `scenario.loopPressure`, no strainer fields | The house pattern for opt-in physics; the strainer already exists (TI-045). |
| Cavitation derates the pumps' head by a factor | break-off flow where need meets supply | A closed form with a stated direction of error instead of a second free estimate. |
| A measured vapour-pressure table for the product | a bound from Dow's printed boiling point | No such table was found. Raoult is about 2 % low. |
| Air ingress carried into the ride-through restart; forecast as a feature | tables and functions only | Not built into the engine. |
| Local cavitation "from the manifold's solved flows" | a closed-form height at the design branch flow | Not solved per branch of the network. |

## 11. Sources

- ANSI/HI 9.6.1-2017, *Rotodynamic Pumps: Guideline for NPSH Margin*, the
  copy published by Public.Resource.Org, text read 2026-12-19: NPSH3 as the
  3 % head drop (9.6.1.2), margin ratio defined (9.6.1.2), tables 9.6.1.5.3
  (power plant), 9.6.1.5.7 (building services, with the closed-system fill
  of 30 to 70 kPa) and 9.6.1.5.10 (general industrial).
- NIST Chemistry WebBook, saturation properties of water, 10 to 100 °C,
  fetched 2026-12-19.
- Dow, DOWFROST Heat Transfer Fluid technical data sheet, Form No.
  180-01314-1019 (a distributor's copy), pages 2 to 3, read 2026-12-19:
  weight and volume percentages, boiling points at 101 kPa; the 30 % density
  rows are the ones `twinkit/fluids.py` holds.
- Fristam Pumps, *Centrifugal Curve Book* (2014), page 40, model 722 at
  3,500 rpm, read 2026-12-19 from a copy hosted by InspectAPedia; the NPSH
  curve was read off the drawing.
- The standard atmosphere is `twinkit/air.py`'s, with its own sources.
- The Antoine constants in the tool are the DCI-318 spec's (8.07131,
  1730.63, 233.426; mmHg, °C); they were not read from a page and are used
  only as the independent check on NIST's rows.
