# PhysicsXR — PowerEdge XR rugged-edge physics simulator

Product #2 of `physics_specs/10-additional-products.md`: the Dell
PowerEdge XR-series (XR8000 sled-based, XR4000 stackable) as an
interactive physics model. Built on the `DellPowerEdgeR760Thermal/`
template — deliberately, because that is the product story:

**The one idea: the R760's thermal engine with the environment sliders
unlocked to hostile ranges.** A data-hall server's inlet slider stops at
45 °C; this one runs −25…65 °C, accumulates dust on a front filter over
sim-months (raising the airflow resistance the fan wall must overcome, so
the same cooling costs more rpm and rpm costs its cube in watts), exposes
a vibration class that taxes spinning drives and spares SSDs, and hangs
off a single-phase site feed that browns out — where ride-through is
arithmetic (I = P/V against the PSU input limit), so the same sag idles
through at 2 A and trips at full load.

## Run

```
./PhysicsXR/scripts/start_all.sh    # backend :8040 background, frontend :5213 foreground
./PhysicsXR/scripts/stop_all.sh
```

- Backend tests: `cd PhysicsXR/backend && . .venv/bin/activate && python -m pytest -q`
- Frontend build: `cd PhysicsXR/frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8040` (`API_TARGET` overrides).

`POST /api/simulate` takes a Scenario (config + workload dials +
environment + timed events) and returns Validation[] + SimState[] trace +
LogEntry[] + Summary; `GET /api/simulate` runs the default (cell-site
build, RAN workload). Other endpoints: `/api/anatomy`, `/api/constants`,
`/api/presets/{configs,workloads}`, `/api/scenarios`, `/api/explain`,
`/api/levels`. The engine is pure (AST-checked: no fastapi/time/random/
IO); the playback clock lives in the frontend.

## Invariants (pytest, house style)

- **Power balance every tick**: component powers sum to DC; AC = DC ÷
  η(load) on the Titanium-class curve.
- **Heat balance at steady state**: ΔT = DC/(ṁ·cp) — the IR7000 identity
  inside one short-depth box.
- **Phoenix throttles where Fargo idles its fans** — one config, two
  climates (the spec's headline scenario).
- **The fouled filter throttles where a clean one survives** the same
  heat wave; fouling costs fan power at constant work.
- **The same brownout rides through at idle and trips at full load**;
  deep sags are lights-out regardless.
- **Vibration taxes HDDs and spares SSDs** — a performance tax, not a
  failure event.
- The rated envelopes (−5…55 °C standard, −20…65 °C select extended) are
  pinned as *documented, not estimated* constants — as are the XR8000's
  205 W CPU ceiling (195 W in the 65 °C classes), its eight DIMM slots,
  and the altitude derating (from 900 m; 1 °C per 80 m in the −5…55 °C
  class, 1 °C per 58 m in the extended class).

## Honesty

Sourced facts (fact-checked 2026-09 against the Dell XR-Series spec sheet,
Jan 2026 Rev. A01, the XR8000 spec sheet, and the XR8000r/XR8610t/XR8620t
Technical Guide — all cited in `/api/anatomy` sources): the −5…55 °C
standard envelope; the −20…65 °C extended envelope, which Dell offers only
on the 2U XR8620t sled with CPUs to 195 W, dual extended-temperature PSUs,
and the Heater Manager option for cold starts; "MIL-STD tested and NEBS
Level 3" positioning (Dell's wording — the XR8000 guide itself lists only
the telco standards); the 205 W CPU maximum and its 125/150/185/205 W SKU
classes; eight DDR5 slots per XR8000 sled and four DDR4 per XR4000 sled;
four fans in the 1U sled; altitude derating from 900 m. Everything else —
fouling rates, vibration derates, fan curves, PSU input margins, XR4000 CPU
wattage classes — is an estimate and is labeled as such in
`backend/app/constants.py`, through to the UI.

**Where the model is a composite, not a Dell sled:** the real XR8000 and
XR4000 take M.2 flash only, so the HDD build is a thought experiment; the
XR8000's dust filter is an optional chassis bezel (otherwise Dell asks the
cabinet to filter); its two PSUs live in the chassis and feed up to four
sleds; and its AC supplies are 1400 W (1050 W at 100–120 V) and 1800 W
(200–240 V only) — the 800 W and 1100 W units are −48 V DC. The sim keeps
one sled, one feed (AC or a battery), and PSU sizes as classes.

