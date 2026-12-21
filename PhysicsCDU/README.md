# PhysicsCDU — PowerCool CDU C7000 · PowerRack · Integrated Rack Controller

An interactive physics simulator of the facility layer under a
liquid-cooled AI rack: the **coolant distribution unit** as the star.
Product #5 of `physics_specs/10-additional-products.md`, built on the
`DellPowerEdgeR760Thermal/` template (scenario → deterministic trace,
pure engine, playback clock in the frontend).

**The one idea:** a CDU is a wall between two loops, and one chain of
temperatures runs through it —

```
facility supply  +  approach (counterflow ε-NTU)  ≤  coolant supply
coolant supply   +  loop rise (Q / ṁ·cp)           =  coolant return
coolant supply   +  ½·rise + cold-plate R_th·q     =  silicon
```

The first line is an inequality because a valve on the facility side
throttles the water to hold the coolant supply at its setpoint; only with
that valve wide open does the supply ride the exchanger's approach (about
3 K at rated load). The heat ledger closes on every tick: IT heat =
`ṁ·cp·ΔT` secondary = heat across the exchanger + heat stored in the
coolant, and `ṁ·cp·ΔT` primary = heat across the exchanger. Once settled,
the three numbers are equal; that is the IR7000 twin's identity with two
liquids instead of air. The test rebuilds each
side from the trace's reported flows and temperatures with hand-written
fluid properties, and a companion test nudges each engine term by 1%
and requires the balance to fail (see "What changed in November 2026").
Above the loop sits the **Integrated Rack Controller** and the twin's
argument: when the facility water cannot carry the heat, a
coordinated policy caps every tray bank a little, together (zero
trips), while uncoordinated tray-level panic becomes a staggered
cascade that sheds more compute than the physics required: the
coolant's stored heat keeps survivors hot after the first trip, so the
cascade overshoots. Delivered kilowatt-hours, compared across the two
runs, is the IRC's reason to exist. With a realistic exchanger warm water
alone never gets there (a full rack on 40 °C water runs at 68.6 °C); a
facility branch starved to 17% of its design flow on top of it does.

Also modeled: pump hydraulics (parallel pumps add flow like k^0.65;
power goes with speed³; N+1 vs N priced by one A/B), the heat
counterflow heat exchanger (effectiveness-NTU, conductance depending on
both flows and on fouling; derivation in [`MODEL.md`](MODEL.md)), and the
**dew-point floor**: the CDU holds coolant supply ≥ dew point + 2 K on
every tick,
because condensation on a live cold plate is a worse day than warm
silicon. On a humid afternoon the room, not the operator, owns the
bottom of the loop.

## Run

```
./PhysicsCDU/scripts/start_all.sh    # backend :8043 background, frontend :5216 foreground
./PhysicsCDU/scripts/stop_all.sh
```

- Backend tests: `cd PhysicsCDU/backend && . .venv/bin/activate && python -m pytest -q`
- Frontend build: `cd PhysicsCDU/frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8043`. Trace endpoint:
  `POST /api/simulate` (Scenario in, Validation[] + SimState[] +
  LogEntry[] + Summary out); `GET /api/simulate` runs the default.
  Other endpoints: `/api/anatomy`, `/api/constants`,
  `/api/presets/{configs,workloads}`, `/api/scenarios`, `/api/explain`,
  `/api/levels`.

## Guided scenarios

Size the CDU (supply held at 32 °C; each bank shows as facility-valve
travel, 17 → 29% of design flow, and silicon settles at 57.3 °C) ·
Warm water day, coordinated (40 °C water absorbed at 68.6 °C, then a
facility branch starved to 17%: caps near 83%, about 198 kW, zero trips)
· Warm water day, panic (the same afternoon: three banks trip, 120 kW
shed where about 42 kW was required) · One pump down on N+1 (a boring
failure) · No spare pump (6.2 K of silicon margin, taken by the loop rise
and the cold plate; the exchanger gets better) · A fouling exchanger (the
valve spends its travel before the supply moves a kelvin) · The dew-point
floor (the room sets your supply temperature).

