# DellAlienwareArea51 — positive-pressure gaming-tower digital twin

Same architecture as the other twins in this repo, applied to the
**Alienware Area-51 Desktop** (2025 chassis, model AAT2250): Dell's full-tower
gaming flagship, 80 litres by Dell's figure (569.0 × 231.6 × 610.5 mm, up to
34.5 kg), with a standard-layout motherboard on an ATX12VO power supply (850 W
80 PLUS Gold or 1,500 W 80 PLUS Platinum), two DDR5 slots (up to 64 GB), a
240 mm or 360 mm liquid cooler with room for 420 mm, and graphics up to the
GeForce RTX 5090. It launched at CES 2025 on Intel's Core Ultra 200S and has
shipped since Q1 2025. At CES 2026 Dell announced a configuration with AMD's
**Ryzen 7 9850X3D** (8 cores, 96 MB L3 with 3D V-Cache, 120 W TDP), on sale
since early 2026; that is the build the trace plays.

The one idea: **every fan blows in.** Dell describes a positive-pressure
design: two 180 mm fans at the front, two 140 mm at the bottom and two or
three 120 mm at the top on the radiator are all intakes, each bank behind a
removable filter; the chassis is sealed against leakage; and heated air is
expelled through the rear passively, with no exhaust fan. That is a ledger,
and it closes on every step of the trace:

    intake  = front + bottom + top          (three fan banks, all filtered)
    exhaust = rear vent + slot vents        (no fan behind either)
    intake == exhaust
    pressure = (intake / K)^2 > 0           (the pressure at which the vents pass the intake)
    exhaust rise = heat / (0.569 W/CFM.K x intake)

Two hero counters exist to be zero: `exhaustFans`, counted from the engine's
fan table and not typed in, and `unfilteredIntakeCfm`, zero because a case
above room pressure leaks outward through every gap. The response also
carries `layouts`: the same balance for the case with a rear exhaust fan
added (a Gizmodo reviewer tried this and measured no major difference; the
sum stays positive) and for a counterfactual with the top and bottom fans
turned round, where the pressure goes negative and unfiltered air comes in.

The second candidate idea from the brief, the X3D processor's stacked cache,
is a catalog entry (`processor / ryzen7-9850x3d`) and a region description,
not the trace.

```
backend/   app/{models,anatomy,engine,catalog,usecases,leveling,tour,main,
           fancurves,supply}.py + tests/
frontend/  src/{api,types,level,airGlyphs,charts}.ts, App.tsx, components/{TowerView,
           AnatomyPage,CatalogPage,UseCasePage,AirflowControls,AirflowCounters,
           LevelControl,FanCurvePage,SupplyPage}.tsx
spec_psu.md  the supply model's derivation and where it differs from the catalog item
scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./scripts/start_all.sh` (backend :8090 background, frontend :5263
  foreground). Stop: `./scripts/stop_all.sh`.
- Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8090`. Trace endpoint is
  `GET /api/airflow` returning `AirflowResponse` (`trace` + `layouts`). Pages:
  `/` (trace), `#anatomy`, `#components`, `#usecases`, `#tour`,
  `#tour/<stepId>`, `#fancurves`, `#supply`, plus `#phase=<name>` / `#step=N`
  deep links. `GET /api/fancurves` and `GET /api/supply` are second answers
  beside the trace (sections below); neither changes it.

Phases: `off → spinup → boot → idle → load → ramp → peak → soak → cooldown`.

Key invariants (enforced in `backend/tests/`):

- **No fan ever blows out** — `exhaustFans == 0` on every step, equal to a
  count over `FANS`; the model field is constrained to zero.
- **Intake equals exhaust, exactly** — `intakeCfm == frontCfm + bottomCfm +
  topCfm`, `exhaustCfm == rearVentCfm + slotVentCfm`, and the two are equal on
  every step. Each bank term is that bank's flow at the step's fan speed.
- **No air enters unfiltered, and the reason is the pressure** —
  `unfilteredIntakeCfm == 0` and `pressurePa > 0` whenever air moves.
- **The pressure is solved, not set** — it is the pressure at which the rear
  openings, as orifices, pass the intake; each vent's own orifice flow matches
  its ledger term to within rounding. Pressure rises with the square of the
  flow, is lowest at idle and highest in the soak.
- **The general balance closes for any fans** — `airflow(in, out)` satisfies
  `fan_in + unfiltered_in == fan_out + passive_out`; adding a rear fan leaves
  the case positive; turning the top and bottom banks round makes it negative
  and draws unfiltered air.
- **Heat ledger** — `heatWatts == cpuWatts + gpuWatts + restWatts`; the
  processor never above AMD's 162 W socket limit, the card never above
  NVIDIA's 575 W; `exhaustRiseC` is heat over what the air can carry.
