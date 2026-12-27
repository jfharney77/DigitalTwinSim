# Keep or replace: the carbon break-even (DCI-055)

Code: `backend/app/breakeven.py` (pure arithmetic), assembled by
`replacement()` in `backend/app/engine.py`, served in the run's `summary`
(`breakevenSaving`, `refreshCurve`, `replacement`). Tests:
`backend/tests/test_breakeven.py`. The trace and the log are untouched.

## The question

A laptop still works. A new one uses a fraction `s` less electricity.
Is replacing it now better on carbon?

## Derivation

Compare two futures over the `L` years the new device would be kept.

- Keep: the old device runs for `L` years and emits `u · L`, where
  `u = annual_kwh × grid` is its yearly use-phase carbon (kgCO2e/year).
- Replace: a new device is made, emitting `E`, and runs for `L` years
  emitting `(1 − s) · u · L`.

Replace minus keep is `E − s · u · L`. It is zero at

```
s* = E / (u · L)
```

Below `s*` the replacement adds carbon; above it, it saves carbon. `s` cannot
exceed 1 (a device that draws nothing), so **`s* ≥ 1` means no replacement can
pay back**. The old device's own embodied carbon is already spent in both
futures and cancels.

`E` is `embodied_kg` (280) with the recycled-chassis saving applied when that
box is ticked (246.4), the same expression the ledger uses. **`L` is
`first_owner_years`**: the twin's only statement of how long an owner keeps a
device, and the spec's table uses the same 4 and 5.

### Checks

- Units: kg / (kg/year × year) is a pure fraction.
- Limits: `s* → ∞` as the grid gets clean or usage falls; `s*` halves when
  `u` or `L` doubles (tested); at `s = s*` the saving `s · u · L` equals `E`
  exactly (tested).
- Hand calculation: coal, 200 kWh. `u = 200 × 0.85 = 170`. Over 4 years,
  `680`. `280 / 680 = 0.412`. With the recycled chassis, `246.4 / 680 = 0.362`.
- The six rows of the spec's table reproduce to two decimals from the twin's
  constants, both directly and through the engine's summary.

| Grid | kWh/yr | u | s*, L = 4 | s*, L = 5 |
|---|---|---|---|---|
| clean | 60 | 3.0 | 23.33 | 18.67 |
| clean | 200 | 10.0 | 7.00 | 5.60 |
| average | 60 | 21.0 | 3.33 | 2.67 |
| average | 200 | 70.0 | 1.00 | 0.80 |
| coal | 60 | 51.0 | 1.37 | 1.10 |
| coal | 200 | 170.0 | 0.41 | 0.33 |

Average grid, 200 kWh, 4 years is exactly 1.00: the summary reports it as
"cannot pay back", because `s < 1` strictly is what a real device can do.

## How much the answer rests on the embodied estimate

`embodied_kg` is an estimate. Its source cites 209 to 364 kgCO2e, now also
constants (`embodied_low_kg`, `embodied_high_kg`). The summary carries `s*` at
both ends and sets `verdictRestsOnEstimate` when the ends disagree about
`s* < 1`; the panel then says the answer rests on a guess.

DCI-055 said only one table cell changes verdict across that range. Working
the table through finds three, and the test pins all three:

| Row | s* at 209 kg | s* at 364 kg |
|---|---|---|
| average, 200 kWh, L = 4 | 0.75 | 1.30 |
| average, 200 kWh, L = 5 | 0.60 | 1.04 |
| coal, 60 kWh, L = 5 | 0.82 | 1.43 |

