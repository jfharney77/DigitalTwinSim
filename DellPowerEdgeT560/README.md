# DellPowerEdgeT560 — a tower server's day in an office

Same architecture as the other twins in this repo, applied to the **Dell
PowerEdge T560**: a two-socket tower server (4.5U on its side) for 4th and
5th Generation Intel Xeon Scalable processors, with 16 DDR5 slots, up to 24
drives, six PCIe slots, iDRAC9, up to eight hot-swap fans and two redundant
power supplies. It is a 16th-generation PowerEdge from 2023; the guide this
twin is built on is Dell's T560 Technical Guide, Rev. A04, December 2024.

The one idea: **a tower is a server with no data hall under it, so its
binding constraints are an ordinary wall socket and a person within
earshot.** The trace follows the quietest build Dell tested through one
office day and keeps two ledgers: amperes at a 120 V, 15 A socket, and Dell's
declared sound power judged against Dell's five acoustical categories. A
hero counter, `dataHallRequirements`, is computed from both on every step
and is zero throughout.

**Research changed the brief.** The suggested framing was "a server that
lives in an office". Dell's own guide does not say that. It says the T560
"is a tower server appropriate for attended data center environment.
However, lower acoustical output is attainable with proper hardware or
software configurations." So the twin's claim is narrower and conditional:
the office is something a T560 is *configured into*. The count is zero for
Dell's quietest tested build and three for its loudest on 2,400 W supplies,
and the tests assert both. The suggested "no three-phase feed, no raised
floor" items were dropped from the counter because no T560 could ever need
them, which would have made them constants; the four tests kept are ones a
real T560 build can fail.

```
backend/   app/{models,anatomy,engine,thermal,acoustics,catalog,usecases,leveling,tour,main}.py + tests/
frontend/  src/{api,types,level}.ts, App.tsx, components/{TowerView,AnatomyPage,
           CatalogPage,UseCasePage,DayControls,DayCounters,LevelControl}.tsx
           public/t560-office.svg (self-made schematic, credited)
scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./scripts/start_all.sh` (backend :8077 background, frontend :5250
  foreground). Stop: `./scripts/stop_all.sh`.
- Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd frontend && npm run build` (dependencies
  resolve from the repo-root `node_modules`; no install is needed).
- Vite proxies `/api` → `http://localhost:8077`. Trace endpoint is
  `GET /api/office` returning `DayResponse`: the trace plus three tables
  (`categories`, `acoustics`, `supplies`) the page renders under the
  drawing. Pages: `/` (trace), `#anatomy`, `#components`, `#usecases`,
  `#tour`, `#tour/<stepId>`, plus `#phase=<name>` / `#step=N` deep links.

Phases: `off → standby → poweron → post → idle → work → warm → cordpull → settled`
(nine steps, one per phase).

Counters on `DayState`: the DC ledger `standbyWatts` + `hostWatts` +
`peripheralWatts` = `dcWatts`; the AC ledger `supplyAWatts` + `supplyBWatts`
= `wallWatts` = `roomHeatWatts`; `wallAmps` and `circuitHeadroomAmps`
against 12 A; `soundBels` / `soundDba` (Dell's, or null where Dell prints
none) and `acousticCategory`; `roomTempC`; and the hero counter
**`dataHallRequirements`** with the list `requirements` it is the length of.

Key invariants (enforced in `backend/tests/`):

- **Nothing is asked of the building** — `dataHallRequirements` is 0 on
  every step and equals the length of what `data_hall_requirements()`
  returns for that step's own voltage, DC load, amperes, category and room
  temperature. `test_each_requirement_can_fire` trips each of the four tests
  separately, and `test_dells_gpu_build_needs_three_things_an_office_lacks`
  runs Dell's loudest column on a 2,400 W supply and gets three.
- **Both ledgers close** — DC terms sum exactly; wall watts are DC watts
  over the supply efficiency; the two supplies' inputs sum to wall watts;
  room heat equals wall watts (there is no hot aisle to take it away);
  amperes are watts over volts and stay under 12 A.
- **Redundancy is real at the wall's voltage** — DC load never exceeds one
  supply's low-line rating. The cord-pull step moves the whole load to
  supply B with wall watts and amperes unchanged.
- **No sound figure is invented** — every `soundBels` is a cell of Dell's
  table for one column; standby, start-up and POST carry `null` and
  category 0 because Dell prints nothing for them.
