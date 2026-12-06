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
backend/   app/{models,anatomy,engine,catalog,usecases,leveling,tour,main}.py + tests/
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

## Photos

None. Wikimedia Commons was searched on 2026-11-27 by product name, by product family and through its Dell hardware categories. It holds no openly licensed photograph of this product, so the tour keeps the schematic and shows no look-alike (the rule is in [`docs/IMAGE_PIPELINE.md`](../docs/IMAGE_PIPELINE.md)).
