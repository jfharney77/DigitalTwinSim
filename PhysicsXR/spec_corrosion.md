# spec: humidity, corrosion and the server left off (DCI-288)

Status: built on 2026-12-19; the graded lab added on 2026-12-26. Opt-in:
`Environment.rh_pct`. When it is absent the request, the trace and the
summary are byte-identical to before. (The catalog item names this file
MODEL_CORROSION.md; the house brief asks for `spec_<topic>.md`.)

## What it answers

A rugged server at a humid, polluted site corrodes. The result most people
get backwards: the spare on the shelf corrodes faster than the one that is
running, because a running server warms its own air and warm air at the
same water content is drier.

## The chain

Everything is in `twinkit/corrosion.py` (pure). `backend/app/siteair.py`
applies it to a finished trace; the engine never computes humidity, so the
power balance and the units check are untouched.

1. **Saturation pressure**, Magnus form with the Sonntag 1990 constants:
   `p_sat(T) = 6.112 exp(17.62 T / (243.12 + T))` hPa, −45 to 60 °C. Read
   from https://en.wikipedia.org/wiki/Dew_point on 2026-12-19 and checked
   against the steam-table rows at 0, 20, 35 and 50 °C on
   https://en.wikipedia.org/wiki/Vapour_pressure_of_water (within 0.3%).
2. **Water is conserved** as air warms:
   `RH_board = RH_in p_sat(T_in) / p_sat(T_board)`. No estimate in this step
   except the board temperature, taken as the inlet plus half the engine's
   front-to-back rise while powered and the inlet itself when off.
3. **Dew point** by inverting Magnus. A tick is `condensing` when the
   coldest part (CPU, accelerator, drives, and GPUs on an XR7620 that has
   them) is below it.
4. **Rate law**, relative:
   `g(T, h) = (h/50)^n (1 + β / (1 + exp(−(h − h_d)/w))) exp(−Ea/kT)`,
   with β = 10, h_d = 60%, w = 3, Ea = 0.3 eV. Copper n = 3; silver n = 1.
5. **Board rate** = coupon rate × (1 − filter efficiency) ×
   (u · g(board)/g(site) + (1 − u)), u the powered share of time.
6. **Life**: lognormal with σ = 0.8, median inversely proportional to the
   board rate, calibrated so that 0.1% of boards are lost in five years at
   each metal's G1 limit. The faster metal decides.

## What was read, and what it settled

- ASHRAE TC 9.9, "2011 Gaseous and Particulate Contamination Guidelines for
  Data Centers"
  (https://www.ashrae.org/File%20Library/Technical%20Resources/Publication%20Errata%20and%20Updates/2011-Gaseous-and-Particulate-Guidelines.pdf,
  opened 2026-12-19). Its Table 2 gives the ISA-71.04-1985 copper classes:
  G1 under 300 Å/month, G2 300 to 1,000, G3 1,000 to 2,000, GX above. It
  recommends silver under 200 Å/month and humidity under 60%, and reports
  failures in its survey at silver rates above about 200. It also says "the
  corrosion rate of copper is a strong function of relative humidity, while
  the corrosion rate of silver has lesser dependence on humidity".
- That sentence is why the two metals have different exponents here. The
  catalog item uses one cubic law for both.
- Not read: ISA-71.04-2013's silver classes above G1 (copper's bounds stand
  in above 200 Å/month); Dell's XR environmental tables (403). Dell's
  gaseous limits are quoted in the catalog item and were not re-read, so no
  Dell figure appears in the app.

## Estimates

Every constant in the rate law (n for each metal, β, h_d, w, Ea), σ, the
calibration point, and the half-rise board temperature. **A lifetime in
years from this model is illustrative.** The ratios between two sites, two
duty cycles or filtered and unfiltered are the results to quote, and the
summary's `lifeSensitivity` says how far each guess moves them.

## Results

Regenerate with `python3 tools/corrosion_tables.py` (add `--sweep`). The tool
is a second implementation: base-10 Magnus, a bracketing search for the dew
point, the standard library's normal distribution and a tanh step.
`twinkit/tests/test_corrosion.py` compares the two.

| Inlet | Off | 5 K rise | 10 K | 15 K |
|---|---|---|---|---|
| 30 °C, 80 % | 80.0 % | 60.3 % | 46.0 % | 35.4 % |
| 35 °C, 60 % | 60.0 % | 45.7 % | 35.2 % | 27.3 % |
| 15 °C, 90 % | 90.0 % | 65.7 % | 48.5 % | 36.2 % |
| 25 °C, 50 % | 50.0 % | 37.3 % | 28.2 % | 21.4 % |

Off against running, 30 °C and 80% at the inlet:

| Rise | Copper (n = 3) | Silver (n = 1) |
|---|---|---|
| 5 K | 3.4 x | 1.9 x |
| 10 K | 36.7 x | 12.1 x |
| 15 K | 73.9 x | 14.4 x |