- **Idle in a warm room is louder than working in a cool one** — 5.0 B at
  28 °C against 4.4 B operating at 23 °C, both Dell's; the day spans
  categories 1 and 2 and never leaves the two office categories.
- **Office hours are the longest stage** — unique max `cycleCost`, and the
  longest in illustrative minutes (480). Sound is an exposure, so the hours
  beside a person are the honest place to dwell.
- **Geometry carries the lesson** (`test_anatomy.py`): the only things
  outside the chassis are room air and exactly one wall socket; the socket
  is the smallest thing drawn; air enters from and returns to the same kind
  of region with nothing between; the eight fans are one wall spanning the
  board, so all air passes through them; the supplies are the rear-most,
  top-most parts, level with the socket. The empty PCIe slots never light.

Tour: eight beats, 232 s, signature step `no-data-hall-required`, pinned to
the trace step labelled "Office hours: working beside a person, nothing
asked of the building".

## What is sourced and what is not

Sourced from Dell's **PowerEdge T560 Technical Guide, Rev. A04** (opened and
read as a PDF): processors, memory, drive, slot, GPU, fan and dimension
figures; the acoustical-performance table (all five columns, idle,
operating, idle at 28 °C, maximum loading at 35 °C); the four tested
configurations; the acoustical dependencies (ambient, TDP, NVMe, thermal
profile, sound cap, 25 GbE and GPU cards); the eight AC supplies with
high-line and low-line ratings, maximum input currents and cords; the
low-line derating notes; 1+1 redundancy and the mismatched-supply rule; the
thermal matrix; the 10-35 °C continuous range.

Sourced from Dell's **PowerEdge T360 Technical Guide, Rev. A03** (read from
a third-party mirror): the five acoustical categories, their definitions and
their sound-power limits. That guide presents them as Dell's general scheme.

Sourced from StorageReview's November 2023 review: the fans' centerline
position, the five-L4 GPU test, and the office positioning in trade
coverage.

The twin's own reading, labelled in the copy:

- **Which category a T560 build falls in.** The T560 guide assigns none; the
  twin compares Dell's T560 figures with Dell's limits. Using the idle limit
  at 28 °C is also the twin's choice: Dell defines the categories at
  23 ± 2 °C and only asks for the 28 °C figure to be reported.
- **Which acoustics column is which build.** The guide's configuration table
  has four columns (Near Desk, Typical-1, Typical-2, GPU) and its acoustics
  table five (Minimum, Basic, Mainstream, Feature Rich, Hilltop), and it
  does not map them. The twin reads the first as Near Desk and the last as
  the GPU configuration.
- **The 12 A continuous limit of a 15 A circuit.** North American wiring
  practice, not a Dell figure. In a 230 V country the wall is already high
  line and the electrical constraint mostly goes away; the catalog says so.
- **The day itself**: the cord pull, the air conditioning stopping, both
  cords on one socket.

Illustrative: every wattage, the 92% supply efficiency, fan duty, and every
time of day. The 1,600 W DC load used for the GPU counter-case is the twin's
figure.

Unpublished, and said so: sound in standby, at start-up and during POST;
sound at full load in a 23 °C room (Dell gives maximum loading only at
35 °C); which fan set the acoustic tests used (the trace assumes eight
standard fans); and any rack conversion kit. The brief called the T560
"rack-convertible". The guide calls it a "4.5U tower server" and describes
no rail or conversion kit, so the twin makes no claim about one.

One oddity in the source worth knowing: the guide's footnote says the sound
pressure figures were taken with the system "in a 24U rack enclosure, 25 cm
above a reflective floor", which reads like text carried over from a rack
server's guide. The twin leads with sound power, which does not depend on
position.

Currency: the T560 is a 2023 product. Dell's servers-by-generation support
article lists it among tower models, and the searches made for this twin
found no announced two-socket tower successor on Xeon 6. Dell's live
product page was not opened, so whether it is still orderable today is not
confirmed here.

Sources not opened: Dell's T560 product page and spec sheet; the Dell
Enterprise Acoustics white paper and the internal standards (ENG0019663,
AC0158, AC0159) the category tables cite; Dell's servers-by-generation
article was seen only as a search-result excerpt.

Cross-references: `DellPowerEdgeR760/` (the rack server this is the
officeless counterpart of), `DellPowerEdgeR760Thermal/` (fans and heat in a
room designed for them), `DellProMaxTowerT2/` (the workstation where the
supply chosen at purchase decides the GPUs), `DellNativeEdge/` (managing
hundreds of sites that have no administrator), `PhysicsRackPower/` (the
three-phase feed and breaker curve this server does without), `DellPERC13/`
(a cached RAID controller through a power cut), `DellIDRAC/` (iDRAC9's
boot).