- **No heat without airflow** — the fans start before the machine boots, and
  every step that releases heat moves air.
- **The processor peaks while the game loads; the card peaks while it plays.**
- **The heat soak is the unique longest stage** — the heat is the peak's, but
  fan speed follows temperature, so airflow and pressure keep rising and the
  exhaust rise falls. A session is hours; every earlier step is seconds.
- **The fans run on** after the load is gone, still all intakes.
- **Geometry carries the lesson** (`tests/test_anatomy.py`) — no fan, filter
  or radiator is drawn in the rear band; the vents are alone on the rear face
  and are the engine's vents; the fan regions are the engine's fan banks, one
  per intake face; every bank has exactly one filter between it and the
  outside; every heat source lies between the intakes and the vents; the
  radiator sits directly inside the top fans; the graphics card is the
  largest heat source, over the floor fans and level with the slot vents.
- **Catalog and use cases agree with the engine** — the layout options are
  the engine's layouts and quote its sums; no use case runs a negative case.

## Scenario: the clogged bottom filter

`#scenario=clogged-bottom-filter` (`GET /api/airflow?scenario=…`,
`GET /api/scenarios`, 404 on an unknown id; add `&phase=half` to open at a
step). Five states at the session's peak load: clean, a quarter of the floor
filter's flow lost, half lost, fans raised to 70%, cleaned. At half lost the
floor bank gives 42 CFM against 84, the total is 246 against 288, the pressure
4.2 Pa against 5.8 and the exhaust rise 5.5 K against 4.7; both zero counters
stay zero. At 70% the total is 287 and the floor bank 49. The loss is a factor
on that bank's flow (`bank_cfm(..., clog)`), a crude estimate: a real fan loses
flow along its pressure curve. The other fans giving a little more as the
pressure falls is not modelled, and no card temperature is computed. The tour
and the fan-layout what-ifs stay on the normal session. Tests:
`tests/test_clog.py`.

Cleaning: Dell's maintenance video for this machine says "it's advised to
clean the filters every quarter", and the owner's manual describes a BIOS
reminder (Integrated Devices > Dust Filter Maintenance, 15 to 180 days,
disabled by default). Both were read on 2026-12-12 through a fetch tool that
returns a summary with short quotes. An earlier version of this twin said no
interval was published.

- Dell — Maintaining a fan filter (Area-51 video and transcript): three fan filters, compressed air and microfibre cloth, clean every quarter:
  <https://www.dell.com/support/contents/en-us/videos/videoplayer/maintaining-a-fan-filter/6360773106112>
- Dell — AAT2250 Owner's Manual: setting the Dust Filter Maintenance interval in the BIOS (15 to 180 days, disabled by default):
  <https://www.dell.com/support/manuals/en-us/alienware-area-51-aat2250-gaming-desktop/alienware-area-51-r8-owners-manual/setting-the-dust-filter-maintenance-interval-in-the-bios?guid=guid-3a582550-aef6-4bcb-8526-06b49336a694&lang=en-us>

