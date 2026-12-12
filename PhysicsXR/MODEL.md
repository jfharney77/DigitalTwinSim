# PhysicsXR model notes: the spares kit (DCI-074)

This file records the model behind `backend/app/spares.py`, what each figure
rests on, and where the build differs from the spec. The engine's own model
is described in `README.md`.

## Demand

`n` servers, `c` parts of one kind per server, a visit every `T` days, an
annual failure rate `AFR`:

    μ = n · c · AFR · T / 365
    P(kit of S runs out) = P(D > S),  D ~ Poisson(μ)
    parts short at the visit = E[(D − S)+] = Σ_{j ≥ S} P(D > j)
    part-days short, nobody rolling = T · Σ_{j > S} [P(D ≥ j) − (j/μ) · P(D ≥ j+1)]

The last line is the mean of `(T − t_j)+` summed over the failures the kit
cannot cover, `t_j` being the Erlang arrival time of the j-th failure. The
tests check it against a numerical integral of `E[(N(t) − S)+]`.

## Wear

    AFR_fan   = AFR_ref · (rpm_mean / 40%) · f(T_intake − 25 °C)
    AFR_psu   = AFR_ref · f(T_intake − 25 °C)
    AFR_drive = AFR_ref · f(T_drive − 35 °C) · vibration
    f(ΔT) = max(0.5, 2^(ΔT / 15 K))

`rpm_mean` is the mean of the engine's settled fan speed at five filter ages
across the interval (trapezoid rule), from the slider's age to that age plus
`T`, the filter left alone. Each settled run is the scenario's opening
conditions from cold for 600 s with its events dropped, the same run the
engine's warm start makes, averaged over the last 120 powered ticks.

What was opened, on 2026-12-09, and what it supports:

- **SKF Evolution, "Improved grease-life model for Y-bearings" (2003).** "the
  life is reduced by around a factor of two when the temperature is increased
  by 15 °C", stated for one Y-bearing grease over 55 to 100 °C; life "is held
  constant" between 40 and 55 °C; "No extrapolation is permitted for
  temperatures below 40 °C". The 15 K halving and the single-doubling floor
  come from here. Applying them to intake-air temperature between −25 and
  65 °C, and to power supplies and drives, is this model's extrapolation, so
  the constant is flagged an estimate.
- **ebm-papst, "The formula for the mechanical service life of fans" (2026).**
  Grease service life "is very often the limiting factor" for a fan, "is
  calculated separately from the L10 service life and is not standardized",
  and uses "speed-dependent" relubrication intervals with "temperature-
  dependent adjustment factors". This supports the direction of both terms
  (faster and hotter is shorter) and not their size.
- **Bearing rating life.** The basic life equation `L10 = (C/P)^p` gives life
  in millions of revolutions (read on Wikipedia's "Rolling-element bearing"
  and NSK's "Dynamic Load Ratings and Fatigue Life"; NSK's technical insight
  TI/E/0102 lists `n`, rotational speed in rpm, among the symbols of `L10h`).
  A life counted in revolutions lasts hours in inverse proportion to speed;
  that step is arithmetic. The `L10h = (10⁶ / 60n) · (C/P)^p` formula the spec
  quotes is an image on every page opened and was not read as text. SKF's
  own rating-life page returned no content, and Sanyo Denki's fan-life
  documents returned HTTP 403.
- **Backblaze.** "The 2024 AFR for all drives listed was 1.57%" (298,954
  drives); "the lifetime AFR for all of our SSDs was 0.90%" (3,144 boot
  SSDs, mid-2023). These are the two reference drive rates. They are
  data-hall rates with no stated temperature; pinning them to 35 °C drive
  temperature is the model's assumption.

Not found: a published field failure rate for a server fan or a server power
supply. One search turned up a CERN talk quoting under 2% a year for crate
power supplies; it was not opened and is not used.

