# DellPowerEdgeM9825 — CPU-only liquid-cooled rack digital twin

A digital twin of an IR7000 rack of **Dell PowerEdge M9825** sleds: Dell's
liquid-cooled, high-density compute sled on 6th Gen AMD EPYC processors
(AMD's Venice generation, up to 256 cores per processor), delivered in
factory-integrated IR7000 racks. Dell announced it at Dell Technologies
World on May 19, 2026 and stated availability in the second half of 2026.
No Dell specification sheet or product page for it had been found when this
twin was written (November 2026), so the twin describes it as announced and
does not claim it is shipping.

The one idea: **density without GPUs**. Every other liquid-cooled compute
twin in this repo is a GPU machine. Here the heat is CPU heat and the number
that matters is cores per rack, and a core is online only if the rack can
pay for it twice: in watts from the power shelves and in coolant through the
cold plates. The trace counts `coresOnline` against `coresSupported` (the
least of what the slots, the usable shelf watts and the coolant flow can
carry) and closes a heat ledger on every step.

Same architecture as the other twins: a pure-engine FastAPI backend, a
React/Vite frontend in the Dell clean-design skin, and the playback clock in
the frontend.

```
backend/   app/{models,anatomy,engine,catalog,usecases,leveling,tour,main}.py + tests/
frontend/  src/{api,types,level}.ts, App.tsx,
           components/{RackView,AnatomyPage,CatalogPage,UseCasePage,
                       PowerOnControls,PowerOnCounters,LevelControl}.tsx
scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./scripts/start_all.sh` (backend :8055 background, frontend :5228
  foreground). Stop: `./scripts/stop_all.sh`.
- Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8055` (override with
  `API_TARGET=...`). Trace endpoint is `GET /api/poweron` returning
  `PowerOnResponse`. Pages: `/` (bring-up), `#anatomy`, `#components`,
  `#usecases`, `#tour`, `#tour/<stepId>`, plus `#phase=<name>` and
  `#step=N` deep links.

Phases: `off → fill → verify → power → wave → post → boot → fabric → load →
steady` (11 steps; `wave` has two). Counters on every `PowerOnState`:
`coresOnline` (the hero: 0 → 36,864), `coresSupported`, `socketsPowered`
(0 → 72 → 144), `itWatts`, `shelfCapacityWatts`, `shelfHeadroomWatts`,
`liquidWatts`, `airWatts`, `flowLpm`, `coolantRiseC`, `fabricUp`.

Key invariants (enforced in `backend/tests/`):

- **Cores online never exceeds cores supported**, on every step, and
  `coresSupported` is recomputed from each step's own shelf capacity and
  flow by the pure function `cores_supported(slots, usable_watts, flow)`.
- **Nothing is supported until both budgets exist** — `coresSupported` is 0
  through `fill` and `verify` (flow, no shelves) and leaves 0 exactly when
  the shelves energize. Watts without flow and flow without watts both give
  0.
- **The bound is real** — as built (five 33 kW shelves, N+1, 120 L/min) the
  slots are the least of the three limits and no core is stranded. With four
  shelves the watts cover 66 nodes (33,792 cores); at 90 L/min the coolant
  covers 65. Both are tests.
- **The heat ledger closes exactly** — `liquidWatts + airWatts == itWatts`
  on every step, no tolerance. Heat is routed by where a part sits
  (`heat_ledger`): processors are on a cold-plate branch, so their watts go
  to liquid; memory, I/O and standby go to air and the rear door. At full
  load the liquid term is CPU heat only and at least 70% of the total.
- **The load never exceeds the shelves' N+1 capacity**, and headroom is
  capacity minus load.
- **Cores come online at boot, not before** — a powered socket is not a
  usable core; sockets are released in two waves (sled A of every enclosure,
  then sled B).
- **Firmware and DDR5 memory training is the unique longest stage** (max
  `cycleCost`).
- **The coolant rise carries the CPU heat inside its limit** — Q = ṁ·cp·ΔT
  on the cold-plate heat, about 10 °C of an allowed 12 at full load.
- **Geometry carries the lesson** — no GPU kind or label exists; the
  processors are the largest heat-producing area drawn; every processor
  sits on exactly one cold-plate branch and no memory or I/O block does (and
  the engine's routing set equals the map's); every branch runs manifold to
  manifold; the rear door stands beyond the return manifold and spans every
  enclosure.
- **Unpublished figures are labelled** — the stats and overview must say the
  node and core counts are not published and that 36,864 is the twin's
  arithmetic.
- **The tour's signature step `every-core-paid-for`** pins the trace step
  labelled "Full load — every core paid for in watts and coolant".

What is sourced and what is not:

- Sourced (Dell, May 19, 2026 release): the M9825 is liquid-cooled, uses
  6th Gen AMD EPYC processors, ships in factory-integrated IR7000 racks,
  "scales reliably beyond the limits of air-cooled racks", and will be
  available in 2H 2026. The 18th generation's "up to 70% better performance"
  and "13-to-1 consolidation" are Dell's internal analysis.
- Sourced (Dell, M7725 release, spec sheet and product page): the
  predecessor M7725 belongs to the **IR7000** (not the IR5000); a 1OU M7701
  enclosure holds two two-socket sleds; 64 or 72 nodes and 24K–27K cores per
  rack; liquid on the processors and air for the rest; a 6 × 5,500 W power
  shelf; iDRAC 10. The IR7000 is 21-inch and built for up to 480 kW.
- Sourced (AMD, via coverage): 6th Gen EPYC reaches 256 cores per processor.
- Third-party only: that the M9825 is two-socket, and "up to 8 TB per
  socket" (Serverflow). Dell's release does not state either.
- Not published, so not invented: the M9825's enclosure layout, nodes per
  rack, cores per rack, memory slots, network options, per-node power, what
  beyond the processors is under liquid, power sequencing, and whether it is
  shipping. The twin carries over the M7725's 72-node geometry and its
  liquid/air split and labels both as assumptions; 36,864 cores per rack
  (72 × 2 × 256) is the twin's arithmetic.
- Illustrative: every wattage, flow, temperature and timing in the trace,
  the five-shelf N+1 build, and the two-wave release.

Sources:

- Dell press release, May 19, 2026 — https://www.dell.com/en-us/dt/corporate/newsroom/announcements/detailpage.press-releases~usa~2026~05~dell-technologies-reimagines-the-modern-data-center-for-the-ai-era.htm
- ServeTheHome, May 22, 2026 — https://www.servethehome.com/dell-showcases-upcoming-epyc-venice-poweredge-systems-adds-new-5-8pb-powerstore-elite/
- StorageReview — https://www.storagereview.com/news/dell-expands-powerstore-poweredge-powerprotect-and-automation-portfolio-for-ai-era-data-centers
- heise online — https://www.heise.de/en/news/Dell-PowerEdge-Up-to-70-percent-more-performance-for-data-centers-11303892.html
- Serverflow (third-party) — https://serverflow.ru/blog/novosti/dell-pokazala-servery-poweredge-18-go-pokoleniya-na-baze-amd-epyc-venice-9006/
- Dell press release, October 2024 (M7725, IR7000) — https://www.dell.com/en-us/dt/corporate/newsroom/announcements/detailpage.press-releases~usa~2024~10~dell-servers-storage-at-ocp.htm
- Dell M7725 spec sheet — https://www.delltechnologies.com/asset/en-ca/products/servers/technical-support/poweredge-m7725-spec-sheet.pdf
- Dell M7725 product page — https://www.dell.com/en-us/shop/ipovw/poweredge-m7725
- TechSpot, AMD EPYC Venice — https://www.techspot.com/news/108319-amd-unveils-epyc-venice-256-cores-2nm-process.html

Cross-references: `DellIR7000/` (the rack and loop this sled lives in, and
the heat balance this ledger follows), `PhysicsCDU/` (the coolant plant),
`DellPowerEdgeXE8812/` (the fanless GPU rack whose air term is zero; here it
is not), `DellPowerEdgeXE9712/` (a GPU rack at about three times the power),
`DellPowerEdgeR760/` (memory training, one server at a time),
`PhysicsRackPower/` (shelves, phases and breakers), `DellIDRAC/`, and the
fabric twins the network cards plug into.

## Coolant properties

The coolant's density and specific heat are not typed in this twin. They are
read from the shared table in `twinkit/fluids.py` (`DOWFROST_30V`): Dow's
typical properties for DOWFROST heat transfer fluid at 30 % propylene glycol
by volume (Technical Data Sheet, Form No. 180-01314-1019, page 3, five rows
from 10 to 120 °C; [a distributor's copy of the sheet](https://cdn.shopify.com/s/files/1/0299/3356/8138/files/DOWFROST_Inhibited_Food_Grade_Propylene_Glycol_Heat_Transfer_Fluid_Technical_Data_Sheet.pdf),
opened 2026-12-10). The table is not extrapolated outside 10 to 120 °C.

- Read at 40 °C, a printed row: 1,019.56 kg/m³ and 3.903 kJ/(kg·K), which is
  3.979 kJ per litre per kelvin, or about 66 W per L/min per kelvin. The
  40 °C is illustrative, a mid-loop temperature.
- The coolant is of the PG25 class and this is Dow's 30 % table, the nearest
  one that was opened. No 25 % table was read, so the figures are Dow's
  typical PG30 values standing in for PG25, not a measurement of it.
- Until December 2026 the engine typed 1.02 kg/L and 3,800 J/(kg·K), 2.6 % less
  heat per litre. With the table the full-load rise reads 10.0 °C where it read
  10.2, the loop's capacity at 120 L/min and a 12 °C rise is 95.5 kW (86 nodes)
  where it was 93.0 kW (84), and at 90 L/min the coolant covers 65 nodes where
  it covered 63.
- `python3 tools/fluid_audit.py --check` fails if a density or specific heat
  is typed into a backend again.

## A partly used rack (TI-078)

`GET /api/packing?busy=0.5` (and `POST /api/packing`, which the slider on the
bring-up page uses) compares three placements of the same work: spread over
every node, packed with the rest booted and idle, and packed with the rest off.
A booted, idle rack draws 51,120 W, 47.3 % of its 108,000 W full load. At half
load the first two draw 79,560 W and the third 55,080 W. Packing fills whole
nodes and leaves at most one partly busy, so the three always do the same work.
Restore time is the trace's own, shelves on to network up (15 minutes).

Two assumptions: node power is linear between idle and full load, which real
hardware is not; and an emptied sled can be powered off and on by software.
Dell's [iDRAC Redfish scripts](https://raw.githubusercontent.com/dell/iDRAC-Redfish-Scripting/master/Redfish%20Python/GetSetPowerStateREDFISH.py)
change a PowerEdge server's power state (opened 2026-12-12 through a summary);
nothing read confirms it for the M9825. Every wattage is this twin's estimate
(`backend/app/packing.py`).

## Margins (DCI-204)

`GET /api/margins` and the panel on the bring-up page report all three limits
`cores_supported` takes the least of, and the air path it does not count. At
the twin's settings slots bind (72 nodes); the shelves would cover 88 (22.2 %
to spare) and the coolant 86 (20.6 %). Coolant binds first as the processors
draw more (above 663 W a socket; power at 716 W) or below 99.5 L/min. The air
row uses Dell's enclosed rear door, up to 80 kW as ITPro reported it, and is
not counted: Dell has not said an M9825 rack carries that door. The engine
re-holds a reserve shelf after a failure, so its rule strands 3,072 cores on
the first lost shelf; spending the reserve keeps all 72 nodes until a second
is lost. The panel shows both. Shelf rating is Dell's; node watts and coolant
are this twin's estimates (`backend/app/margins.py`).

## Photos

None. Wikimedia Commons was searched on 2026-11-27 by product name, by product family and through its Dell hardware categories. It holds no openly licensed photograph of this product, so the tour keeps the schematic and shows no look-alike (the rule is in [`docs/IMAGE_PIPELINE.md`](../docs/IMAGE_PIPELINE.md)).
