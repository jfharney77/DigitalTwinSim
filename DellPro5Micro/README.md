# DellPro5Micro — external-adapter desktop digital twin

Same architecture as the other twins in this repo, applied to the **Dell Pro 5
Micro** (model P5M1260): a 1.17-litre business desktop, 182 x 178 x 36 mm, on
Intel Core Ultra Series 3 (Panther Lake) mobile processors, up to the 16-core
Core Ultra 7 366H vPro, with two DDR5 SO-DIMM slots (16 to 64 GB), two M.2 SSD
slots, an M.2 Wi-Fi card, one configurable option-port bay, and an external
power adapter: 90 W on a 4.5 mm barrel plug, or 100 W over USB Type-C. On sale
since spring 2026.

The name is Dell's: its support site titles the manual "Dell Pro 5 Micro
P5M1260 Setup and Specifications". The directory name matches it.

The one idea: **the brick is the budget.** The Pro 5 Micro is a desktop built
from laptop parts. The processor is a mobile one soldered to the board, the
memory is on SO-DIMMs, the drives are M.2, and the AC-to-DC power supply is not
in the box at all. Leaving the supply outside is a large part of how a desktop
fits in a litre, and it makes the adapter's rating the power budget for
everything: the processor, memory, drives, fan, and whatever the USB ports hand
on to bus-powered devices.

Two hero counters, both computed:

- `overBudgetWatts` exists to be 0. Each trace step declares five loads
  (`package`, `memory`, `storage`, `platform`, `ports`) and
  `engine.power_ledger()` sums them against the adapter's rating and returns
  `max(0, total - rating)`. The tests recompute the sum on every step, check
  that the day's peak comes within 5 W of the rating so the zero is tested
  under load, and check that a 125 W desktop processor in the same ledger
  reads 53 W over.
- `internalPowerSupplies` exists to be 0. `engine.internal_power_supplies()`
  counts adapter-kind regions inside the chassis zone of the anatomy; the test
  moves the adapter inside a copy of the map and the count becomes 1.

The honest cost is a ceiling, in two parts. Headroom falls to 5 W with the
ports loaded. And sustained work settles below burst, because one heatsink and
one blower remove the heat: `performancePercent` reads 100 on the burst and 95
on the sustained run, the trace's unique longest stage. That 95 is the one
measured figure in the trace (StorageReview's 30-minute Cinebench loop: 3,352
against a first pass of 3,513). At that step the adapter has more headroom
than during the burst, so the binding limit is heat, and the tests say so.

Related twins: `DellProMaxTowerT2/` is the opposite case (the supply is inside
the case and its rating decides the graphics card; here there is no card slot
to decide about). `DellThinClient/` shares this chassis size and keeps nothing
on the desk; this machine keeps everything. `DellXPS14/` runs the same
processor family on a battery. `DellThunderboltDock/` is the same power
accounting from the other end of a USB-C cable. `PhysicsClient/` models
burst-then-settle on laptops as an experiment.

```
backend/   app/{models,anatomy,engine,catalog,usecases,leveling,sources,usbc,
           tour,main}.py + tests/
frontend/  src/{api,types,level}.ts, App.tsx, components/{DeskView,AnatomyPage,
           CatalogPage,UseCasePage,DayControls,PowerCounters,LevelControl}.tsx
scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./scripts/start_all.sh` (backend :8092 background, frontend :5265
  foreground). Stop: `./scripts/stop_all.sh`.
- Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8092` (override with `API_TARGET`).
  Trace endpoint is `GET /api/workday` returning `WorkdayResponse`; also
  `/api/anatomy`, `/api/sources`, `/api/supplies`, `/api/catalog`, `/api/usecases`, `/api/tour`, `/api/levels`,
  `/api/health`. Pages: `/` (a day on the adapter), `#anatomy`, `#components`,
  `#usecases`, `#tour`, `#tour/<stepId>`, and `#phase=<name>` / `#step=N` deep
  links.

## The same day on a USB-C monitor's power

The rear Type-C port takes the machine's power, so a monitor can be the
adapter. `engine.source_table()` puts the trace's own loads against USB-C
sources of 45, 65, 90 and 100 W (`GET /api/sources`, drawn as a grid under the
trace). The trace does not change.

| Source | Burst | Sustained | Loaded | Left for the ports when loaded |
|---|---|---|---|---|
| 45 W | 33 W short | 25 W short | 40 W short | none |
| 65 W | 13 W short | 5 W short | 20 W short | none |
| 90 W | 12 W left | 20 W left | 5 W left | 20 W |
| 100 W | 22 W left | 30 W left | 15 W left | 30 W |