- **Fans (1.5%, the spec's illustrative value, an estimate).** Fan makers
  publish an L10 life (90% survive at a stated temperature, free air, rated
  voltage), not a rate. On 2026-12-10 Sanyo Denki's datasheets and technical
  reports returned HTTP 403, and the Mouser and Arrow copies of NMB and San
  Ace sheets did not answer, so no figure was read. Search excerpts quote
  40,000 h at 60 °C for several 60 mm fans; as a constant rate that is
  −ln 0.9 · 8760 / 40,000 = 2.3% a year at 60 °C and full speed, which this
  model's own rules would take to 0.2% at 25 °C and 40% rpm. It is not used:
  it was not read from a datasheet, and an L10 wear-out life is not a field
  rate.
- **Supplies (2.14%, derived, an estimate).** Advanced Energy's DS1100SDC-3
  datasheet (Rev. 03.18.22, opened 2026-12-10), a 1U 1100 W −48 V DC rack
  supply of the class telecom edge servers take: "MTBF Telcordia SR232 at
  40degC, nominal input, full load", minimum 200 kHr. As a constant rate,
  `1 − exp(−8760 / 200,000)` = 4.29% a year at 40 °C; the model's own
  halving per 15 K takes it to 2.14% at the 25 °C reference. It replaces the
  spec's 1.0%. Three cautions ride with it: a Telcordia figure is a parts
  prediction, not a field rate; it is a minimum MTBF, so the rate is an upper
  bound for that unit; and the unit is not Dell's. The default site's
  supply demand doubles (`μ` 0.015 to 0.032) and its kit stays at none; the
  dusty, hot site now keeps one.

## Cost

Per part and per visit interval:

    roll:  h · S + P(D > S) · R
    wait:  h · S + (part-days short) · d

`h` is the part's illustrative price × 25% a year × T / 365. `R` is the
unplanned trip. `d` is a day one part short: the extra wall energy the
engine's N−1 run draws (never negative) plus the extra work the throttle
takes, as a share of an illustrative $400 server-day. A supply out on a
single-supply build is a dark server, so `d` is the whole server-day. A
drive short is priced at an illustrative 25% of a server-day because the
engine has no failed-drive state. Ride-through margin lost with one supply
of two out is reported and not priced.

The kit is the cheapest of `S = 0…5`, the smaller on a tie.

## Where this differs from the spec

- **Convexity.** The spec says the cost is convex in `S` for Poisson demand,
  so a search could stop at the first increase. That is true of the wait
  cost at any `μ`, and of the roll cost only while `μ ≤ 2`: the roll cost's
  differences are `h − R · P(D = S+1)`, and the Poisson probabilities rise
  before they fall once `μ > 2`. At `μ = 6`, `h = 12`, `R = 600`, one spare
  costs more than none and four cost far less than either. Enumeration is
  therefore required, not only kept for clarity.
- **Dust alone.** The acceptance line asks that switching clean to heavy
  dust raise the spare fans at the default inputs. With the filter changed
  at each 90-day visit and 25 °C air the engine's fans go from 34% to 38%
  mean rpm, `μ` from 0.076 to 0.084, and the kit stays at one fan. The kit
  moves from one fan to two with a filter six months old (`μ` 0.081 to
  0.147), and the dusty, hot site of the spec's table (40 °C, heavy, six
  months) gives `μ` 0.437 from the engine against the table's 0.444.
- **A route, not a Summary field.** The spec puts `SparesPlan` in the
  summary. It is served at `/api/spares` so that `/api/simulate` keeps its
  golden digests, which the spec also requires.
- **SSD rate.** The spec's table uses an illustrative 0.5% a year; the
  planner's default is Backblaze's 0.90%. The table is pinned in the tests
  with the spec's own rates passed in.
- **The default site does not show the dust effect, on purpose.** A sourced
  filter-service interval would be the honest way to make it, and Dell
  publishes none: the XR air-filter bezel article (KB 000217749) offers a
  user-set countdown or a pressure sensor and says to replace the filter
  "When a dust filter starts to report alert events". The scenario's
  `filter_months` also drives `/api/simulate`, which must stay
  byte-identical. The default stays a new filter; the six-month case shows
  the effect and is the one tested.
- **Filter ageing across the interval** is an addition; the spec reads one
  settled trace. Without it the dust class has no effect at all on a new
  filter.