**What we don't model:** CFD; per-core DVFS; cold starts (Dell's guide
gives the CPU, chipset, and DIMMs 0 °C minimums and forbids a cold start
below +5 °C without Heater Manager — the real reason the lower rating
exists); liquid water after it has condensed (the optional site-air model
flags the dew point and estimates corrosion, below); filter media chemistry; on the −48 V battery feed, temperature,
hysteresis, supply restart and battery ageing; acoustics. Correct relationships and orders
of magnitude, not a service manual.

## The -48 V battery and the long cable (TI-042)

`config.feed="dc48"` swaps the AC line for a battery behind a cable, with
`cableOhm` (loop resistance, 0 to 1, default 0.2), `batteryAh` (default 100)
and `batteryStartPct` (charge at t=0, default 100). The default `ac` answers
are unchanged, and none of the new fields is sent for them.

Each tick the supply takes constant power `P`, so its input voltage is the
larger root `V = (V_batt + sqrt(V_batt^2 - 4PR)) / 2` and the current is
`P / V`. Battery watts equal supply watts plus `I^2 R`. Three things end a
run, each with its own log line: the supply's input reaches 40 V; the
battery reaches 42 V and the site's disconnect opens; or `P > V_batt^2 / 4R`
and the cable cannot deliver the load. The first two are measured at
different places. At 800 W and 0.2 ohm the supply stops with the battery at
44 V, and the charge between 44 and 42 V is never used.

The guided scenario `long-cable` runs the cell-site build at full load on
12% charge behind 0.3 ohm: the supply drops out near t+970 s with the battery
at 44.4 V and about 6% of the charge stranded. At 0.15 ohm it lasts to about
t+2450 s; at 0 the disconnect ends it near t+2680 s.