Three more run a chiller outage (DCI-108): The chillers stop (1 m³ of
facility water still circulating: it passes the C7000's stated 40 °C inlet
at 8.6 min and silicon reaches 85 °C at 16.8 min, so the unit's rating ends
the ride-through first) · The chillers stop, pumps off the UPS (coolant
stopped: silicon past its 87 °C trip in 23 s, whatever water the building
holds) · The chillers stop, one flat cap (no stored water, ten minutes to
cover: one 30.9% cap set at the outage survives with 377 full-load seconds
of work; the default controller trips four banks and does 221).

Two more solve the rack manifold as a network (DCI-068): The bank behind a
half-mated quick-disconnect (one coupling at ×9 resistance takes bank 3 from
57 to 21 L/min; on 40 °C water the IRC caps all six banks to 93.8% for it) ·
Why reverse return (low-drop plates on thin headers: direct return starves
the top bank, 36 L/min and 64.1 °C; reverse return moves the starved bank to
the middle and halves the spread).

One hides its fault (TI-045): Name the fault (`#scenario=which-fault`; a
clogging strainer, a fouled exchanger or a failed pump, named on request).

## Companions in this repo

- **`DellIR7000/`** (:8009/:5182) — the same loop's commissioning story
  and the rack-side heat-balance identity this twin inherits.
- **`DellPowerEdgeXE9712/`** (:8008/:5181) — the trays making the heat;
  its power-on pauses at "liquid before silicon", and this twin is what
  it waits for, one layer further out.

## Honesty

The C7000 (4U, 19-inch, "more than 220 kW", facility water up to
40 °C, built for Vera Rubin NVL72) and PowerRack were announced at Dell
Technologies World in May 2026. Dell gave Q3 2026 for C7000 general
availability; PowerRack for compute was available at announcement, with
networking in September 2026 and storage in 2H 2026. The IRC is older —
announced November 2025, available December 2025 — and received a new
release at the same event. Public detail is press-release depth. The
sourced figures are the 220 kW capacity class and the 40 °C inlet
limit, both Dell's own claims; nearly every physics
constant (exchanger conductance and flow law, pump curves, cold-plate
resistance, loop volume,
trip thresholds) is an **estimate and labeled so** in
`backend/app/constants.py`, each with units and a source field, served
over `/api/constants` so the UI can badge estimate-derived readouts.

## What changed in November 2026

Two things were wrong and are fixed; the second changed what the app
teaches.

**The balance test was a tautology.** It divided the engine's own
return temperatures back out with the engine's own `cp`, `ρ` and unit
conversion, and compared `heat_removed_kw` with the `it_load_kw` it was
copied from. It now computes IT heat from the load (banks online × bank
heat × cap), rack-loop heat from reported flow × ρ × cp × measured
rise, facility-loop heat likewise, and the exchanger's leg from UA ×
flow factor × reported approach, all with literals written in the test.
`test_heat_balance_fails_on_a_one_percent_error` skews seven engine
terms by 1% in turn and each one fails the balance.

**Silicon tripped at 65 °C.** The cold-plate resistance was 0.18 K per
kW of bank heat (7.2 K at a full bank), below every published figure,
and the target and trip had been set to 63 / 65 °C to make the story
work. They are now:

| Constant | Was | Is | Basis |
|---|---|---|---|
| `r_chip_k_per_kw` | 0.18 K/kW | 0.5 K/kW (20 K at a 40 kW bank) | estimate inside a published 9–31 K per kW-chip range: MSI curves for a GB300 GPU plate 0.031–0.012 °C/W (via StorageReview, which also measured a ~995 W die 18 K above mean coolant); CoolIT < 0.009 °C/W; Uptime ~0.02 °C/W |
| `chip_trip_c` | 65 °C | 87 °C | estimate inside 83–95 °C; NVIDIA publishes no limit. 87 °C is the figure DatacenterDynamics attributes to NVIDIA's throttle point |
| `chip_target_c` | 63 °C | 85 °C | unchanged rule: 2 K under the trip |

