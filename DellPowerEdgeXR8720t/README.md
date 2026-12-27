# DellPowerEdgeXR8720t — a Cloud RAN distributed unit in one sled

Same architecture as the other twins in this repo, applied to the **Dell
PowerEdge XR8720t**: a half-width 2U compute sled for the XR8000r chassis
with one Intel Xeon 6 SoC (up to 72 cores, Intel vRAN Boost integrated), up
to 24 SFP28 ports at 25 GbE on its front face on Intel E830 adapters with
hardware timing support (PTP, PTM, SyncE), SMA timing connectors, and DC
power from the chassis's two shared 1,400 W -48 V supplies.

**Status: announced September 30, 2025; Dell stated global availability in
Q1 2026.** Dell's shop page lists the sled. This twin has not verified which
processor options are orderable: a reseller's copy of Dell's technical guide
lists the 40-core part at launch and the 64- and 72-core parts as not
available at initial launch.

The one idea: **a whole Cloud RAN distributed unit (DU) in one sled.** The
layer-1 accelerator is inside the processor, the fronthaul ports for every
radio are on the sled's own front face, and the timing hardware is beside
them, so a cell site that needed several servers needs one. Dell calls it
"the industry's first single-server solution for Open RAN and Cloud RAN", a
claim its release footnotes to Dell's internal analysis. The second lesson:
**no sector goes on air before the sled's clock is locked** to the network
timing source.

One correction to the idea as first assigned, from the research: the
accelerator moving from a PCIe card into the processor is **not new with
this sled**. Intel integrated vRAN Boost in the previous Xeon generation
(The Mobile Network, Feb 2025), and the Xeon 6 SoC keeps it. What this sled
adds is enough cores and ports beside the accelerator for the whole DU:
Dell's blog says "double the ports and more than double the cores". The copy
says so wherever the accelerator is discussed.

```
backend/   app/{models,anatomy,engine,catalog,usecases,leveling,tour,reach,fronthaul,main}.py + tests/
frontend/  src/{api,types,level}.ts, App.tsx, components/{SledView,AnatomyPage,
           CatalogPage,UseCasePage,CellSiteControls,CellSiteCounters,FronthaulPanel,
           LevelControl}.tsx
           public/xr8720t-cell-site.svg (self-made schematic, credited)
scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./scripts/start_all.sh` (backend :8065 background, frontend :5238
  foreground). Stop: `./scripts/stop_all.sh`.
- Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd frontend && npm run build` (install with
  `npm install --workspaces=false` so the repo-root lock is left alone).
- Vite proxies `/api` → `http://localhost:8065`. Trace endpoint is
  `GET /api/cellsite` returning `CellSiteResponse` (the trace plus an
  `arithmetic` block with the sum behind `serversPerSite`). Pages: `/`
  (trace), `#reach`, `#anatomy`, `#components`, `#usecases`, `#tour`,
  `#tour/<stepId>`, plus `#phase=<name>` / `#step=N` deep links.

Phases: `off → power → boot → timing → fronthaul → layer1 → onair` (nine
steps; `boot` has two: memory training, then the OS and DU software;
`timing` has two: SyncE frequency lock, then PTP phase lock).

Counters on `CellSiteState`: the hero pair **`serversPerSite`** (exists to
be 1) and **`acceleratorCards`** (exists to be 0); **`unsyncedSectors`**
(exists to be 0); `frequencyLocked`, `timingLocked`, `coresOnline` (0 → 72),
`fronthaulLinksUp` (0 → 18), `phyRunning`, `sectorsOnAir` (0 → 3,
illustrative), `powerWatts`, `fanPercent`.

Key invariants (enforced in `backend/tests/`):