Two caveats on the range itself. The 209 and 364 figures are whole-life
footprints quoted in the existing constant's source, not manufacturing alone.
The 209 was re-read: Dell's Latitude 7290 report (December 2018) gives
209 kgCO2e +/- 45 over a 4-year EU life at 17.5 kWh a year
(https://i.dell.com/sites/csdocuments/CorpComm_Docs/en/carbon-footprint-latitude-7290.pdf).
The Latitude 5420 report behind 364 was not located and stays as the earlier
source quoted it. The two Dell reports that were read (below)
put manufacturing at 77.8 % of 250 kg (about 195 kg, Latitude 5480) and 83.0 %
of 290 kg (about 241 kg, Latitude 5440), so 280 kg is on the high side for a
14-inch Latitude and every `s*` here is, if anything, a little high.

## The second-life line

If the old device goes on to a second owner and that keeps a new laptop from
being made, the replacement is credited the avoided manufacture:

```
s*_second = (E − E_displaced) / (u · L),   E_displaced = refurb_success × E
```

`refurb_success` is the twin's own refurbishment odds for the chosen design
(0.35 sealed, up to 0.80 with all three repair-friendly choices). No new
constant is introduced. Two assumptions are stated in the panel, because this
is the largest judgement in the calculation:

1. Every successfully refurbished laptop displaces exactly one new purchase.
   Real displacement is lower; some second-hand devices are additional.
2. The second owner's electricity is not counted. If the second owner uses
   the machine as much as the first did, the efficient laptop has only moved
   from one desk to another and total electricity is unchanged, so the true
   break-even is higher than this line.

Read the line as the most favourable case for replacing, not as a forecast.

## The refresh interval

A fleet policy "replace every `T` years" over a horizon of `H` years, where a
device bought in year `y` uses `(1 − γ)^y` of what one bought today uses:

```
C(T) = Σ_{k=0}^{⌈H/T⌉−1} [ E + u0 · (1 − γ)^{kT} · min(T, H − kT) ]
```

`H` is the run length in whole years (8 for the lifecycle runs, at least 1).
`best_refresh` evaluates `T = 1..H` and returns the minimum; a tie goes to the
longer interval. The service years of the devices sum to `H` for every `T`
(tested for every `H` from 1 to 8), so each year of the horizon is covered by
exactly one device.

Checks: with `γ = 0` the use term is `u0 · H` for every `T`, so
`C(T) = ⌈H/T⌉ · E + u0 · H` and never refreshing wins (tested). A hand case:
`E = 100, u0 = 50, γ = 0.1, T = 2, H = 4` gives `(100 + 100) + (100 + 81) =
381` (tested). At `γ = 0.30` on coal at 200 kWh the minimum moves inside the
horizon (tested), so the curve is not built to say "never".

### γ, the yearly efficiency gain

`device_efficiency_gain_per_year = 0.045`, an **estimate**. Two Dell product
carbon footprint reports were read on 2026-12-05:

- Latitude 5480, report produced December 2018: yearly TEC 25.06 kWh.
  https://i.dell.com/sites/csdocuments/CorpComm_Docs/en/carbon-footprint-latitude-5480.pdf
- Latitude 5440, report produced February 2023: yearly TEC 19 kWh. Read from a
  reseller-hosted copy of Dell's PDF.
  https://cdn.iceshop.nl/objects/mmo_110478059_1701772404_325_998574.pdf

The ratio is 0.758. Over the six model generations between them that is 4.5 %
a year; over the 4.2 years between the report dates it is 6.4 %. Two machines
with different configurations are not a trend: the 12-inch Latitude 7290,
reported the same month as the 5480, assumes 17.5 kWh, already below the 2023
5440, and a search excerpt (not read in full) put the 2013 Latitude E5540 at
15.39 kWh, lower than either. Size and configuration move TEC more than the
year does. The panel
says the figure is an estimate.

At 4.5 % a year, "keep one device for all 8 years" is the minimum for every
grid and usage the sliders allow, including coal at 200 kWh where `s*` is
0.36. The two results agree: `s*` says a replacement *could* pay back if it
used 36 % less, and four years of progress at 4.5 % a year delivers about
17 %.

## What the model does not capture

- Carbon only. Performance, security support, repair cost and failure risk
  are separate reasons to replace a machine, and the panel says so.
- A constant grid. A grid that gets cleaner over the new device's life lowers
  `u` and raises `s*`.
- The old device's energy use getting worse with age, or the new device being
  used more because it is faster (rebound).
- The fate of the old device beyond the second-life line: no recycling credit,
  no end-of-life emissions.
- The mid-life parts (battery, RAM, port) and whole-device replacements the
  ledger books for sealed designs. The break-even compares manufacture with
  electricity and nothing else; a sealed design's forced replacements are in
  the trace, not here.
- The refresh curve holds the same `E` for every future purchase and treats
  the first purchase at year 0 as a device of today's efficiency.
- Whole years only, and no discounting of later emissions.
- Every input is an estimate already labelled as one in the constants table.
  The break-even inherits them.

# The second life is a chance (TI-048)

Code: `expected_ratio()` and `second_life()` in `backend/app/engine.py`; the
summary's `expectedCarbonPerUsefulYear`, `expectedUsefulYears` and
`secondLife`. Tests: `backend/tests/test_second_life.py`.

At hand-off a design has refurbishment odds `p` (0.35, plus 0.15 per
serviceable choice; both estimates). The run is computed twice, once with a
second owner and once recycled, and the headline is

```
(p · C_second + (1 − p) · C_recycled) / (p · Y_second + (1 − p) · Y_recycled)
```

a **ratio of expectations**: the carbon of 100 such laptops over their years
of service. The expectation of each device's own ratio was not chosen; it
would give a short-lived device the same weight as a long-lived one. With a
4-year first owner in the 8-year run, expected useful years are `4 + 4p`.

The trace draws one branch, set by `secondLifeOutcome`: `likely` (a second
life when `p ≥ 0.5`), `yes` or `no`. `carbonPerUsefulYear` in the states and
the summary is that branch's figure, one possible outcome.

## Which way better odds move it

With the part events held fixed, raising `p` lowers the headline only if a
second-life year costs less carbon than a first-owner year. That holds for
every design with a 4 or 5 year first owner. It fails for one design: modular
ports only, handed on after 3 years, where the battery and the RAM both fail
in the second owner's hands and each costs a whole device. There a second
life is worse per year than recycling, and the headline rises with `p`. The
function is continuous in `p` in both cases.

## Graded labs

Labs read the expectation for carbon per useful-year and for delivered use,
whatever the drawn outcome. The crossover year is a date on one ledger, so it
is read off the likelier branch.