Both remain `estimated=True`; the `source` fields give the range and
say which pages were opened and which were read from search excerpts.
No other constant was changed to compensate. What the physics now
shows, and what the copy was rewritten to say:

- **A +6 K warm-water day no longer does anything.** Six banks run at
  76.6 °C on 17 °C water; 23 °C water takes them to 82.6 °C, under the
  85 °C target. The coordinated and uncoordinated runs are identical.
- **The cascade still over-sheds, on hotter water.** At 30 °C the
  coordinated rack caps to about 91% (about 21 kW shed) and the
  uncoordinated rack trips two banks (80 kW), nearly four times what
  was required. It used to be three banks on a 6 K step. The two
  guided scenarios now step 17 → 23 → 30 °C so both halves are visible.
- **The sixth bank no longer binds.** All six fit on 17 °C water, at
  109% of the 220 kW class. Capacity is a function of facility water:
  capping starts at about 26 °C and settles near 219 kW at 30 °C.
- **Losing the only spare-less pump no longer derates on 17 °C water.**
  It costs 12 K of silicon margin, leaving 2.6 K; it caps from about
  20 °C.
- **Coordination's margin over a careful static derate is small.** In
  the chiller-trip lab the coordinated run delivers about 236
  kW-compute and the best fixed derate about 233.

Still wrong after November, and fixed in December 2026 (below): the heat
exchanger's approach was about 30 K at rated load where a real unit runs
2–5 K, so every facility-temperature threshold above (26, 28, 30 °C) was
an artefact of it.

## What changed in December 2026 (DCI-018)

The exchanger lump `approach = Q / (UA·ff)` with UA = 7 kW/K is replaced
by a counterflow effectiveness-NTU model calibrated to a 3.0 K approach at
the rated point (UA₀ = 47.4 kW/K, an estimate; its flow law reproduces a
published Delta CDU rating table to 0.25 K). The facility valve now holds
the coolant supply at its setpoint, the cold plate's resistance follows
flow, and the loop lag is the stored heat of 200 L of coolant and the plate
pack rather than a free 60 s constant. [`MODEL.md`](MODEL.md) has the
derivation, the checks, a before-and-after table and the list of lessons
that moved. Every default trace changed. The short version:

- Warm water alone is no longer a lesson: 40 °C water costs nothing. The
  coordinated-versus-cascade comparison now runs on 40 °C water plus a
  starved facility branch.
- Losing a pump lowers the approach. The six kelvin it costs come from the
  loop rise and the cold plate.
- Capacity shows up as facility-valve travel long before it shows up as a
  temperature, and fouling spends that travel first.
- The dew-point floor binds in ordinary operation: a 3 K exchanger on
  17 °C water could deliver coolant at 20 °C.

**The coolant** is PG30 (Dow typical properties), the PG25 class's nearest
published table: the engine reads density and specific heat from
[Dow's 30 % propylene glycol table](https://cdn.shopify.com/s/files/1/0299/3356/8138/files/DOWFROST_Inhibited_Food_Grade_Propylene_Glycol_Heat_Transfer_Fluid_Technical_Data_Sheet.pdf)
in `twinkit/fluids.py` every tick, at the coolant's temperature (DCI-125,
December 2026; it typed 1.04 kg/L and 3.8 kJ/(kg·K) before). `MODEL.md`
section 10 has what moved, including why the warm-water pair now starves
the branch to 17% rather than 18%.

**What we don't model:** valve
dynamics, pump heat into the coolant, a fouling rate, glycol aging, water-side economizer
dynamics (economizer *hours* are modelled since DCI-079; valve transitions,
freeze protection and glycol in the dry cooler are not), leak events in the
1 s trace (Dell's headline IRC claim is leak detection and response in
seconds; the slow-leak inventory bench of DCI-123 runs on its own day-scale
clock), and CFD anywhere.
Correct relationships and orders of magnitude, not a P&ID.