At the cord-pull step (phase `cordpull`): the single-socket T160 has one
cabled supply, so the same fault stops it; see `DellPowerEdgeT160/`
`#tour/no-second-anything`. (This link lives here rather than in the step's
prose because the trace prose is pinned by `tests/golden.json`.)

## The socket ledger on the map (DCI-251)

`frontend/src/socketLedger.ts` (pure) and `TowerView`'s optional `ledger` prop
draw the AC ledger the trace already keeps. No engine field or served answer
changed.

| Step | Cord A W | Cord B W | Wall A | Headroom A | Share of 600 W, A and B |
|---|---|---|---|---|---|
| standby | 6 | 7 | 0.11 | 11.89 | 1.0 %, 1.2 % |
| poweron | 88 | 88 | 1.47 | 10.53 | 14.7 %, 14.7 % |
| post | 137 | 137 | 2.28 | 9.72 | 22.8 %, 22.8 % |
| idle, settled | 77 | 77 | 1.28 | 10.72 | 12.8 %, 12.8 % |
| work | 142 | 143 | 2.38 | 9.62 | 23.7 %, 23.8 % |
| warm | 82 | 83 | 1.38 | 10.62 | 13.7 %, 13.8 % |
| cordpull | 0 | 165 | 1.38 | 10.62 | 0 %, 27.5 % |

Tested: the cords sum to the wall watts on every step; width rises with watts;
the gauge never passes 12 A; at the cord pull cord A is empty, cord B gains
exactly what A lost, and the gauge does not move. `test_socket_ledger.py` holds
the four limits the drawing repeats (120 V, 12 A, 15 A, 600 W) equal to the
engine's.

Sourced: the 600 W rating (Dell). Illustrative: the watts, and so the amperes.
Drawing choices: the square-root width scale, full width at 12 A x 120 V =
1,440 W, and the share itself, which sets AC watts against a DC output rating
and is neither an efficiency nor a load factor. The ledger is drawn on the
office-day page only; the tour and Overview maps are unchanged.

## The office is the heat sink (TI-119)

The trace writes the evening's 28 °C into its script. A second card computes a
temperature instead, for the air conditioning off. `backend/app/thermal.py` is
a one-node room:

    C dT/dt = P - UA (T - T_start)
    T(t)    = T_start + (P / UA) (1 - exp(-t UA / C))

`P` is wall watts, all of which ends up in the room; `UA` is what the room
sheds per kelvin; the surroundings are held at the starting temperature. It is
served by `GET /api/room?watts=&ua=&start=&level=` (`ua` 5 to 500, `start` 10
to 35, `watts` picks out or adds a build). `/api/office` is unchanged.

| Left running | Wall W | UA to hold 35 °C from 23 °C | Settles at UA 50 |
|---|---|---|---|
| This build, idle | 165 | 13.8 W/K | 26.3 °C |
| This build, working | 285 | 23.8 W/K | 28.7 °C |
| Two quiet towers, idle | 330 | 27.5 W/K | 29.6 °C |
| GPU build (1,600 W DC / 0.92) | 1739 | 144.9 W/K | 57.8 °C |

The GPU build needs **10.5 times** the idle build's heat escape and **6.1
times** the working one's. The bound `UA >= P / 12` and those ratios do not
depend on any estimate; the temperatures and times do.

Estimates with no source: UA (the page offers 30 to 100 W/K) and the
multiplier of 3 that lets furniture store heat with the air (it changes how
soon, never where). The 5 x 4 x 2.7 m office is the illustrative one below;
its air holds 65.5 kJ/K (1.205 kg/m³, 1.006 kJ/(kg K), The Engineering
ToolBox, "Air - Thermophysical Properties", read in summary on 2026-12-12;
its specific heat is printed for 0 °C). Server watts are the twin's
illustrative figures. The model ignores sun, people, open doors and any change
in server power, including past 35 °C. The trace's 28 °C stays scripted; the
idle build's heat alone would settle there at UA 33 W/K.

## After six: whose heat warms the room (DCI-379)