What is Dell's: the XR8000's 800, 1100 and 1400 W DC supplies rated -48 to
-60 V ([spec sheet, read from a reseller's copy](https://static1.squarespace.com/static/658db969e8a5d40ba59d6974/t/6591c22431959123a24a5f77/1736461474170/poweredge-xr8000-spec-sheet.pdf); the
[technical guide](https://www.delltechnologies.com/asset/en-us/products/servers/technical-support/poweredge-xr8000-technical-guide.pdf) refused the request with HTTP 403). Everything else
is an assumption: the 40 V dropout (Dell's is not in anything read; another
maker's 800 W unit, the [Bel PET800-12-074xD](https://belfuse.com/resources/datasheets/powersolutions/ds-bps-pet800-12-074xd.pdf), operates from -40 to
-72 V and turns off at -37 to -41 V), the 42 V disconnect setting, the
discharge curve, the cable, and the AC efficiency curve reused for the DC
supply. The dropout sits below Dell's rated range, so a real unit below 48 V
is outside its rating. The supply is taken as latched off; a real one may
restart and drop again. A line-sag event does nothing on this feed, the labs
stay on AC, and the XR4000 and XR7620 run the same feed model with a warning
that their supplies were not checked. The battery is deliberately simple:
`PhysicsRackPower` models one in detail (DCI-093).

## PowerEdge XR7620: who sets the ceiling (DCI-107)

A third platform, `platform="xr7620"`: a short-depth 2U server with two
sockets, six fans and room for two double-width cards behind the
processors. Its lesson is a rule table, not a temperature. Dell's thermal
restriction tables rate the build: 55 °C with no full-length card, 45 °C
with a pair of A100, A30, A800 or Intel 300 W cards, 40 °C with L40S, and
without a card the drives or the optics can be the binding part. Above
900 m each class loses ground at its own slope.

- `backend/app/xr7620_rules.py` holds the tables on the shared
  `twinkit.restrictions` type and `ceiling_c(cfg, altitude_m)`, which returns
  the limit, the binding part and its table. `tests/test_xr7620_rules.py`
  pins DCI-107's six-row worked table at sea level and at 1,500 m.
- `backend/app/lesson.py` adds the ceiling to the `Summary`, a log line
  at the start and at every change of inlet temperature, and the margin
  line below. The engine does not
  read the tables, and the twin does not claim they were derived from
  temperatures like its own.
- `GET /api/anatomy?platform=xr7620` serves that server's map (two sockets,
  six fans, two GPU bays) on the same 100×46 canvas.
- Presets `xr7620-video`, `xr7620-l40s`, `xr7620-no-gpu`; guided scenario
  `who-sets-the-ceiling`.
- Rules: `xr7620-ceiling`, `xr7620-cards` (two double-width cards at most,
  350 W per GPU cable), `xr7620-card-cpu` (A2 or L4 cards beside
  full-length cards with processors over 185 W, Table 6; on the
  rear-accessed side over 205 W, Table 9), `xr7620-psu`.
- The margin line: once a step of the inlet inside the ceiling has lasted
  four card time constants, `lesson.py` logs the air the engine delivers to
  the cards (the card's temperature less its own rise) against the ambient
  limit NVIDIA publishes for the card. In `who-sets-the-ceiling` that is
  49.1 °C against the A30's 55 °C, +5.9 °C. Only the A30 and A100 80GB have
  a brief that was read; the L40S, A800 and Intel card get no line.
  Reading NVIDIA's "ambient" as the air entering a passive card is the
  twin's, and the airflow behind it is an estimate.

**Where the tables come from.** The *Installation and Service Manual*'s web
topics on dell.com: "Thermal restriction matrix" (Tables 1 to 13),
"Environmental specifications", "GPU specifications", "PSU specifications"
and "Cooling fan specifications". The table numbers in the twin are the
manual's. They were first read on 2026-12-10 as flattened text, which lost
the merged cells; on 2026-12-29 the page was opened in a browser and each
table read as drawn, which closed the two points that had stayed open. The
technical guide DCI-107 was specified from (Rev. A03) has never been
fetched, and nothing in the twin rests on it but "N+1" (below). What the
manual settled:

- **Classes and slopes**: A2 10 to 35 °C (1 °C per 300 m above 900 m), A3
  5 to 40 °C (175 m), A4 5 to 45 °C (125 m), Edge1/Edge2 −5 to 55 °C
  (80 m); 3,048 m maximum; no cold start below 5 °C. As transcribed.
- **Table 48 against Table 49 is settled for Table 49.** The manual's
  Table 1 (front, no full-length card) runs the 125 W 4509Y, the 165 W
  4416+ and the 185 W 5418Y and 6426Y on the standard heat sink through
  Edge2; nothing in it holds A3 to processors under 185 W or A4 to 120 W.
  The 195 W 6526Y is supported through A4 and not at Edge1 or Edge2, the
  225 W 6448Y at A2 only. Before this, the twin held 195 W builds to 35 °C;
  they now reach 45 °C.
- **The L40S processor limit is not the L40S's.** No table ties a card to
  a processor wattage. The "CPU ≤ 185 W" condition is Table 6's, on the A2
  and L4 rows beside full-length cards. With full-length cards, Table 4
  holds a 195 W part to A2 (35 °C) and reads "Not supported" twice across
  A2 to A4 for the 225 W part, which the twin takes as refused. The old
  rule that rejected any full-length build over 185 W is gone; the ceiling
  carries it.
- **Full-length cards remove the Edge classes.** Tables 4 to 6 have A2 to
  A4 columns only, so every full-length build is capped at 45 °C whatever
  else is fitted, and the card is named as the part that refuses Edge1.
- **Table 6's card cells.** One cell, "Support up to 45°C.", is merged across
  the A100 80G, A30, A800 and Intel Ponte Vecchio rows; the L40S has its own
  row at 40 °C. Until 2026-12-29 the log carried a caveat that the four might
  read 40 °C; it is gone.
- **A part with no row is unrestricted in that table's classes.** Table 6
  lists cards, U.2 drives and COMM cards only; Table 9 has no E3.S or SFP
  row. This is the twin's reading of Dell's convention.
- **Rear-accessed, no full-length card.** "Rear accessed
  configuration supports only up to 45°C"; Table 7: 195 W and 225 W parts
  at A2 only, 185 W and below through A4 (read from the 5418Y row);
  Table 9: A2/L4 to 35 °C with processors of 205 W or less, M.2 and 2.5-inch
  NVMe to 35 °C, 70 °C optics not supported, 85 °C optics to 45 °C.
- **Rear-accessed with full-length cards** (added 2026-12-29). Table 12 holds
  all five cards to 40 °C, so cabling the chassis from the rear costs an A30
  or A100 build 5 °C; A2 and L4 cards beside them are not supported, and M.2
  and 2.5-inch NVMe drives stop at 35 °C. Table 10 gives the processors the
  same rows as Table 4. Before this, such a build had no ceiling.
- **Not modelled from the manual**: the memory tables (2, 5, 8, 11; the
  twin has no DIMM size), "Two PSUs are needed in redundancy mode above
  50°C ambient", and the 1U-heat-sink rule (no operation above 45 °C).
- **Product page against the manual**: the page names only 4th Generation
  processors and a "2 x 300 W" double-width limit; the manual's GPU page
  also says 300 W double-width, while its Table 6 names the "L40S 350 W"
  and the cable limit is 350 W. The twin offers the L40S.
- A part ceiling is derated with the slope of the class it falls in. The
  manual gives slopes for classes only, so this is the twin's assumption
  (`twinkit.restrictions.slope_class`), and the read-out says so.
- The processor tiers (125, 165, 195, 225 W) each stand for one of the
  manual's rows; Table 1 also lists 150 W and 185 W parts.

Sources for this section (how each was read is in `sources.json`):

- Manual, thermal restriction matrix: https://www.dell.com/support/manuals/en-us/poweredge-xr7620/xr7620_ism/thermal-restriction-matrix?guid=guid-639b17ea-dc02-471c-aa73-210a11193469&lang=en-us
- Manual, environmental specifications: https://www.dell.com/support/manuals/en-us/poweredge-xr7620/xr7620_ism/environmental-specifications?guid=guid-bec4b1ba-eae2-44a9-8aa0-4ba92c95c0e7&lang=en-us
- Manual, GPU specifications: https://www.dell.com/support/manuals/en-us/poweredge-xr7620/xr7620_ism/gpu-specifications?guid=guid-0f8fe651-83bf-4b7f-9de4-5fa4349a2682&lang=en-us
- Manual, PSU specifications: https://www.dell.com/support/manuals/en-us/poweredge-xr7620/xr7620_ism/psu-specifications?guid=guid-cce9047f-5196-489f-86e4-32ae29448bc4&lang=en-us
- Manual, cooling fan specifications: https://www.dell.com/support/manuals/en-us/poweredge-xr7620/xr7620_ism/cooling-fan-specifications?guid=guid-3fb151bd-3118-42df-a365-a45d7706da0f&lang=en-us
- NVIDIA A30 brief: https://www.nvidia.com/content/dam/en-zz/Solutions/data-center/products/a30-gpu/pdf/a30-product-brief.pdf
- NVIDIA A100 80GB PCIe brief: https://www.nvidia.com/content/dam/en-zz/Solutions/Data-Center/a100/pdf/PB-10577-001_v02.pdf
- Technical guide, not opened: https://www.delltechnologies.com/asset/en-us/products/servers/technical-support/poweredge-xr7620-techincal-guide.pdf

Card powers: the A30 (165 W) and A100 80GB (300 W) from NVIDIA's product
briefs PB-10418-001_v03 and PB-10577-001_v03 (opened), which also give the
ambient ranges the margin line uses (0 to 55 °C and 0 to 50 °C); the L40S
(350 W) and Intel card (300 W) from the row names in Table 6; the A800 from
the manual's "300 W, double-width" class. No L40S or A800 brief was found
on nvidia.com. Six fans and the 1050 W low-line derate are the manual's;
"N+1" is the guide's and was not re-read.

Estimates, labelled in `constants.py`: the six fans' airflow and power, the
card's thermal resistance, time constant, target and throttle point, and
the platform's base power. The model's GPU throttle point is not a
manufacturer's limit; the margin line uses NVIDIA's ambient range instead.
The engine's single-width cards stay the generic 75 W class on this
platform too. The 1800 W supply (200 to 240 V only) is not offered,
because the model's feed is 120 V; on that feed the 1100 W and 1400 W units
deliver 1050 W.

## What the dust costs (DCI-071)

Every tick carries `fan_power_clean_w`: the fan power the same airflow
would need through a clean filter, `rpm₀ = rpm × (1 − p₀ − f) / (1 − p₀)`
floored at the fan floor, cubed. `fan_power_w − fan_power_clean_w` is what
the dust adds, and `fan_ceiling` is true when the fans are at their cap,
where the airflow is short and the dust costs temperature instead. Neither
field is a term of the power balance.

The chassis view draws it: the filter fills with a fixed grain whose
density is the fouling (`frontend/src/filterGrain.ts`, the first N dots of
one seeded sequence, so nothing moves between ticks) and says
"change: −N W"; each live fan carries a bar split into the watts the air
needs and the watts the dust adds; at the cap the dust part is hatched and
the filter reads "fans at max: dust now costs heat". At the fan floor a
clean filter would not let the fans slow further, so the saving reads 0 W.

The airflow model is linear in rpm with a resistance penalty, not a fan
curve meeting a system curve. The watts the dust adds are this model's
figure, not a measured one; the legend under the map and the `dust-cost`
Explain entry say so.

- Backend: `tests/test_dust_cost.py` (the spec's worked check: 15.6 W
  against 5.2 W clean, 10.4 W of dust).
- Frontend: `cd PhysicsXR/frontend && npm test` (Node's built-in runner,
  as the sibling physics apps use).

## Spares kit (DCI-074)

What to leave in the cabinet before anything fails. `backend/app/spares.py`
is a pure planner served at `POST /api/spares` (`{scenario, site, costs}`)
and `GET /api/spares` (the default build, six servers, a visit every 90
days). It is a separate route, not a `Summary` field: the planner reads the
engine's answers and `/api/simulate` is byte-identical to what it was. The
page shows it as the "Spares kit" panel under the instruments, with the
server count, the days between visits, the cost of an unplanned trip and
what the operator does when the kit runs out as inputs.

- Failures between two visits are Poisson with `μ = n × c × AFR × T`. A kit
  of `S` runs out when more than `S` fail: `P(D > S)`.
- The twin supplies the wear. Fan rate = reference × (mean rpm ÷ 40%) ×
  2^((intake air − 25 °C) ÷ 15 K); supplies take the temperature term on
  intake air; drives take it on drive temperature (reference 35 °C), and
  spinning drives a vibration factor. Cold air credits one doubling at most.
- The filter keeps fouling between visits. The planner settles the engine at
  five filter ages from the slider's value to that value plus the interval
  and averages the fan speed, so the dust class matters even from a new
  filter. The panel also shows the same site with a filter that stays clean.
- One part short is the engine's own run: one fan killed, or one supply
  killed, at the middle filter age. The panel quotes the extra wall watts,
  the processor's temperature rise, the work the throttle takes and, for a
  supply, the feed voltage the server can still ride through. The engine has
  no failed-drive state, and the panel says so.
- The kit is the cheapest of 0 to 5 spares per part: holding cost plus either
  the chance of a trip times its cost, or the part-days spent short times a
  day's cost. Enumeration is required: under the trip policy the cost is
  convex in `S` only while `μ ≤ 2`.

What is sourced and what is not:

| Figure | Value | Basis |
|---|---|---|
| SSD failure rate | 0.90% a year | Opened 2026-12-09: Backblaze, lifetime rate over 3,144 boot SSDs. https://www.backblaze.com/blog/ssd-edition-2023-mid-year-drive-stats-review/ |
| Spinning-drive failure rate | 1.57% a year | Opened 2026-12-09: Backblaze, 2024, 298,954 drives. https://www.backblaze.com/blog/backblaze-drive-stats-for-2024/ |
| Fan failure rate | 1.5% a year | Estimate. No published field rate was found; fan makers publish an L10 life instead, and on 2026-12-10 Sanyo Denki's PDFs returned 403 and the distributor copies did not answer. |
| Power-supply failure rate | 2.14% a year | Derived, labelled an estimate. Opened 2026-12-10: Advanced Energy DS1100SDC-3 (1U, 1100 W, −48 V DC) lists a minimum MTBF of 200 kHr by Telcordia at 40 °C, full load: 1 − exp(−8760/200,000) = 4.29% a year at 40 °C, halved to the 25 °C reference by this model's 15 K rule. A prediction for another maker's unit, not a field rate. Was 1.0%, the spec's illustrative value. https://www.advancedenergy.com/getmedia/8cdd80fb-759e-4e44-8bbf-6d685beab817/TRN-DC-DC-DS1100SDC-3-Release-1-9-%282022-03-18%29.pdf |
| Rate doubles per 15 K | 15 K | Estimate built on an opened source: SKF's "factor of two" per 15 °C is for one grease between 55 and 100 °C bearing temperature, and SKF allows no extrapolation below 40 °C. Here it is applied to intake-air temperature and, by analogy, to supplies and drives. https://evolution.skf.com/us/improved-grease-life-model-for-y/ |
| Fan wear linear in rpm | rpm ÷ 40% | Estimate. Basic rating life is a count of revolutions (L10 = (C/P)^p), so hours go as 1/speed; but ebm-papst says grease life, not fatigue, usually ends a fan and that it "is not standardized". The L10h formula image itself could not be read as text on any page opened. https://mag.ebmpapst.com/en/industries/refrigeration-ventilation/l10-formula-for-the-mechanical-service-life-of-fans_22847/ |
| Vibration factors, every price, the carrying rate | | Illustrative. |

Both Backblaze figures are data-hall fleet rates; taking them as the rate at
this model's reference temperature is the model's assumption. Failures are
treated as independent, which understates the chance of running out at a
site that wears all its fans together. `MODEL.md` has the derivations.

What the engine says, against the spec: with the filter changed at every
90-day visit, heavy dust alone raises fan demand about 10% at 25 °C (μ 0.076
to 0.084) and the kit stays at one fan. Dust moves the kit when the filter is
old or the air is hot: with a filter six months old, clean to heavy dust
takes the kit from one fan to two (μ 0.081 to 0.147).

The default site was left alone. A filter-service interval that would make
dust move the default kit would have to be sourced, and Dell publishes none:
its knowledge-base article for the XR air-filter bezel (000217749, read
2026-12-10) offers a Countdown Mode with a user-set interval and an Active
Sensing Mode on a pressure sensor, and says only "When a dust filter starts
to report alert events, it must be replaced." The scenario's filter age
also drives `/api/simulate`, whose default answer is pinned. The panel's
filter-age slider is the lever, and the six-month case is tested.
https://www.dell.com/support/kbdoc/en-us/000217749/how-to-configure-air-filter-bezel-and-replace-dust-filter

- Backend: `tests/test_spares.py` (the spec's worked table to two decimals,
  the Poisson sums three ways, the degraded day against an independent
  engine run, the prebaked bodies in `frontend/static.json`).
- Frontend: `src/components/SparesPanel.tsx`, `src/sparesFormat.ts`
  (`npm test`).

## Companions

- `DellPowerEdgeR760Thermal/` — the template engine, in its native
  data hall (8030/5203).
- `DellPowerEdgeR760/` — what happens when a server like this turns on.
- `DellNativeEdge/` — who manages a thousand of these without visiting
  any of them.
- `DellTelecomBlocks/initial_spec.md` — the unbuilt narrative twin whose
  cell-site story this app gives physics to.

Under the playback controls, **Download CSV** saves the run on screen (one row per tick, units in the headers) and **Copy link to this moment** copies a `#run=` link that reopens this exact run at this tick.

## Fan loop (DCI-098)

The fan law here, `rpm += fan_kp × error` each tick, is an integral
controller, not the proportional one it was first called: its ringing
decays by √(1 − DT/τ) per tick whatever `fan_kp` is
([`docs/spec_fan_loop.md`](../docs/spec_fan_loop.md)). `ServerConfig.fan_controller` selects
`"pi"` (a PI from `twinkit/fancontrol.py`, gain λ/ĝ with ĝ read from
`steady_c`, which is the tick's own zone arithmetic with rpm free; the owner is whichever of CPU, accelerator or GPU has the largest error, at the speed where the loop will settle) or `"pi-fixed"` (one fixed
gain). The default stays `"integral"` and is left out of serialization, so
every existing trace and golden digest is unchanged. `mountain-site` rings 8 times under the default law and 0 under the scheduled PI, fan energy 20.28 → 20.11 kJ, same resting speed (72.2%). The other guided scenarios barely ring: this engine's `fan_kp` is 0.8. The PI
constants are estimates and nothing here describes vendor firmware. The
option is reachable through the API only; this app's build panel has no
selector yet. Tests: `backend/tests/test_fan_loop.py`.

## The fan wall as a network (DCI-298)

Opt-in with `airflow_model: "network"` (Build panel, "Airflow behind the
fans"). A stopped fan is then a hole in a pressurised wall: air runs back
through it, the duct behind it loses far more than its share, and pulling
the dead fan makes it worse until a blank is fitted. The guided scenario
"Leave the dead fan in" walks through all three. Solver:
`twinkit/fannetwork.py`; second implementation and tables:
`python3 tools/fan_network_tables.py`; derivation, results and every
difference from the catalog item: [`spec_fan_network.md`](spec_fan_network.md).

Every constant in it (fan curve shape, duct resistances, what a dead fan
lets through) is an estimate. One fan page was read for scale:
https://products.sanyodenki.com/en/sanace/dc/dc-fan/9HV0412P3K001/ (18.3 W,
29.3 CFM free air, 1,100 Pa shut-off). The order of outcomes holds across
the swept range; the percentages are not measurements.

Zone-first fan control (`fan_zoning: "zone-first"`, Build panel "Fan
control", network model only) gives each duct its own speed and its own
integral loop on the part it cools; the Fan wall panel then shows each
duct's speed. The graded lab "One fan down at 46 °C" turns on it: one speed
for every fan throttles the processor at 56 W of fans, zone-first holds it
at 30 W, an estimate like every other number here.

## Humidity, corrosion and the server left off (DCI-288)

Opt-in with `rh_pct` on the environment ("Model the site's humidity and
corrosive gases"). A running server warms its air and so dries it; the same
server switched off sits in the site's humidity. The summary's `siteAir`
gives the ISA-71.04 class, the humidity at the board, a copper and a silver
corrosion rate, and a five-year loss estimate. Model: `twinkit/corrosion.py`,
applied after the engine by `backend/app/siteair.py`; second implementation
and tables: `python3 tools/corrosion_tables.py`; full account:
[`spec_corrosion.md`](spec_corrosion.md).

Read: the Magnus constants (https://en.wikipedia.org/wiki/Dew_point), the
steam-table rows they are checked against
(https://en.wikipedia.org/wiki/Vapour_pressure_of_water), and ASHRAE TC 9.9's
2011 white paper for the copper classes, the 200 and 300 Å/month limits and
the 60% line
(https://www.ashrae.org/File%20Library/Technical%20Resources/Publication%20Errata%20and%20Updates/2011-Gaseous-and-Particulate-Guidelines.pdf).
Estimated: every constant in the rate law and the life distribution. The
lifetimes in years are illustrative; quote the ratios. No Dell figure is
used: Dell's environmental tables could not be opened. The graded lab "Cold
spare or running spare?" asks for a five-year loss of 0.5% or less with no
chemical filter and at least 150 W-TDP averaged over the day (hours off count
as zero), on the least wall power. Its reference powers the spare 60% of the
time; off half the day still loses about 1%.

## Air density (DCI-320) and the supply's curve (DCI-275)

`Environment.air_model: "ideal-gas"` takes the air's density from the site's
standard pressure and the inlet's own temperature (`twinkit.air.density`).
The default, `"constant"`, is 1.2 kg/m³ less 9% per 1,000 m at every inlet,
and nothing served by default moves. At the same power and fan speed the
exhaust rise is 11.6% larger at 55 °C and 15.6% smaller at −25 °C on the
ideal gas.

The supply's efficiency points are read from twinkit's 80 PLUS table
(`PSU_SUPPLY` in `constants.py`). The 94% at full load is above Titanium's
certified 91% and has no source; it is kept so the served numbers stay, and
marked open. `ServerConfig.psuCurve: "certified"` (the "Supply efficiency at
full load" menu) runs the certified 91% instead: same DC watts, same fans,
more watts at the wall above half load.

The standard atmosphere's pressure formula (https://www.engineeringtoolbox.com/air-altitude-pressure-d_462.html) and
the gas constant of dry air (https://en.wikipedia.org/wiki/Density_of_air) are as
`twinkit/air.py` read them on 2026-12-19.
