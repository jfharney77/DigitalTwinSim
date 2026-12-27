# DCI-288 Corrosion life in PhysicsXR: Dell's ISA-71 Class G1 limits, the board's own humidity, and why an edge server left switched off in a humid cabinet corrodes about 37 times faster than the same server running; a G2 site loses about 14 % of boards in five years where G1 loses 0.1 % (estimates)

- **Category:** Intelligence
- **Tag:** **Deep reasoning**
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** XL, **Deep reasoning** (~400k to 700k tokens)
- **Added:** 2026-12-13

## Summary

PhysicsXR unlocks hostile environments: −25 to 65 °C, dust on the filter,
vibration and brownouts. It has no humidity and no air chemistry, yet the
XR line's sites (cell towers, factory floors, ships, roadside cabinets) are
where those matter most, and Dell's own XR8000 technical guide sets limits
for both:

- **Table 30, gaseous contamination:** copper coupon corrosion rate "ISA-71
  Class G1: <300 Å/month", silver "ISA-71 Class G1: <200 Å/month", per
  ANSI/ISA-71.04.
- **Table 29, particulate contamination:** air "free of corrosive dust";
  residual dust must have a deliquescent point "less than 60% relative
  humidity"; "In environments commonly above ISA-71 Class G1 or that may
  have known challenges, special filters may be required."
- **Tables 20 to 24:** non-condensing at all times, from 8 % RH (−12 °C
  minimum dew point) to 80 % RH (21 °C maximum dew point) for ASHRAE A2
  and 90 % RH (24 °C) for the NEBS classes.

This item turns those limits into a model: the board's local humidity from
the inlet air and the server's own heat, a corrosion rate scaled from a
coupon measurement, and a lifetime distribution, so the twin can answer
"how long do boards last at this site, and what buys it back: a chemical
filter, keeping the server powered, or moving it indoors?"

## Motivation

- The most counter-intuitive and most useful result: **a powered server
  dries its own boards.** Air that enters at 30 °C and 80 % RH is at about
  46 % RH once the server has warmed it by 10 K, below Dell's 60 %
  deliquescence line. A spare left switched off in the same cabinet sits at
  80 %. Edge sites keep cold spares; this says where they rot.
- ISA-71 classes are logarithmic steps the twin can show as lifetimes
  instead of letters.
- It extends PhysicsXR's existing "the site is the enemy" story (dust,
  heat, sag) with the one site hazard it lacks, using limits Dell already
  publishes for this exact server.

## Current state

- `PhysicsXR/backend/app/models.py`: `Environment` has `inlet_c`,
  `altitude_m`, `dust`, `filter_months`, `vibration`. No humidity, dew
  point or gas class. Ticks are seconds; dust uses sim-months through
  `filter_months`.
- `PhysicsXR/backend/app/engine.py`: thermal (inlet, rise, throttle), fan
  power with filter fouling, PSU and brownout. Board temperatures exist
  per component.
- PhysicsCDU has a dew-point floor (coolant held at dew + 2 K), a
  condensation guard for liquid loops, not corrosion. DCI-028 (thermal
  cycling fatigue of solder) and DCI-268 (drive retirement) are other
  wear models; neither covers chemistry or humidity.
- No twin, catalog item or `future_enhancements` spec models ISA-71.04
  classes, coupon rates or humidity-driven corrosion (searched for
  "corrosion", "ISA-71", "coupon", "deliquescent", "humidity" across both
  branches).

## Proposed design

### 1. Board humidity from the inlet (physics, no estimates beyond the rise)

Water vapour is conserved through the box, so the partial pressure is the
same at the inlet and at the board:

```
p_v = RH_in · p_sat(T_in)
RH_board = p_v / p_sat(T_board)
p_sat(T) = 6.112 · exp(17.62·T / (243.12 + T))   hPa   (Magnus, T in °C)
```

`T_board` is the inlet plus the local rise the engine already computes for
the part (powered), or the inlet (off). Worked values:

| Inlet | Rise 0 K (off) | 5 K | 10 K | 15 K |
|---|---|---|---|---|
| 30 °C, 80 % | 80 % | 60 % | 46 % | 35 % |
| 35 °C, 60 % | 60 % | 46 % | 35 % | 27 % |
| 15 °C, 90 % | 90 % | 66 % | 49 % | 36 % |
| 25 °C, 50 % | 50 % | 37 % | 28 % | 21 % |

### 2. Corrosion rate relative to the coupon

A coupon placed at the site integrates the site's gas mix at the site's
temperature and humidity; that measurement, `r_site` in Å per 30 days for
silver (and copper), is the input. The board's rate scales from it:

```
r_board = r_site · (1 − η) · g(T_board, RH_board) / g(T_site, RH_site)
g(T, h) = (h/50)^n · (1 + β / (1 + exp(−(h − h_d)/w))) · exp(−Ea/k · (1/T − 1/298.15))
```

- `η`: chemical (activated-carbon or permanganate) filter efficiency for
  the reactive gas, rate assumed linear in concentration (estimate: the
  standard's own coupon method assumes rate tracks concentration).
- `(h/50)^n`: humidity power law in the Peck form, `n` = 3 (estimate).
- The logistic step at `h_d` = 60 % is Dell's deliquescent point from
  Table 29: above it, settled dust becomes an electrolyte. Step height
  `β` = 10, width `w` = 3 points (estimates).
- `Ea` = 0.3 eV for gas-phase sulfidation (estimate; Peck's 0.79 eV is for
  electrolytic corrosion inside packages and would overstate the
  temperature effect).

With these constants, for a site at 30 °C and 80 % RH, the board's
relative rate is 40.6 when off, 12.0 with a 5 K rise, 1.1 with 10 K and 0.55
with 15 K (relative to 25 °C, 50 %). **Off against a 10 K rise is about
37 times.**

### 3. From rate to lifetime

Failure is taken as silver-sulfide growth on silver-finished parts
(immersion-silver pads, thick-film resistor terminations) reaching a
critical depth `D_c`. Damage accumulates linearly (Miner's rule):

```
D(t) = Σ r_board(τ) · Δτ        d(t) = D(t) / D_50
F(t) = Φ( ln d(t) / σ )          lognormal scatter, σ = 0.8 (estimate)
```

Calibration (estimate, stated in the copy): a board at the G1 silver limit
(200 Å/month) at the coupon's own conditions loses 0.1 % in 5 years. That
fixes the median at 59.2 years for 200 Å/month, and every other site is a
ratio:

| Site (silver) | Median life | Lost in 5 years | Time to 1 % |
|---|---|---|---|
| G1 limit, 200 Å/month | 59 y | 0.10 % | 9.2 y |
| G2 limit, 1,000 | 11.8 y | 14.0 % | 1.8 y |
| G3 limit, 2,000 | 5.9 y | 41.6 % | 0.9 y |
| G3 with an 80 % filter (400) | 29.6 y | 1.3 % | 4.6 y |
| GX, 4,000 | 3.0 y | 74.4 % | 0.5 y |

Silver class limits above G1 come from ANSI/ISA-71.04-2013 and must be
re-read from the standard before they are pinned (G1 is confirmed by
Dell's table).

### 4. Duty cycle

A server powered a fraction `u` of the time accumulates
`u·r_on + (1 − u)·r_off`. At the 30 °C/80 % site with a 10 K rise, a cold
spare (`u` = 0) ages 37 times faster than a running one, and a server that
is off at night (`u` = 0.5) ages about 19 times faster: the off hours
dominate.

### Data model

- `Environment`: `rh_pct` (0 to 100), `silver_rate_a_month` (coupon, default
  150, inside G1), `copper_rate_a_month` (default 250), `chem_filter_eff`
  (0 to 0.95), `powered_fraction` (default 1).
- `SimState`: `board_rh_pct`, `dew_point_c`, `condensing` (bool, any board
  surface below dew point, which is possible only for a cold box meeting
  warm humid air).
- `Summary`: `corrosionMedianYears`, `lossFiveYearsPct`, `yearsToOnePct`,
  `isaClass` (G1/G2/G3/GX from the coupon rates), and the four
  sensitivities (∂ ln life / ∂ each estimated constant).
- `twinkit/corrosion.py`: pure functions `p_sat`, `board_rh`, `g`,
  `rate_ratio`, `lognormal_loss`, with no dependency on PhysicsXR, so
  DellIR7000 or DellProRugged14 can reuse them.

### Validation

1. Magnus check against a steam table at 0, 25 and 50 °C (within 0.3 %).
2. Mass-balance property test: `p_v` is identical at inlet and board for
   any rise.
3. Monotonic tests: life falls with `r_site`, `rh_pct` and off-time; rises
   with `η` and rise.
4. The five-row lifetime table and the four-row humidity table pinned.
5. Sensitivity sweep (DCI-050's harness if built): report which estimate
   the 5-year loss hinges on. Expected: `σ` and `β` dominate at G2.

## Implementation steps

1. Read ANSI/ISA-71.04-2013 (or a faithful summary from ASHRAE TC9.9's
   gaseous-contamination guidance) for the silver class limits and the
   coupon method; read one published field study of silver creep
   corrosion for a check on the 5-year loss at G2/G3. Record sources.
2. Write `twinkit/corrosion.py` with the validation tests.
3. Add the environment fields with defaults that leave every golden trace
   unchanged (the model only adds outputs).
4. Add a "Site air" card to `Instruments.tsx`: class badge, board RH
   against the 60 % line, median life, 5-year loss; and a lab "Cold spare
   or running spare?".
5. Add three scenarios: coastal cell site (30 °C, 80 %, G2), factory with a
   chemical filter, and a cold box opened on a humid day (condensing
   flag).
6. Write the derivation into `PhysicsXR/MODEL_CORROSION.md` with every
   constant's source or "estimate".

## Acceptance criteria

- The two tables above are reproduced within 1 %.
- Board RH equals inlet RH when off, and falls monotonically with rise.
- Off against powered at 30 °C/80 % and a 10 K rise gives a ratio of
  37 ± 2.
- No existing PhysicsXR test or golden changes.
- Every non-Dell constant is marked estimated, and the copy says the
  lifetimes are illustrative.

## Effort estimate with reasoning

XL, Deep reasoning (~400k to 700k tokens; about 3 to 4 days): the
physics is short, but the constants need careful reading and defending
(the activation energy, the humidity exponent, the deliquescence step and
the calibration all move the answer by multiples), the lognormal
calibration must be checked against at least one field study, and the
sensitivity sweep must show the reader which guess each answer leans on.

## Risks

- Real corrosion depends on the gas mix (H₂S, SO₂, Cl₂, NO₂) acting
  together; a single coupon rate hides that. The copy must say the coupon
  is the measurement and the model only moves it.
- The calibration point (0.1 % at G1 over 5 years) is a modelling choice,
  not data. If no source supports a range, present lifetimes only as
  ratios between sites.
- Users may read "37 times" as a reason to leave every spare powered. The
  lab should note the energy cost and that a sealed bag with desiccant
  does the same for a spare on a shelf.

## Status history

- 2026-12-13: Proposed (20:00 ET slot). Dell's XR8000 technical guide
  (Tables 20 to 24, 29, 30) read on delltechnologies.com 2026-12-14 UTC;
  PhysicsXR `models.py` and `engine.py` read at `5a22ed8`. Tables from a
  scratch script; every constant except Dell's limits is an estimate.
- 2026-12-15: Approved by John. He wrote "approve all DCI that has not
  been implemented yet" in the channel at 02:27 UTC on 2026-12-16 (21:27 ET
  on 2026-12-15), covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