The trace has the room at 28 °C two hours after the air conditioning stops.
`backend/app/room.py` (pure, on top of `thermal.py`) asks the same one-node
room how much of that the server's own watts account for, served by
`GET /api/evening?watts=&ua=&c=&level=` (`ua` in W/K, `c` in kJ/K) and drawn
by `AfterSixCard` under the heat-sink card. The office-day trace is untouched
at level 3; the warm step's level-4 text gained one sentence pointing here.

At the central estimates (UA 30 W/K, C 650 kJ/K, time constant 6.0 h):

| | Idle, 165 W | Job left running, 285 W |
|---|---|---|
| Settles at | 28.5 °C | 32.5 °C |
| At 20:00, two hours in | 24.6 °C | 25.7 °C |
| Idle sound leaves category 1 (26.7 °C) | after 6.8 h | after 3.0 h |
| Reaches 28 °C | after 14.4 h | after 4.5 h |

Reaching 28 °C in the trace's two hours takes 531 W of steady heat, so about
366 W has to come from the building. With the room storing 300 or 1,200 kJ/K
that share is 127 W or 746 W, and the idle server reaches 28 °C after 6.7 or
26.6 h.

- **Dell's:** the quietest column's idle sound power, 4.3 B at 25 °C ambient
  and 5.0 B at 28 °C (Technical Guide Rev. A02, Table 19, read from a
  reseller's copy on 2026-12-18; Dell's own copy returned 403), and category
  1's 4.7 B idle limit.
- **The twin's reading:** the straight line between those two points, which
  meets 4.7 B at 26.71 °C. Dell prints no curve and nothing cooler than 25 °C;
  the twin holds 4.3 B from 23 to 25 °C. `idle_crossings()` never extends the
  line past either point.
- **Estimates with no source:** UA (30 W/K, the low end of the heat-sink
  card's range; the slider offers 30 to 100) and C (650 kJ/K, band 300 to
  1,200). The heat-sink card above keeps its own lighter room, three times the
  air (196 kJ/K) at 50 W/K, so the two cards agree only when given the same
  two numbers (`test_the_room_is_the_one_the_heat_sink_card_uses`).
- **Different from the spec:** DCI-379 put Dell's cold point at the trace's
  23 °C room and got 25.86 °C, 4.4 h idle and 2.2 h with a job running. Dell's
  table heads the row 25 °C, which gives 26.71 °C, 6.8 h and 3.0 h. The panel
  prints the 25.9 °C alternative beside its own. The spec's office was
  4 x 3.5 m (37.8 m³); the twin's is the 5 x 4 x 2.7 m room of the other two
  cards (54 m³, air alone 65.5 kJ/K). C is given directly, so no result moves.

## What it sounds like where you sit (DCI-120)

Everything above judges **sound power**, which belongs to the machine. A
person hears **sound pressure** at their chair, which also depends on the
distance and the room. The card under the tower drawing carries Dell's sound
power on each step to a chair, with two textbook formulas in
`backend/app/acoustics.py`:

- no room, source on a hard floor: `Lp = Lw − 10·log10(2π r²)`, which is
  `Lw − 7.98 dB` at 1 m;
- in a room: `Lp = Lw + 10·log10(Q/(4π r²) + 4/R)` with the room constant
  `R = S·ᾱ/(1 − ᾱ)` and `Q = 2`. The two terms are the direct sound and the
  sound the room hands back; they are equal at the critical distance
  `√(Q·R/(16π))`.

It is served by its own route, `GET /api/listener?distance_m=&room=&towers=`
(`distance_m` 0.5 to 6, `room` one of `hard`, `treated`, `free`, `towers` 1
or 2). `/api/office` and the office-day trace are byte for byte what they
were: `DayState` gained no field. The level at the chair is
`soundAtListenerDba` on each row of the answer's `steps`, beside Dell's
`soundBels` and `dellBystanderDba` for the same step, and it is `null` where
Dell declares no sound power. The page offers chairs at 0.5, 1, 1.5, 2, 3 and
4 m (the lists in `frontend/src/roomPlan.ts` and `frontend/static.json` must
agree, and a test holds them together); the route accepts any distance in
range.

**Whose figure is whose.**

| Figure | Whose |
|---|---|
| Sound power on each step (`soundBels`) | Dell's, T560 guide Table 19 |
| Bystander sound pressure (`dellBystanderDba`, the dB(A) in the tables) | Dell's, same table |
| The five acoustical categories and their limits | Dell's, T360 guide |
| Sound pressure at the chair, its direct and room parts, the critical distance | The twin's arithmetic |
| The office: 5 x 4 x 2.7 m, 88.6 m² of surface | Illustrative |
| Mean absorption 0.15 (hard) and 0.30 (treated) | Illustrative estimates, not measured |
| The bystander position taken as 1 m | The twin's reading; ISO 7779 was not opened |

