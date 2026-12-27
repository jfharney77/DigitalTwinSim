# DellPowerRack — a factory-integrated rack's delivery

A narrative digital twin of **Dell PowerRack**, the rack-scale family Dell
announced at Dell Technologies World on May 18, 2026: PowerRack for compute,
PowerRack for networking and PowerRack for Exascale storage, each managed by
the Dell Integrated Rack Controller (IRC).

## The one idea

**The rack is the product.** Every connection inside a rack is made and
tested at the factory, so the site's work is the services that cross a
rack's boundary: power, coolant and uplinks. The trace is not a power-on.
It follows one rack of each kind from order to production and keeps a
ledger of every connection the drawing stands for.

- Hero counter: `inRackConnectionsMadeOnSite`, which exists to be **0**. It
  is counted from the ledger (`engine.connection_ledger`), not written down.
  Reschedule the in-rack work into a site phase and the same function
  returns 70; a test does exactly that.
- Ledger identity: 70 connections made at the factory + 8 made on site = the
  78 the drawing carries, each made exactly once.
- The honest cost: the factory's end-to-end test is the unique longest stage.
  The integration work is moved, not removed.

This twin does not repeat what its neighbours cover. What a compute rack
does once powered is `DellPowerEdgeXE9712/` and `DellPowerEdgeXE8812/`; the
fabric the switches form is `DellPowerSwitchSN6000/`; the switch itself is
`DellPowerSwitchSN6600/` (built in the same round; not depended on here);
the coolant loop is `DellIR7000/`; the CDU and the IRC as a policy plane are
`PhysicsCDU/`; the storage read path is `DellExascale/`. Here the IRC plays a
different part: it holds the factory test record a rack is rechecked against
on site.

## Where research changed the brief

- **The "six hours" evidence is not about PowerRack.** Dell's blog says
  racks run workloads in "just over six hours" and cites a Principled
  Technologies study Dell commissioned. That study measured Dell's ProDeploy
  services on two PowerEdge R660 and two XE9680 servers with one InfiniBand
  switch. The PowerRack-specific figure, "within six and a half hours or
  less after delivery", is a statement by Dell's Varun Chhabra reported by
  DCD. The twin uses 6.5 h as the site total and labels it Dell's claim.
- **The suggested hero held, but as a count.** The brief suggested
  "components cabled on site inside the rack (exists to be 0)". It is built
  as a connection ledger so the zero is derived.
- **Three racks arriving together is a scenario.** Availability was
  staggered, so no buyer in May 2026 could order the picture the twin draws.
  The copy says so on the landing page, in step 0 and in the tour.
- **Switch model naming is inconsistent across sources**: DCD prints
  SN6600-L-D, ITPro "SN6600 LG", a reseller lists SN6600-LD, Techzine
  SN6600. The twin says "SN6600" and reports the variants.

## Sourced, illustrative, unpublished

**Sourced (and whose claim it is)**

- Three PowerRack kinds; factory-integrated, pre-validated, end-to-end
  tested before shipping; managed by the Integrated Rack Controller; removes
  "days or weeks" of on-site assembly and wiring (Dell blog).
- Networking rack: eight PowerSwitch SN6600 switches, more than 800 Tb/s
  (Dell, via DCD, Techzine, ITPro).