- **One sled is the whole site, and the number is computed** —
  `serversPerSite` is `servers_needed(SITE, SLED)`: the larger of
  ceil(ports needed / sled ports) and ceil(cores needed / sled cores). The
  sled's 24 ports are summed from the drawn port regions; 72 cores is
  Dell's figure. The illustrative site needs 20 ports and 54 cores, so the
  answer is 1. The same function returns 2 for a sled with half the ports,
  2 for the 40-core processor, and 2 for a fourth sector; tests pin all
  three, so the counter is not a constant.
- **No accelerator card** — `acceleratorCards` is counted from
  `FITTED_CARDS`, which must equal the `nic` regions on the map and be all
  Ethernet. The accelerator region lights exactly when layer 1 runs, with
  the cores.
- **No carrier before lock** — `timingLocked` turns true in the `timing`
  phase, strictly before the first step with `sectorsOnAir > 0`, and never
  turns false. `unsyncedSectors` is computed by `unsynced_sectors()` and is 0
  on every step. Frequency (SyncE) locks before phase (PTP). Fronthaul
  links, layer 1 and the two fronthaul cards all wait for the lock.
- **Timing lock is the longest stage** — unique max `cycleCost` on "Phase
  and time lock over PTP", and the longest span in illustrative seconds. It
  is the honest cost of running a radio network on a server: a data-center
  server never waits for it.
- **Order** — cores up, then lock, then fronthaul links, then layer 1, then
  sectors. Management and the DC feed are lit on every step after DC; fans
  run exactly when the processor does; power never falls and two sleds fit
  one 1,400 W supply.
- **Geometry carries the lesson** (`test_anatomy.py`): every port, the
  timing connectors and the management ports sit on the one front face
  (x = 0) and nothing else does; the three port groups are identical; the
  timing region is adjacent to a port group; the accelerator lies inside
  the processor package's box, beside the cores and smaller than them, and
  no other region enters that box; no region kind or label names a PCIe
  slot or riser; the only power region is a small feed at the rear edge
  whose copy says the sled has no supply of its own; fans span the rear.
  The canvas is the R760/R770 twins' 100 × 46.

Tour: seven beats, 206 s, signature step `one-sled-one-cell-site`, pinned to
the trace step labelled "Sectors on air" (three sectors up, 0 cards, 1
server recomputed in the test, 0 unsynced). The longest stage has its own
beat, `clock-before-carrier`.

## Timing loss and holdover (DCI-144)

`GET /api/cellsite?scenario=timing-loss` and `?scenario=timing-loss-tcxo`
append an outage to the bring-up (`GET /api/scenarios` lists the ids; an
unknown id is a 404; `#scenario=<id>` in the UI, composable with `&step=N` or
`&phase=<name>`). The bring-up answer is unchanged: the four new state fields
(`timeErrorNs`, `holdoverLeftS`, `inHoldover`, `oscillator`) and the response's
`scenario` key are omitted when unset. `GET /api/holdover` serves the closed
form's five-case table and the backwards-read ratings (`backend/app/holdover.py`).

An hour after the sectors go on air PTP is lost and SyncE keeps arriving
(`ptp-lost`), then two hours later SyncE goes too (`synce-lost`) and the
source returns ten hours after that (`restored`). The time error grows as
x0 + y t + a t^2 / 2; holdover is the first t with x = 1.5 us.

| Case | Holdover |
|---|---|
| OCXO, PTP and SyncE both lost | 13.7 h |
| OCXO, cabinet warming 5 °C | 12.1 h |
| OCXO, PTP lost, SyncE kept | 333 h |
| TCXO, both lost | 19.9 min |
| TCXO, 20 °C swing | 10.0 min |

With the module (OCXO) the sectors never leave the air. On the plain-crystal
counterfactual they mute at 19.7 min after SyncE goes (x0 is then 307 ns, not
300) and return at the relock. `unsyncedSectors` now counts sectors on air
while the clock is neither locked nor inside the budget, and is 0 on every
step of all three traces.