Tour: eight beats, 248 s, signature step `every-fan-blows-in` (pinned to the
`peak` trace step; the script's figures are checked against the engine).

## What is sourced, what is illustrative, what is unpublished

- Sourced and cited in the anatomy `sources`: positive pressure with intake
  fans only and passive rear exhaust; fan sizes and positions (2 × 180 mm
  front, 2 × 140 mm bottom, 2 or 3 × 120 mm top); three removable filters; a
  sealed chassis (gaskets and fitted panels); the reviewer's added rear fan
  making no major difference; chassis dimensions, weight and volume; supply
  options; cooler sizes; memory and storage limits; the 9850X3D configuration
  and its availability (Notebookcheck); the RTX 5090's 575 W total graphics
  power and 32 GB (NVIDIA's specification page, opened and read).
- Not verified from a source opened for this twin: the Ryzen 7 9850X3D's
  figures (8 cores / 16 threads, up to 5.6 GHz, 96 MB L3, 120 W TDP). They
  come from search-result summaries of reviews and retail listings; AMD's
  page timed out and the reviews returned headlines or 403. The copy says so
  on the processor region and stat. The 162 W socket limit is AMD's usual
  1.35 × TDP, not a figure read from AMD.
- Dell's claims, labelled as Dell's wherever they appear (tested): 25% more
  airflow, up to 13% cooler and 45% quieter, measured by Dell against its two
  previous Aurora desktops with comparable parts. One reviewer (Gizmodo)
  found the machine loud at full load and could not verify the comparison.
- Illustrative: every airflow figure in CFM (480 at full speed in the twin),
  the case pressure and the vent constant behind it, the 80 / 20 split
  between the rear vent and the slot vents, fan speeds per step, per-step
  watts between the published limits, the 75 W allowance for everything but
  the processor and card, and all timings.
- The twin's reading, said so in the copy: that the three filters sit one
  outside each fan bank; that the vented slot covers are a second passive
  exit; the supply's position in the drawing; the 162 W socket limit as AMD's
  usual 1.35 × TDP for a 120 W AM5 part; in the clogged-filter scenario, the
  25% and 50% flow losses, their being the same at every fan speed, and the
  step up to 70% fan speed.
- Unpublished: any Dell airflow, static-pressure or acoustic figure in
  absolute units; fan curves and speeds; radiator capacity; how much flow a
  dirty filter takes away, or how long one takes to clog; a maximum card
  length.
- Not modelled: leakage paths upstream of the heat sources (bypass flow),
  filter loading over time (the scenario below sets a loss, it does not grow
  one), thermal mass (the soak is one step, and the
  cooldown's exhaust rise is the steady-state figure), fan and system
  impedance curves in the trace (the `#fancurves` page solves the case with
  estimated ones), acoustics, altitude.
- A discrepancy left visible: Dell says 80 L; Gizmodo's review says 85 L. The
  twin uses Dell's figure.

Where research changed the brief: the brief suggested air leaves "through the
graphics card". No source says that. Dell says heated air is expelled out of
the back; the twin draws the main rear vent and the vented slot covers and
labels the split as its own. The brief's "exhaust fans exists to be 0" stands
and is supported by Dell's description and three independent reports.

Sources opened and read: Dell's AAT2250 product page (Intel configuration
only; none of the airflow claims appear on it, so those rest on launch
coverage quoting Dell), Engadget's launch article, Gizmodo's review, Full
Cleared's availability article, Notebookcheck's 9850X3D article, and NVIDIA's
RTX 5090 specification page.

Sources listed in the anatomy `sources` but not opened, and labelled so
there: TweakTown's 9850X3D article (403; a search summary only), Tom's
Hardware's 9850X3D review (headline only), AMD's 9850X3D product page
(timeout, twice), and Windows Central's article on the cooling design
(headline only; a search summary of it supplied the fan positions, which
Engadget corroborates). Also tried and not listed: PC Gamer's launch article
(headline only), TechPowerUp's launch post (403), Guru3D's 9850X3D review
(403), a Memory Express listing (403).

Cross-references: `DellPowerEdgeXR9700/` (the opposite extreme: no outside
air through the enclosure at all), `DellProMaxTowerT2/` (how the supply's
rating bounds the graphics card; not repeated here), `PhysicsClient/` (whose
desktop tower is the control group for laptop thermal limits, as a
simulator), `DellAlienware/` (the laptop power path under the same brand),
`DellAlienwareOLED39/` (the monitor this machine drives), `GPU/` (what the
card does with the power).

## Photos

None. Wikimedia Commons was searched on 2026-11-27 by product name, product family and part type. One candidate was read and declined; `images.json` records which and why. Nothing else openly licensed shows this product, so the tour keeps the schematic.

## The air on the map

The airflow page draws one arrow per fan bank and rear opening, as wide as its
CFM, a 0 to 16 Pa pressure column with the square law p = (Q / 120)², and ticks
along the seams that point out while the case is above room pressure. The chips
above the map redraw it for the other two fan layouts at full speed (a what-if;
the trace does not change). The geometry is `frontend/src/airGlyphs.ts`, tested
by `npm test` against figures saved from the backend. Every CFM figure is
illustrative, so the widths show proportions, and the ticks mark where a sealed
case can still leak, not measured leaks.

## Fan curves and filling filters

`#fancurves` (`GET /api/fancurves`, `backend/app/fancurves.py`) solves the
same case with a straight-line fan curve per bank, `Q = Q_free·s·(1 − ΔP /
(P_max·s²))`, a filter drop `R·Q²`, and the trace's own vent constant, by a
bisection on case pressure with a bisection per fan inside it. The trace
treats each fan as a fixed flow, so at full speed it says 480 CFM, 16 Pa and
a 2.8 K exhaust rise at 770 W. With fan curves:

| Full speed | Air in | Front / bottom / top | Case pressure | Exhaust rise at 770 W |
|---|---|---|---|---|
| The trace (fixed flows) | 480 CFM | 220 / 140 / 120 | 16 Pa | 2.8 K |
| No filter fitted | 313 | 145 / 102 / 66 | 6.8 | 4.3 |
| Clean filter (10 Pa at free flow) | 274 | 126 / 89 / 59 | 5.2 | 4.9 |
| Dusty (30 Pa) | 228 | 105 / 74 / 50 | 3.6 | 5.9 |
| Loaded (60 Pa) | 191 | 88 / 61 / 42 | 2.5 | 7.1 |
| Heavily loaded (100 Pa) | 162 | 74 / 52 / 36 | 1.8 | 8.4 |

At the session's peak fan speed, 60%, a clean filter gives 164 CFM where the
trace says 288. With the 55 CFM rear fan added the case is still positive at
every loading (5.4 Pa with no filter, 0.85 Pa heavily loaded); with the top
and bottom banks turned round it is negative at every loading. A filling
filter costs cooling before it costs pressure: clean to heavily loaded, the
exhaust rise goes from 4.9 to 8.4 K while the case is still 1.8 Pa above the
room.

All estimates: the shut-off pressures (20, 25 and 15 Pa), the rear fan's
25 Pa, the 10 Pa clean-filter drop and the loading steps. The free flows and
the vent constant are the trace's illustrative ones. **The trace, the tour,
the layout rows and the clogged-filter scenario still use fixed flows**, so
the two pages disagree on purpose and the page shows the trace's row beside
its own. Tests: `tests/test_fancurves.py`.

## The supply on a millisecond clock

`#supply` (`GET /api/supply`, `backend/app/supply.py` on `twinkit/psu.py`)
asks whether the supply shuts down on the card's short spikes, how long it
holds through a mains dropout, and how much heat it adds. `spec_psu.md` has
the derivation; `tools/psu_tables.py` recomputes every figure without
twinkit.

The trip point and the filter of a desktop supply are not published, so the
page does not pick them. For filters of 1 to 20 ms it takes the lowest trip
point that would pass Intel's excursion test and evaluates the trip rate
there, with spikes no larger than PCI-SIG lets a card draw:

- 1,500 W Platinum and a 1,000 W supply (NVIDIA's required system power for
  the RTX 5090; not a Dell option): no single allowed spike reaches the trip
  point, at the session's 770 W peak or at 812 W.
- 850 W Gold at 770 W (91% loaded): 2.1 to 27 trips an hour on those
  settings; 6.8 to 58 at 812 W.
- Hold-up 18.8 ms (850 W) and 33.1 ms (1,500 W) at 770 W, with the bulk
  capacitor sized to meet Intel's 17 ms at full load.
- Supply heat at 770 W: 109 W (850 W Gold) or 68 W (1,500 W Platinum), at the
  80 PLUS minimum efficiencies.

Read on 2026-12-19: Intel's ATX12VO design guide 2.0 for the excursion rows,
the card limits and the hold-up time; NVIDIA's RTX 5090 page for 575 W and
1,000 W; the 80 PLUS efficiency points from Wikipedia's table. Estimates: the
spike statistics (20 a second, 1.4 times the card's rating, 0.5 ms; no
capture of this card was read), the capacitor, and the single first-order
filter itself. Not read: which supply Dell fits with the RTX 5090, and
whether Dell's supplies were tested to Intel's rows. The rates count one
spike at a time; overlapping spikes add to them (1.7 times in the worked
1 ms case). One thing the page shows about the trace and does not change:
the trace allows 75 W for everything but the processor and card, supply
losses included, and the supply alone loses about that or more.

- Intel, PSU Power Excursion (Tables 3-3 and 3-4):
  <https://edc.intel.com/content/www/us/en/design/products-and-solutions/processors-and-chipsets/alder-lake-s/atx12vo-12v-only-desktop-power-supply-design-guide/2.0/psu-power-excursion/>
- Intel, PCIe Add-in Card Power Excursions (Table 3-1):
  <https://edc.intel.com/content/www/us/en/design/products-and-solutions/processors-and-chipsets/alder-lake-s/atx12vo-12v-only-desktop-power-supply-design-guide/2.0/pcie-add-in-card-power-excursions/>
- Intel, Voltage Hold-Up Time (17 ms):
  <https://edc.intel.com/content/www/us/en/design/products-and-solutions/processors-and-chipsets/alder-lake-s/atx12vo-12v-only-desktop-power-supply-design-guide/2.0/voltage-hold-up-time-required/>
- Wikipedia, 80 Plus (the programme's efficiency table):
  <https://en.wikipedia.org/wiki/80_Plus>
- Wikipedia, ATX (ATX 3.1 lowers hold-up to 12 ms; shown for comparison, not used):
  <https://en.wikipedia.org/wiki/ATX>

Tests: `tests/test_supply.py`, `twinkit/tests/test_psu.py`.

## Air density (DCI-320)

`GET /api/aircheck?roomC=&altitudeM=` works the session's exhaust rises on dry
air at the room's temperature and height (`twinkit.air.density`) beside the
trace's constant 1.2 kg/m³. It is a table and not a setting on the trace,
because the narration quotes the constant's figures. The page does not call it.

The standard atmosphere's pressure formula (https://www.engineeringtoolbox.com/air-altitude-pressure-d_462.html) and
the gas constant of dry air (https://en.wikipedia.org/wiki/Density_of_air) are as
`twinkit/air.py` read them on 2026-12-19.