- Storage rack: for 10+ PB environments; file, object and block
  personalities, block expected 1H 2027; up to 6 TB/s per rack for Lightning
  (Dell's internal analysis, per its blog).
- PowerCool CDU C7000: more than 220 kW in 4U, facility water to 40 °C
  (Dell internal testing), Q3 2026 (Dell blog, Techzine).
- IRC: new release with expanded remote device connectivity and rack-wide
  orchestration (Techzine).
- Six and a half hours from delivery to live workloads (Dell's claim, via
  DCD).

**Availability, stated honestly**

- Compute: available at announcement (DCD, May 18, 2026).
- Networking: Dell said September 2026. Not confirmed as shipped here.
- Storage: Dell said second half of 2026. Not confirmed as shipped here.

**Illustrative stand-ins (labelled in the UI)**

- 102.4 Tb/s per switch. It comes from a search summary of a reseller
  listing for the SN6600-LD; the listing page itself, when opened, named only
  the Spectrum-6 chip. It is the per-switch figure consistent with Dell's
  "more than 800" from eight (8 x 102.4 = 819.2). Not confirmed on a Dell
  spec sheet.
- Four compute trays, four storage nodes, and the connection counts (70
  internal, 8 site, one landing per service per rack).
- Every duration except the 6.5 h site total: factory integration (40 h),
  end-to-end test (72 h), transit (a week), and the split of the site hours.
- The storage rack drawn air-cooled; the networking rack drawn with an
  in-rack CDU.

**Unpublished, and said to be**

- Server models, tray and node counts, cable counts and rack power for any
  PowerRack; the factory test plan and its duration; how populated racks are
  packed and whether loops ship filled; the on-site acceptance procedure.
  The IRC diffing a rack against its factory record is the twin's reading.

**Sources not opened**

- Dell's PowerSwitch SN6000 series spec sheet (linked from the reseller
  page; could not be opened).
- The ITPro article was read through an aggregator's summary and search
  results, not directly.
- The Principled Technologies report and the DCD article were read through
  search-result extracts, not fetched in full.
- Dell's IRC support documentation is linked but was not read.
- No Dell press release or `dell.com/PowerRack` product page was opened.

## The factory queue (DCI-215)

`GET` and `POST /api/factory` (`backend/app/factory.py`, pure; panel
`frontend/src/components/FactoryPanel.tsx` under the delivery trace). The
trace, its ledger and its golden digest are unchanged. Stage times are read
from the engine: integration 40 h, test 72 h, transit 168 h, site 6.5 h.