What the model says for the illustrative office:

| Room | R | Critical distance | Lp − Lw at 1 m | 2 m | 3 m | 5 m |
|---|---|---|---|---|---|---|
| Hard (ᾱ = 0.15) | 15.6 m² | 0.79 m | −3.8 | −5.3 | −5.6 | −5.8 |
| Treated (ᾱ = 0.30) | 38.0 m² | 1.23 m | −5.8 | −8.4 | −9.1 | −9.5 |
| No room | none | none | −8.0 | −14.0 | −17.5 | −22.0 |

So in the hard room the chair is already past the critical distance at 1 m:
moving it from 1 m to 3 m takes off 1.8 dB, where with no room the same move
takes off 9.5 dB. Treating the room takes off 2.0 dB at 1 m and 3.5 dB at
3 m. The traced build idles at about 39 dB(A) at 1 m in the hard room, about
4 dB above Dell's bystander figure of 35. A second identical tower adds
3.0 dB anywhere.

**The check against Dell's own table.** Dell prints a sound power and a
bystander sound pressure for every cell of Table 19, twenty in all. Putting
the sound power through the no-room formula at 1 m gives Dell's sound
pressure within 0.5 dB on eleven of them. The nine that do not fit are named
in `BYSTANDER_EXCEPTIONS` in `engine.py`, shown on the page with their gaps,
and pinned by
`test_dells_table_fits_the_free_field_formula_except_the_named_cells`:

| Cells | Dell's figure minus the formula's |
|---|---|
| Basic, operating | +2 dB |
| Hilltop, all four rows | −6 dB each |
| Minimum, Basic, Mainstream and Feature Rich at maximum loading, 35 °C | +5 dB each |

Table 19 was re-read for this on 2026-12-10, in a reseller-hosted copy of the
guide's **Rev. A02** (February 2024); Dell's own Rev. A04 returned HTTP 403
that day. Every figure in `_ACOUSTICS` matches the re-read, so none of the
gaps is a transcription slip: they are in Dell's printed table. Whether
Rev. A04 prints the same sound-pressure figures was not checked. The guide
gives no reason for the gaps. Its footnotes say the sound power is declared
per ISO 9296 from ISO 7779 measurements and the sound pressure is "at the
bystander position" per the same standards. The formula assumes the machine
radiates evenly in every direction, and a bystander figure is taken at a few
set positions, so a machine that radiates unevenly would not fit it; that is
a possibility, not something the guide says, and the twin does not present it
as the reason.

Limits of the room model, also printed on the page: it takes the reflected
sound to be the same everywhere in the room (a diffuse field), which a small,
cluttered office is not, so levels are given as "about", to the decibel. The
floor plan is a schematic: the model has a distance and a room constant in
it and no wall positions. The level at the chair is never compared with
Dell's categories, which are limits on sound power; `ListenerStep` has no
category field and a test keeps it that way.

Sources for this section. Opened on 2026-12-10: The Engineering ToolBox,
"Propagation of Sound Indoors - the Room Constant" (the room equation and
`R = A/(1 − αm)`) and "Sound - Room Absorption Coefficients" (plaster 0.01 to
0.03, 12 mm gypsum board 0.04 to 0.07, wood floor 0.06 to 0.1, ordinary
windows 0.1 to 0.2, heavy carpet 0.3 to 0.7, acoustic tiles 0.4 to 0.8).
Those coefficients put a bare hard room near 0.06 and a carpeted room with
an acoustic ceiling near 0.26; the 0.15 used for the hard office allows for
furniture and people and is an estimate. Not opened: any acoustics textbook
(the spec asked for one; the equation is cited from the reference page
instead), ISO 7779, ISO 9296, and the T560 guide's Rev. A04.

The formulas live in the twin's own `backend/app/acoustics.py`, which imports
only `math`. DCI-120 proposed `twinkit/acoustics.py`; that file is outside
this component, so the module is here, written to be lifted out unchanged.

## Photos

None. Wikimedia Commons was searched on 2026-11-27 by product name, by product family and through its Dell hardware categories. It holds no openly licensed photograph of this product, so the tour keeps the schematic and shows no look-alike (the rule is in [`docs/IMAGE_PIPELINE.md`](../docs/IMAGE_PIPELINE.md)).