## What changed in December 2026 (DCI-108): ride-through

The engine can now stop the chillers. `chiller-trip` (value = the restart
estimate in seconds), `utility-loss` (the same, and any pump not in
`environment.ups` stops) and `chiller-restore` are timed events;
`environment.facilityVolumeL` is the facility water that keeps circulating,
`environment.tank` is `mixed` or `stratified`, and `config.outagePolicy` is
`hold-target` or `flat-cap`. During an outage the facility water is a
second heat capacity that warms with every kilowatt it takes, and each tick
carries two closed-form countdowns: to the CDU's rated 40 °C inlet and to
the 85 °C silicon target. The loop map draws the stored water as a gauge
with the 40 °C line and both countdowns.

[`spec_ride_through.md`](spec_ride_through.md) has the derivation, the
proofs and the tables; `tools/cdu_ridethrough_tables.py` recomputes every
table three ways (closed form, an independent 50 ms simulation, the engine)
and `backend/tests/test_ridethrough.py` fails if the document's tables
drift. On the `standard` rack at full load:

| Case | Rated limit (water at 40 °C) | Silicon at 85 °C |
|---|---|---|
| Coolant alone (no water circulating) | n/a | 117 s |
| CDU pumps not on the UPS | n/a | 21 s (87 °C trip at 23 s) |
| 1 m³ mixed | 8.6 min | 16.8 min |
| 2 m³ mixed | 16.7 min | 31.1 min |
| 1 m³ stratified | 9.5 min | 17.6 min |

Three things the spec for this item got wrong, found by recomputing it, are
recorded at the top of `spec_ride_through.md`. The one that matters: a flat
cap is **not** the best possible schedule. Easing off at the very end does
about 3% more work at a ten-minute restart, and an ideal "hold 85 °C"
controller beats the flat cap at five minutes. The flat cap's case is that
it is within 2 to 8% of an upper bound on any policy, needs no feedback,
and survives where this twin's own slow controller trips four banks.

No trace changes without one of the two outage events:
`test_no_trace_from_before_ride_through_changed` holds 26 earlier runs to
digests taken before the engine was touched. The times are for this twin's
estimated loop volume and resistances, not design figures. Not modelled:
transport delay in the facility piping (the mixed volume is conservative),
the plant's recovery after `chiller-restore` (cold water is back at once),
and heat capacity in the cold plates while coolant flows.

## What changed in December 2026 (DCI-068, DCI-079, DCI-123)

Three opt-in additions. None changes a default trace, a guided scenario that
existed before, a lab or a golden digest; each is switched on by the request.