One integration bay feeds the test bays, so a line needs 1.8 test bays per
integration bay, and one test bay takes at most 2.33 racks a week. With random
orders and no retests, one test bay makes a rack wait 27 h at 1 order a week,
65 h at 1.5, 216 h at 2 and 594 h at 2.2 (of which 18 h at 2 a week is in
front of integration: in a two-station line with fixed times the two waits add
to the slower station's alone). A 10% retest rate makes the 216 h into 327 h
and 20% into 563 h; over 90% of the rise is extra load, not extra variability.

**A second test bay removes the test queue altogether**: racks leave
integration at least 40 h apart and two bays free one every 36 h. The wait is
then the integration bay's, 18 h at 2 a week and 400 h at 4 a week. The
textbook two-server figure for the test alone (8 h and 100 h) assumes racks
reach it at random; the panel shows it in its own column. Scheduled orders
with no retests never wait below capacity.

Dell's blog (opened 2026-12-12) gives no factory capacity, test duration or
lead time, so all of these remain illustrative.

## A link loose in transit (TI-081)

`GET /api/delivery?scenario=loose-in-transit` (`backend/app/scenarios.py`,
pure; `#scenario=loose-in-transit` in the UI, `GET /api/scenarios` lists the
two ids, an unknown one is a 404). The default trace follows the engine as
far as `uplinks`; then `verify-fails` (compute tray 3's data link is down and
the compute rack is held), `two-online` (networking and storage live at 6.5 h),
`reseat`, `reverify`, `online`. Counts come from `engine.connection_ledger`
with its `remade` argument: 70 made at the factory, 9 pieces of work on site,
78 connections, and in-rack work on site reads 1 from `reseat` on. The held
rack is live at 9 h; a what-if with no factory record, testing all 20 of its
links with the bad one last, reaches 14 h.

No failure rate is known and none is implied. Dell has published no on-site
acceptance procedure (a web search on 2026-12-12 found none), so the record
comparison is the twin's reading. The 1 h reseat, the 1.5 h recheck and the
0.25 h per tested link are estimates.

## Invariants (backend/tests)

Trace (`test_engine.py`), phase order
`order → integrate → burnin → ship → position → power → coolant → uplinks → verify → online`:

- `inRackConnectionsMadeOnSite == 0` on every step, and the count is
  recomputed independently from each state's `madeConnections`.
- The ledger is not a constant: scheduling the internal work on site makes
  the same function report 70.
- Ledger closes on every step; every connection scheduled exactly once.
- All 70 internal connections are made in `integrate`, a factory phase,
  before the test that exercises them.
- The site makes only dock landings: 3 power, 2 coolant, 3 data.
- The factory end-to-end test is the unique longest stage, and the factory
  stages outlast the whole site visit.
- Racks are validated before they ship; location runs factory, transit, site.
- The site clock starts at delivery and ends at 6.5 h.
- Coolant is landed before any rack runs (liquid before silicon, as in
  XE9712 and XE8812); power lands before the rack controllers wake.
- `switchingTbps` is 0 until online, then 8 x 102.4 = 819.2.

Geometry (`test_anatomy.py`):

- The three racks are drawn as peers with identical outlines.
- Site services lie outside every rack and belong to none.
- Every dock sits on its rack's edge, facing its service.
- One IRC per rack, same place, same size.
- Every connection is internal to one rack or a site service landing at a
  dock; a boundary crossing outside a dock cannot be constructed
  (`scope_of` raises).
- Every device is fully connected inside its own rack.
- The networking rack draws all eight switches.
- Only liquid-cooled racks have a coolant dock.

Tour (`test_tour.py`): signature step `nothing-cabled-on-site`, pinned to
the `online` trace step by label; factory beats precede site beats; site
beats light only docks and site services; the time claim is always
attributed to Dell.

## Run and test

```
./DellPowerRack/scripts/start_all.sh     # backend :8080, frontend :5253
./DellPowerRack/scripts/stop_all.sh
cd DellPowerRack/backend && . .venv/bin/activate && python -m pytest -q
cd DellPowerRack/frontend && npm run build
cd DellPowerRack/frontend && npm test    # node --test: thread layout and ledger chips
```

Vite proxies `/api` to `http://localhost:8080`. Endpoints: `GET /api/delivery`
(the trace), `/api/anatomy`, `/api/catalog`, `/api/usecases`, `/api/tour`,
`/api/levels`, `/api/health`; all prose endpoints take `?level=1..5`.

Pages: delivery trace (landing; `#phase=<name>`, `#step=N`,
`#scenario=loose-in-transit`, combined with `&phase=`), `#anatomy`,
`#components`, `#usecases`, `#tour` and `#tour/<stepId>`.

```
backend/app/   models, anatomy (regions + connection ledger), engine, catalog, usecases, leveling, tour, main
frontend/src/  App.tsx, api.ts, types.ts, level.ts, components/{RackView,AnatomyPage,CatalogPage,UseCasePage,DeliveryControls,DeliveryCounters,LevelControl}.tsx
```

`RackView.tsx` derives each rack's outline from the regions' `rack` field
and draws the eight site landings from `anatomy.connections`, heavy once the
trace has made them. It also draws the work the factory did (DCI-151): one
thread per `internal` connection (70), broken and faint until the trace has
made it and solid after; a tag on each rack's top edge that reads "Tested at
factory" once `racksValidated` is 3; and a line under each rack counted from
the connections and `madeConnections` ("20 made at factory · 3 on site"),
with a fourth line for in-rack work done on site, which is 0. The routes and
counts come from `frontend/src/threadLayout.ts`, a pure module tested by
`frontend/test/threadLayout.test.ts` against `test/fixtures/delivery.json`;
`backend/tests/test_frontend_fixture.py` keeps that file equal to what the
backend emits. A thread's route is a drawing choice: it runs in the rack's
"Factory cabling" column and says which two parts are joined and by what
medium, not where a real cable lies. No product photos ship and there is no schematic in
`frontend/public/`.

Template: `DellPowerEdgeXE8812/`.

## Photos

None. Wikimedia Commons was searched on 2026-11-27 by product name, by product family and through its Dell hardware categories. It holds no openly licensed photograph of this product, so the tour keeps the schematic and shows no look-alike (the rule is in [`docs/IMAGE_PIPELINE.md`](../docs/IMAGE_PIPELINE.md)).