- **Budget, 1.5 us:** ITU-T G.8271 accuracy level 4 (LTE-TDD, NR TDD), read in
  Calnex's one-page summary (https://calnexsolutions.atlassian.net/wiki/spaces/GDW/pages/9437354);
  3GPP's 3 us between neighbouring cells (TS 38.133), read in Ericsson
  Technology Review (https://www.ericsson.com/en/reports-and-papers/ericsson-technology-review/articles/5g-synchronization-requirements-and-solutions).
  Neither standard was opened; both readings are secondary.
- **Ratings, 4 h and 8 h:** ServNet UK's copy of Dell's technical guide
  ("a 4- or 8-hour OCXO", not at initial launch).
- **Estimates:** every oscillator figure (y0, aging, temperature
  coefficient, each with a range in `holdover.py`), x0 = 0.3 us, the SyncE
  residual of 1e-12, and the outage timeline. Reading the ratings backwards
  (residual offset under 7.9e-11 for 4 h, 3.3e-11 for 8 h) is an inference
  from the model, not a Microchip or Dell figure.
- The counterfactual is a second scenario on the same step grid, not the
  `twinkit/compare.py` map swap: the hardware drawn is the same sled.

## Distance to the radios (TI-036)

`#reach` and `GET /api/reach` (pure module `backend/app/reach.py`): the sled
can sit at a hub serving several masts only if the fibre route fits a one-way
fronthaul delay budget. `max_km = (budget - switches x us_per_switch) / 4.9`.
At 100 us with no switch that is 20.4 km. A mast beyond it is reported
unservable; sleds do not fix distance. The bring-up trace is unchanged and
still counts one server.

| Masts served | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|---|
| Sleds, direct fibre (20 ports a site) | 1 | 2 | 3 | 4 | 5 | 5 |
| Sleds, aggregation switch (8 ports a site) | 1 | 2 | 3 | 3 | 4 | 5 |

On direct fibre the ports set the count; behind a switch the cores do. The
counts are `servers_needed` of the summed demand, so they let one site's
radios split across two sleds. Kept whole, a sled holds one site (54 of 72
cores) and the hub needs one sled a site. Each site's two transport ports are
counted again at the hub, which is an assumption.

- **Read:** the eCPRI Transport Network Requirements V1.2 (2018-06-25),
  Table 1A: High25 / High100 / High200 / High500 are 25 / 100 / 200 / 500 us
  maximum one-way frame delay, fibre propagation and switching included.
  ADVA's 2019 talk for "a few us per network element" and 5 us/km.
- **Seen in a search excerpt only:** Corning's SMF-28 Ultra group index
  (about 1.468), from which 4.9 us/km follows. corning.com refused the fetch.
- **Estimates and assumptions:** the delay per switch (3 us default, 0.6 to
  10 offered), three radios per aggregated 25 GbE link (three 4-stream radios
  come to 21.5 Gb/s in the DCI-239 estimate, which fits), the masts and distances.
- **Not read:** O-RAN's fronthaul delay categories, IEEE 802.1CM.
- **Not stated by Dell:** any maximum distance, or that the sled's ports
  terminate an aggregated fronthaul.

## Bits per radio link (DCI-239)

`backend/app/fronthaul.py` (pure) estimates what one 25 GbE port carries for
one radio, on an O-RAN 7.2x split with block floating point (BFP)
compression, so the one-port-per-radio rule is computed. One stream on a
100 MHz carrier at 30 kHz is 273 blocks x (24 x bits + 8) bits x 28,000
symbols a second, plus 4.4% framing: 1.79 Gb/s at 9 bits.

| Radio | 9 bits | 8 bits | 7 bits |
|---|---|---|---|
| 4 streams | 7.15 Gb/s, 1 port | 6.38, 1 | 5.62, 1 |
| 8 streams | 14.30, 1 | 12.77, 1 | 11.24, 1 |
| 16 streams | 28.60, 2 | 25.54, 2 | 22.47, 1 |

The twin's 4-stream radios fill 29% of a port, so the site is limited by ports
and still needs 18 for fronthaul. `fronthaulPeakGbps` (128.7 for the site)
appears on the steps with links up and is absent before. The use case
`massive-mimo-sector` uses 16-stream radios: three sectors of three need 20
ports at 9 bits or 11 at 7, one sled either way; three sectors of six need 38
or 20, which is two sleds or one.

- **Invariants** (`tests/test_fronthaul.py`): no port filled past 90%, and one
  port fewer would be; the default site needs 18 fronthaul ports and one sled.
- **Read:** the resource block table, 3GPP TS 38.101-1 V17.5.0 Table 5.3.2-1
  (https://www.etsi.org/deliver/etsi_ts/138100_138199/13810101/17.05.00_60/ts_13810101v170500p.pdf);
  one compression octet per block, O-RAN CUS-plane v12.01 Table 8.3.3.15-1
  (https://www.etsi.org/deliver/etsi_ts/103800_103899/103859/12.00.01_60/ts_103859v120001p.pdf).
  DCI-239 counted only the 4-bit exponent; the field is an octet with 4
  reserved bits, so these figures are about 2% above the spec's.
- **Assumptions:** the 4.4% overhead (frames of about 1,500 bytes), the 90%
  ceiling, the carrier, streams and bit width of the site. The 16-stream radio
  at 7 bits sits at 89.9% of a port, so its single port depends on the first
  two.
- **Left out:** control and synchronization traffic, the signal-quality cost
  of fewer bits, and the extra cores more streams need. The rate is the peak in
  the larger direction, whichever that is for the radio.

## What is sourced and what is not

Sourced, with URLs in the anatomy `sources` (all eight were opened):

- Dell press release, Sept 30, 2025: the single-server claim and its
  footnote ("Based on internal analysis, September 2025"), up to 72 cores
  with integrated vRAN Boost, 24 SFP28 and 600 GbE, Intel E830-XXVDA8F,
  "hardware-enhanced timing follower", PTP/PTM/SyncE, 430 mm, -5 to 55 °C,
  NEBS Level 3, Q1 2026, partner and operator statements (TELUS's mentions
  a dual-sled configuration; the copy repeats that).
- Dell product page: half-width 2U sled for the XR8000r, HCC up to 40 /
  XCC up to 72 cores, 4 or 8 DDR5 slots (384 / 768 GB), the two port
  builds (8 embedded SFP28 + two 8-port DSFF OCP cards, or 2 QSFP + three
  PCIe slots), SMA ePPS in/out and optional GNSS, three M.2, 1,400 W
  -48 VDC, four fan modules, dimensions, OS list.
- Dell blog: "double the ports and more than double the cores", "16 to 24
  ports", GR-3108 Class 1, the XR8720t + XR8620t pairing in one chassis.
- StorageReview, SDxCentral, Edge Industry Review: coverage repeating the
  above; SDxCentral for Vodafone's statement.
- ServNet UK (a reseller's copy of Dell's technical guide, labelled as
  such wherever used): processor part numbers and launch availability,
  u-blox GNSS, Microchip timing module with OCXO (not at launch), fans not
  hot-swappable, reversed airflow, heater figures, two sleds per chassis,
  M.2 placement, iDRAC version ambiguity.
- The Mobile Network: vRAN Boost integrated since the previous Xeon
  generation; up to 72 cores.

Dell's own claims, labelled as such: "first single-server solution"; "more
than double the processing power"; the temperature and NEBS ratings.

Illustrative (said so in the copy): the three sectors, six radios per
sector, 16 cores per sector and 6 shared cores (so the 20-port, 54-core
demand); every wattage, fan duty and timing; the 32-core figure for the
unnamed previous sled (12 ports is half of 24 by Dell's "double the ports";
32 is this twin's number, consistent with "more than double the cores").

Not published, and said so: sectors or cells per sled; what silicon drives
the eight embedded ports; a bring-up sequence.

The twin's own reading, labelled as such: the bring-up order (lock before
fronthaul before layer 1 before carriers) as common DU practice; SyncE
before PTP; the DU distributing time to the radios over fronthaul.

General background not taken from a source opened for this twin, labelled
as such: that vRAN Boost offloads forward error correction and that earlier
servers used a PCIe accelerator card for it; the roughly 1.5 microsecond
TDD timing budget.

Leads found but not opened or not readable (unverified, not in `sources`):

- https://www.businesswire.com/news/home/20250930988596/en/ (HTTP 403; the
  same release was read on dell.com)
- https://www.intel.com/content/dam/www/central-libraries/us/en/documents/2025-02/vran-xeon6-soc-p-cores-solution-brief-final.pdf
  (binary PDF, could not be read)
- https://intel.com/content/www/us/en/newsroom/news/intel-xeon-6-soc-enables-single-server-footprint.html
  (redirects to a 404)
- https://community.intel.com/t5/Blogs/Tech-Innovation/Edge-5G/Intel-Xeon-6-SoC-Enables-Consolidation-of-Multi-server-Open-vRAN/post/1642363
  (redirects away)
- https://catalog.redhat.com/hardware/system/detail/292227 and
  https://symphony.rakuten.com/partners/mwc26/dell (seen in search results
  only)
- Intel's "2.4x RAN capacity" and "70% performance per watt" figures were
  seen only in search summaries and a secondary article, without a
  baseline, and are not used.

Cross-references: `PhysicsXR/` (the XR8000 chassis's power and cooling in
hostile weather, including the cold start this trace leaves out),
`DellTelecomBlocks/initial_spec.md` (the unbuilt telecom-infrastructure
twin this sled would sit under), `DellPowerEdgeR770/` (the template; its
longest stage is memory training, and its subject, the management card
verifying firmware before host power, is the step this trace does not
redraw), `DellIDRAC/` (the controller that wakes first), `PhysicsLifecycle/`
(Telecom Blocks on a daily tick).

## Photos

None. Wikimedia Commons was searched on 2026-11-27 by product name, by product family and through its Dell hardware categories. It holds no openly licensed photograph of this product, so the tour keeps the schematic and shows no look-alike (the rule is in [`docs/IMAGE_PIPELINE.md`](../docs/IMAGE_PIPELINE.md)).

## Port cages, the lock ring and sector badges (DCI-311)

The bring-up page's map draws every SFP28 cage as its own cell, a lock ring
beside the timing block and one badge per sector. Nothing in the trace
changed: `GET /api/cages` (`backend/app/cages.py`, pure) serves each cage's
job and the transport links per step, and `frontend/src/cageGlyphs.ts` (pure,
`npm test`) turns a trace step into cells, ring and badges.

- **Counts are the engine's**: 18 fronthaul (6 a sector), 2 transport, 4 spare,
  24 in all, checked against `fronthaul_ports_needed(SITE)` and
  `site_arithmetic()`. **Positions are a drawing choice**: fronthaul fills the
  OCP cards first, then the embedded block; the twin has no per-port map and
  Dell publishes none for this build. The page says so.
- The ring closes in two halves: SyncE at step 4, PTP at step 5. Steps 4 and 5
  light the same regions and now look different.
- A badge reads "on air" only with the ring closed. In the timing-loss
  scenarios the sectors stay on air with the ring open because the oscillator
  holds the time, so the ring is drawn dashed in the hold colour and the badge
  reads "on air, clock held". A sector on air with the ring open and no
  holdover, or counted in `unsyncedSectors`, is drawn red; no served trace
  produces one.
- Transport cages are lit while `frequencyLocked` is true (both links carrying
  SyncE), so they go hollow in the SyncE-lost steps.
- The tour's map is unchanged: `SledView` draws none of this without its
  `cells` prop.