**The rack manifold as a network** (`scenario.manifold`, `backend/app/manifold.py`,
derivation and proofs in [`spec_manifold.md`](spec_manifold.md)). Supply
header, branches and return header solved every tick by damped Newton (the
network's content function is strictly convex, so the split is unique); each
bank's silicon follows its own flow and the IRC follows the hottest bank.
Direct or reverse return, header size, branch pressure drop, balancing
orifices, a `set-branch-fouling` event, and pump curves meeting the network
(`closure: "curve"`). Every worked figure in the DCI-068 spec reproduces to
its last printed digit, by the engine's solver and by an independent one
(`scripts/cdu_manifold_tables.py`). The page shows the header-to-branch
ratio ε beside every reading. The pressure drops, header size and tee loss
are **estimates** (bracketed by OCP's liquid-cooling guidelines and ORv3
manifold drawing and by Stäubli's UQD brochure; `/api/manifold`). The fitted
`k^0.65` pump law is reproduced by pump curves at two pumps and over-promises
a third by about 11 % (1.837 against 2.042). Friction only: no momentum
recovery in the tees.

**Free-cooling hours** (`scenario.economizer`, `backend/app/economizer.py`).
A dry cooler makes facility water at outdoor dry-bulb plus its approach, a
chiller trims the rest, and a year of hourly weather in 1 K bins turns the
facility supply into chiller-off hours, chiller energy and dew-risk hours.
The year card on the page draws the off-hours curve from 10 to 45 °C with a
marker at the current supply. Four stations come from the Open-Meteo
Historical Weather API (ERA5, calendar year 2023, CC BY 4.0; weather data by
Open-Meteo.com), binned by `scripts/make_climate_bins.py` into
`backend/app/climate_bins.py`: one calendar year at a reanalysis grid point,
**not a typical year**. The dry-cooler approach (6 K at design load) and the
chiller's Carnot fraction (0.5) are estimates. The spec's synthetic table
reproduces hour for hour; its energies print as 203 / 38 / 5 / under 1 MWh
and come out 202.6 / 38.0 / 4.9 / 0.2 here.

**A slow leak found before it reaches the floor** (`#leak`,
`POST /api/leak`, `backend/app/inventory.py`, derivation and tables in
[`spec_leak.md`](spec_leak.md)). The expansion tank's gas cushion as a
coolant inventory, with the coolant's volume from Dow's density table; four
detectors (pressure only; coolant mid-point; plus gas temperature; plus a
learned supply/return split) watch days of seeded load. A leak trips the
low-pressure alarm first on a cold restart: shutting down contracts the
coolant by 1.31 L. Every tank, alarm and sensor figure is an **estimate**
(Dell publishes none). It is an ungraded bench, not a fourth graded lab.

## The strainer and three gauges (TI-045)

The CDU's 60 kPa internal drop at 340 L/min is split into a strainer (10 kPa
clean) and the rest (50 kPa), both going as flow squared
(`backend/app/strainer.py`). `set-strainer` multiplies the strainer's
resistance 1 to 20 times. Flow control raises pump speed to hold the
setpoint until the pumps reach 100%, then flow falls. The model is opt-in
(`scenario.strainer`, or any `set-strainer` event): without it a trace is
byte-identical to before.

Which gauges move, from the standard build at 17 °C water:

| Fault | Moves | Holds |
|---|---|---|
| Clogging strainer | strainer drop, pump head, pump speed (flow only once the pumps are flat out) | exchanger drop, valve, approach |
| Fouled exchanger | facility valve; approach only once the valve is wide open | all drops, pump speed |
| One failed pump | pump speed, pumps alive (at 340 L/min two pumps fall about 3% short, so every drop dips) | drops, at a setpoint two pumps can reach |

The TI-045 spec had fouling raise the approach at once. It does not here: a
throttled valve holds the supply, so the approach stays at supply minus
facility water until the valve runs out of travel.

Estimates and assumptions: all three pressures, the 2× service threshold,
and the gauges themselves (Dell publishes no C7000 pressure
instrumentation). Fouling is thermal only, so the exchanger's drop does not
move when it fouls; a real coated plate pack would likely raise it. The one
published figure read is another maker's: Lenovo's RM100 in-rack CDU guide
raises "filter dirty" at 0.2 bar across its secondary filter by default.

## Suction pressure and cavitation (DCI-318)

The loop had flows and pressure drops and no absolute pressure. With
`scenario.loopPressure` (off by default; without it every trace is
byte-identical) the engine works out the pressure at the pump inlet from the
expansion tank, the site's altitude, the strainer and the coolant's vapour
pressure, and compares NPSH available with what each running pump needs
(`backend/app/npsh.py`, pure; derivation, proofs, tables and every place the
DCI-318 spec's numbers did not hold in `spec_npsh.md`). The **Suction
pressure** panel shows it; `GET /api/npsh` serves the worked tables.

    NPSHa = (p_atm + p_tank − Δp_suction − p_vapour) / ρg

What the guided scenario `lost-charge-at-altitude` shows at 1,600 m with
55 °C coolant returning: charged, the pumps have 23.9 m against 2.0 m. The
tank's charge is worth 18 m, more than every other term together. Lose it
and the ratio is 2.8, with the top of the rack 25 kPa below the room, where
vents draw air in. Load the strainer to 4× and it is 1.16. Then lose a pump:
the two survivors each carry more flow and need 3.5 m, the ratio is 0.92,
and they hold 303 L/min of the 311 they were asked for. At sea level the
same three faults leave about 1.15, and the pumps do not cavitate.

Events: `lose-tank-charge`, `restore-tank-charge`, and `load-strainer` /
`clean-strainer` (the TI-045 strainer by another name).

Read from sources: the definition of the pumps' need as the 3% head-drop
point and the Hydraulic Institute's margin ratios
([ANSI/HI 9.6.1-2017](https://law.resource.org/pub/us/cfr/ibr/inc/ansi/ansi.hi.9.6.1.2017.pdf),
a public copy), water's vapour pressure (NIST), the coolant's density and
composition (the Dow sheet above), and the shape of one measured NPSH curve
([Fristam's curve book](https://inspectapedia.com/water/Centrifugal-Curvebook-2014-Fristan.pdf),
page 40, read off the drawing). That curve is a floor plus a quadratic; the
"need grows as flow squared" law the spec proposed misses it by a wide
margin and is kept only as an upper bound, shown beside the twin's figure.

**Estimates**, all of them: the pumps' need (2.0 m at the design point, the
best-efficiency flow, the floor's share), the tank (150 kPa fill, 25 L of
gas), the strainer and suction-pipe drops, the 1.3 warning line (HI's own
ratio for general industrial pumps is 1.1; 1.3 is its figure for
cooling-tower and small boiler-feed pumps), the vent, and the membrane's
loss rate. Dell publishes no C7000 suction data. A cavitating pump is
modelled as holding the flow at which need equals supply; noise, vane
erosion and gas coming out of solution are not modelled. Local cavitation
at fittings, air drawn in during a stop, and the years until a leaking
precharge crosses the line are tables in `spec_npsh.md`, not engine
behaviour.

`tools/cdu_npsh_tables.py` is a second implementation sharing no code with
the backend; `--check` compares it with the document, and
`backend/tests/test_npsh.py` compares it with the backend.

## Graded labs

Four labs (`#labs`, `#lab=<id>`) follow `docs/LAB_PATTERN.md`: a goal, the
ordinary controls, the pure engine, and a pure grader (`backend/app/labs.py`,
shared scoring in `twinkit/labs.py`). Work is `workRateKw` — banks online ×
40 kW × utilization × the IRC cap, averaged over the run; illustrative, zero at
idle, zero for a tripped bank. Every constraint is measured from the trace.

| Lab | Difficulty | The lesson |
|---|---|---|
| `full-rack-lean-pumps` | 1 | On 40 °C water through an exchanger fouled +340%, flow clears the cap and the cube law prices it: 370 L/min does what 400 does for 5.8 kW instead of 7.3. |
| `ride-the-flow-loss` | 2 | The facility branch drops to 10% for 400 s: panic trips three banks; a fixed derate tops out near 233; coordinated capping gives 236, and pre-cooling the loop's 815 kJ/K (setpoint 20 °C) gives 238. |
| `pump-down-warm-day` | 3 | On the same fouled 40 °C loop the spare pump makes it possible, a 285 L/min setpoint makes it affordable, and spreading load over six banks (94%, about 226) beats five flat out (200). |
| `tank-on-discharge` | 3 | At 1,600 m with the tank filled to 50 kPa and piped to the pump discharge, the pump inlet sits a pump head below the tank and the pumps cavitate on every second (ratio 0.51) with the top of the rack 68 kPa below the room. Moving the tank to the suction makes the same fill a ratio of 6; 25 kPa still clears every line (2.55 with a pump failed) at a tank pressure of 32 kPa. |

Reference solutions and named gaming attempts stay server-side and are pinned
in `backend/tests/test_labs.py`. On the hosted static site grading runs in the
browser through the same Pyodide dispatcher as `POST /api/simulate`.

Under the playback controls, **Download CSV** saves the run on screen (one row per tick, units in the headers) and **Copy link to this moment** copies a `#run=` link that reopens this exact run at this tick.