Boot (45 W) exactly fits a 45 W source. Dell's [back-view page](https://www.dell.com/support/manuals/en-us/dell-pro-p5m1260-micro/dellpro5-micro-p5m1260_ss_a00/back-view?guid=guid-023c65dd-0854-4bac-9f78-4c3d8b0082c2&lang=en-us)
(read through a summarising fetch) gives the port up to 100 W in and names a
100 W USB-C adapter. No minimum input was found, so 45, 65 and 90 W read
"acceptance unpublished". What the machine does when a step asks more than the
source offers is not published and not modelled. The fits and misses rest on
illustrative component watts. The monitor examples are
`DellProP27Conferencing/` and `DellAlienwareOLED39/`, both 90 W; neither was
tested with this machine.

## The cable sets the USB-C budget (DCI-249)

The grid above compares ratings at the source. `backend/app/usbc.py` adds the
cable (`GET /api/supplies`, drawn as a supply picker above the grid). The
picker's choice also drives the budget counters; the trace, the charts and the
performance figure stay on the 90 W barrel adapter.

A USB-C source offers more than 3 A only over a cable marked for 5 A. The board
then gets `V x I - I^2 x R`. R is the most the USB Type-C specification allows:
0.75 V round trip at rated current, so 0.15 ohm for a 5 A cable and 0.25 ohm for
a 3 A cable.

| Supply and cable | Board gets at 20 V / 19 V | Sustained, 70 W | Loaded, 85 W |
|---|---|---|---|
| 90 W barrel | 90 | 20 spare | 5 spare |
| 100 W, 5 A cable | 96.25 / 91.25 | 26.25 / 21.25 spare | 11.25 / 6.25 spare |
| 100 W, 3 A cable | 57.75 / 54.75 | 12.25 / 15.25 short | 27.25 / 30.25 short |
| 90 W monitor, 5 A cable | 86.96 / 82.46 | 16.96 / 12.46 spare | 1.96 spare / 2.54 short |

Sourced: the voltage drop limits and the marking rule
([USB Type-C specification 2.0](https://www.usb.org/sites/default/files/USB%20Type-C%20Spec%20R2.0%20-%20August%202019.pdf),
section 4.4.1 and table 3-1) and the adapter's 20 V, 5.00 A output (Dell's
Setup and Specifications PDF, table 13). Estimates: the 19 V low end (5% under
nominal, from memory of the USB Power Delivery specification, not confirmed)
and the step loads. These are worst cases for a compliant cable; a good one
loses less. The monitor ratings are inputs. The barrel adapter's own cable is
not modelled. What the machine does on a short supply is unpublished.

Phase order: `off → plug → boot → idle → burst → sustained → loaded → standby`.

| Step | Phase | Draw of 90 W | Headroom | Performance |
|---|---|---|---|---|
| 0 | off | 0 | 90 | — |
| 1 | plug | 1.2 | 88.8 | — |
| 2 | boot | 45 | 45 | — |
| 3 | idle | 12 | 78 | — |
| 4 | burst | 78 | 12 | 100 |
| 5 | sustained | 70 | 20 | 95 |
| 6 | loaded | 85 | 5 | 95 |
| 7 | standby | 2 | 88 | — |

## Invariants

Engine (`backend/tests/test_engine.py`; shared trace invariants, determinism
and AST purity come from `twinkit.testing`):

- Over-budget watts is 0 and draw is at or under the rating on every step.
- The ledger is recomputed: system = package + memory + storage + platform +
  ports, headroom = rating − system, over = max(0, system − rating).
- A desktop-class load would read over budget (the zero is not a copy).
- No power supply is inside the chassis, counted from the anatomy; moving the
  adapter inside changes the count.
- The budget is genuinely approached: the peak is the `loaded` step, at least
  90% of the rating, with the day's smallest headroom.
- The ports spend the same budget, watt for watt; USB devices are lit only
  when loaded.
- Port power leaves the box: chassis heat = system − ports, so the peak-draw
  step has less heat inside than the burst.
- The conversion loss is outside the chassis: wall = system ÷ efficiency.
- Power always arrives by the same outside path (outlet, adapter, DC-in);
  unplugged, nothing in the box is lit.
- Management is awake on standby power before the button is pressed.
- Sustained performance settles at the measured ratio (3,352 / 3,513), and the
  sustained limit is heat, not the adapter.