Silver lifetimes at the coupon's own conditions (illustrative):

| Site | Å/month | Median life | Lost in 5 years |
|---|---|---|---|
| G1 limit | 200 | 59.2 y | 0.10 % |
| G2 limit | 1000 | 11.8 y | 14.04 % |
| G3 limit | 2000 | 5.9 y | 41.61 % |
| G3 with an 80 % filter | 400 | 29.6 y | 1.31 % |
| GX | 4000 | 3.0 y | 74.36 % |

Moving one guess at a time, the 10 K copper ratio (36.7 x) runs from 12 x
(n = 1) to 89 x (β = 30). Off is worse than on at every setting tried.

## Guided scenarios

- `coastal-cell-site` (30 °C, 80%, silver 600, copper 800 Å/month). The
  engine's own rise is 30.9 K, so mid-box air is at 34.5% and off/on is
  78 x for copper and 14.6 x for silver. Five-year loss: 0.0% always on,
  0.95% on half the time, 7.28% never on.
- `factory-chem-filter` (32 °C, 70%, silver 1,500, copper 1,800, an 80%
  filter, on 70% of the time). Loss 0.01% with the filter, 4.27% without.
- `cold-box-humid-day` (a box at −5 °C when 25 °C air at 80% arrives). Dew
  point 21.3 °C; a part stays below it for 290 s.

## Differences from the catalog item

| The item says | Built | Why |
|---|---|---|
| One law, n = 3 | Copper n = 3, silver n = 1 | ASHRAE's sentence above |
| "37 x at 10 K" | 36.7 x for copper, 12.1 x for silver | follows from the row above |
| 15 °C / 90% / 10 K gives 49% | 48.5% | both implementations agree on 48.46 |
| Steam-table check at 25 °C | Checked at 0, 20, 35, 50 °C | those are the rows on the page read |
| Humidity fields always on `Environment` | `rh_pct` absent means the model is off | every existing trace stays byte-identical |
| Flat summary fields | One nested `siteAir` object | omitted whole when off |
| Engine computes board humidity | `siteair.py` does it after the engine | the units check runs the engine on quantities; Magnus is a fit in plain numbers |
| Sensitivities through DCI-050's harness | `corrosion.sensitivities` | the harness was not needed for five constants |
| — | `set-humidity` event | the cold-box scenario needs weather to change |
| Lab "Cold spare or running spare?" | Built 2026-12-26 (below) | |

## The lab: cold spare or running spare? (built 2026-12-26)

Lab `cold-or-running-spare`, difficulty 3. The coastal cabinet of the guided
scenario (30 °C, 80 %, silver 600 and copper 800 Å a month, no gas filter).
The start is the cold spare: powered share `u` = 0, idle. The learner sets
`u` and the load.

- `siteWorkRateW ≥ 150`: the run's work rate times `u`, so a cold spare or
  an idle one earns nothing.
- `fiveYearLossPct ≤ 0.5` from `Summary.siteAir`.
- The site, the coupons and "no chemical filter" are criteria measured from
  the scenario (minimum inlet humidity over every `set-humidity` step).
- Objective: `siteWallW = u × mean wall W`, par 253 W, worst 370 W.

The 0.5 % limit and the 150 W-TDP floor are this lab's choices. They are set
so that a server switched off every night fails, on the loss line alone.

| Powered share `u` | Five-year loss |
|---|---|
| 0 | 7.28 % |
| 0.4 | 1.69 to 1.74 % |
| 0.5 | 0.95 to 0.99 % |
| 0.55 | 0.67 to 0.71 % |
| 0.6 | 0.45 to 0.47 % |

The spread in each row is the load, from idle to everything at 100 %: the
board's humidity settles between 34 and 45 %, so the hours decide and the
load barely does. 0.6 is the first 5 % step of the slider that passes. At 0.6
an idle sled already draws 220 W, so the cheapest work found is a busy few
hours: CPU 80 %, accelerators 60 %, memory and storage 0, which gives 0.45 %,
152.4 W-TDP and 252.7 W over the day (the reference).

Second implementation: `tools/corrosion_tables.py` has `five_year_loss` and
`break_even_fraction` (golden-section narrowing on its own lognormal). From
the engine's settled air rise alone it puts the break-even share between
0.55 and 0.6, and the lab passes 0.02 above it and fails 0.02 below
(`tests/test_zone_first.py`). The copy says what the item asked: every
powered hour costs wall watts, and a spare on a shelf in a sealed bag with
desiccant avoids both, which the model does not include. The years remain
illustrative.

## Wire

With `rhPct` set: `SimState.boardRhPct`, `dewPointC`, `condensing`;
`Summary.siteAir` (class, humidities, per-metal rates and lives, the
binding metal, five-year loss, sensitivities, note). Validation rule
`site-air` warns at 60% and above.