- The blower runs exactly when the processor works.
- The sustained run is the unique longest stage.
- Idle is at most a fifth of the budget.
- A 100 W USB-C supply changes nothing in the ledger but the limit. What that
  limit is depends on the cable (`backend/tests/test_usbc.py`): on a 5 A cable at
  its allowed worst the loaded step has 11.25 W spare at 20 V and 6.25 W at 19 V,
  against 5 W on the barrel; on a 3 A cable it is 27.25 W short.
- Source power is the inverse of board power, the shortfall never falls as cable
  resistance rises, and the barrel row equals the trace.
- A short supply reports the shortfall and no source, cable or wall watts.

Geometry (`backend/tests/test_anatomy.py`):

- The only AC-to-DC region is outside the chassis, strictly left of everything
  in it.
- The budget enters at one DC-in jack on the chassis edge, level with the
  adapter; the USB ports share that edge and face the devices they power.
- The regulators stand between the jack and every consumer.
- The heatsink and blower are the largest thing drawn and sit directly over
  the processor, at least as wide.
- The adapter is drawn larger than the processor it feeds.
- SO-DIMMs and M.2 slots come in identical pairs.
- One expansion point (the option bay); no card-slot, GPU or PSU kind exists.

Tour (`backend/tests/test_tour.py`): eight beats, 228 s, signature step
`the-brick-is-the-budget`, pinned to the `loaded` trace step by label and by
its numbers (85 W, 90 W, headroom 5 W, over budget 0).

## Sourced, illustrative, unpublished

**Sourced** (StorageReview's November 2026 review unless noted): the product
name and model number (also Dell's support site); dimensions, volume and
weight; both processors, the 366H's core layout and 25 W base power, NPU
ratings; two SO-DIMM slots, 16 to 64 GB, speeds; two M.2 SSD slots and the
Wi-Fi slot; the 90 W barrel adapter (19.5 V, 4.62 A) and the 100 W USB Type-C
alternative; the rear Type-C port's 100 W power input; every port and option
module; vPro Enterprise with AMT; the heatsink-and-blower description; the
30-minute Cinebench loop (3,513 → 3,352); prices; stand and monitor-mount kit.
Availability from March 31 (Liliputing) and worldwide sale by April 8
(Notebookcheck). The 2 TB maximum and the absence of an ECC option
(Notebookcheck).

**Vendor claims, labelled as Dell's:** "about 10% cooler than the previous
model" (reported by Liliputing, no test conditions); "first Pro series desktop
to support Copilot+".

**Illustrative stand-ins:** every per-component watt in the ledger (package,
memory, storage, platform, ports), including the 60 W burst and 52 W sustained
package figures and the 15 W of USB load; the 1.2 W standby and 2 W sleep
draws; the adapter's 89% efficiency (held flat); blower duty. No temperature is
shown, because StorageReview found no readable sensor and none was measured.

**Unpublished, and said so in the copy:** the power limits Dell sets for the
processor in this chassis; measured idle and load draw; any combined power
limit for the USB ports; what the firmware does if the load would exceed the
adapter's rating (the twin does not model it); behaviour on a USB-C supply
smaller than 90 W; Dell's full list of mounting options for this model (no
source opened confirms VESA mounting by name).

**Where research changed the brief.** The suggested idea held, with two
adjustments. The memory is plain DDR5 SO-DIMM; no source mentions CSODIMM. And
"sustained settles below burst" is real but small: 95.4% over 30 minutes, with
StorageReview describing a well-behaved curve whose all-core clock is set low
from the first minute, so the twin presents it as a modest thermal ceiling and
not as heavy throttling. Research also added a point the brief did not have:
the rear USB Type-C port takes the machine's power, so a monitor can be the
adapter.

**Sources that could not be opened:** Dell's Setup and Specifications page
loaded only its table of contents (the specification tables were empty), and
the PDF edition was opened only on 2026-12-15, for the power adapters
and the rear Type-C port. Dell's product page and any Dell press release
for this model were not found. Notebookcheck's launch article was seen in
search results only. Dell-attributed figures therefore come through
StorageReview, Liliputing and Notebookcheck.

## Photos

The guided tour shows licensed photographs, fetched once through the pipeline in [`docs/IMAGE_PIPELINE.md`](../docs/IMAGE_PIPELINE.md) (`images.json` is the manifest, `photos.lock.json` the record). Each caption says what the photo actually shows.

- `optiplex-3060-micro`: A Dell OptiPlex 3060 Micro, an earlier generation of Dell's one-litre desktop, not the Pro 5 Micro this twin models. There is no power supply in a case this size; it sits outside, as a brick. Credit: Cjp24 · CC BY-SA 4.0 · Wikimedia Commons. [Source](https://commons.wikimedia.org/wiki/File:Dell_OptiPlex_3060_Micro_%281%29.jpg).
