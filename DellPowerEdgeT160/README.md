# DellPowerEdgeT160: a small tower with one of everything

Same architecture as the other twins in this repo, applied to the **Dell
PowerEdge T160**: a single-socket 3U tower server for small businesses and
near-edge sites. It takes one Intel Xeon E-2400, Xeon 6300 or Pentium
processor, four DDR5 ECC UDIMM sockets, up to three 3.5-inch cabled drives
(plus two 2.5-inch cabled or direct-attach NVMe drives as an option), two
PCIe Gen4 slots, one standard fan with an optional High Performance PCIe fan,
iDRAC9, and **one AC cabled power supply**: 300 W Bronze or 500 W Platinum.
The guide this twin is built on is Dell's T160 Technical Guide, Rev. A03,
December 2024 (spec DCI-011).

The one idea: **a server with one of everything has no spare, so its ledger
is hours of downtime, not watts.** The trace follows one build through a
year at a branch office: delivered, plugged in, powered on, idle, working,
shut in a hot closet for an afternoon, stopped for a day by a failed supply,
repaired, then carried through a failed drive by a software mirror. Four
ledgers run on every step:

1. `exposedSinglePoints` (the hero counter) with the list `exposed`: the
   parts whose single failure stops the server, computed from the build and
   the health of its drives. The supply and the processor are always on it,
   so it never reads less than two.
2. `downtimeHours` = `unplannedDowntimeHours` + `plannedDowntimeHours`.
3. `wallWatts`, `conversionLossWatts` and `kwhPerYear`: the DC load
   (`standbyWatts` + `hostWatts` + `peripheralWatts` = `dcWatts`) divided by
   the supply's efficiency at that share of its rating, on Dell's targets.
4. `ambientHeadroomC`: the ordered ASHRAE class limit minus the air the
   server breathes; `inSpec` is false when it goes negative.

`run(build)` produces the same year for any build, and the page's tables run
it on six builds (mirrored pair, one drive with no RAID, a spare supply on
the shelf, an A4 build for the closet, everything Dell lets you double, and
a second T160 standing by), on both supplies, and on all three ambient
classes at the same closet temperature.

```
backend/   app/{models,anatomy,engine,powercut,losscurve,odds,catalog,usecases,leveling,tour,viz,main}.py + tests/
frontend/  src/{api,types,level}.ts, App.tsx, components/{TowerView,AnatomyPage,
           CatalogPage,UseCasePage,DayControls,YearCounters,LevelControl}.tsx
scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `scripts/dev.sh DellPowerEdgeT160` (backend :8115, frontend :5288),
  or `./scripts/start_all.sh`; stop with `./scripts/stop_all.sh`.
- Backend tests: `python3 -m pytest -q -p no:cacheprovider DellPowerEdgeT160`
  from the repo root.
- Frontend: `cd frontend && npm run build`.
- Trace endpoint: `GET /api/office` returns the trace plus `builds`,
  `supplies`, `ambient`, `constants` and `viz`. Pages: `/` (the year),
  `#anatomy`, `#components`, `#usecases`, `#tour`, `#tour/<stepId>`, plus
  `#phase=<name>` / `#step=N` deep links.

Phases (fourteen steps, one per phase): `delivered → standby → poweron →
post → idle → workday → closet → psufail → waiting → repaired → drivefail →
driveswap → rebuild → yearend`.

## Invariants (enforced in `backend/tests/`)

- **The floor is two.** `exposedSinglePoints >= 2` on every step of every
  build, and it equals the length of `exposed_points()` for that build and
  that step's drive health. With one drive and no RAID it reads three; a
  degraded mirror raises it to three until the rebuild finishes.
- **The supply fault stops every build.** On `psufail` the server is down in
  all six builds; only the wall socket is lit, iDRAC9 included in the dark.
  The repair dial sets the outage: 24 h by next business day, 5 h on a
  four-hour contract, 1 h with a spare supply on the shelf.
- **A drive fault is an outage only without the mirror.** With the S160
  mirror it adds zero unplanned hours and a planned half hour for the cabled
  swap; with one drive it is a wait, a swap and a restore.
- **Downtime never decreases** and is always unplanned plus planned.
- **Wall watts cover DC watts** on every step of every build; efficiency is
  Dell's table at 20, 50 and 100% load and a straight line between them, and
  below 20% the 20% figure is held and `efficiencyPublished` is false. The
  500 W supply at 12% load is checked by hand.
- **The closet**: the A2 build is 3 °C out of specification at 38 °C, the A3
  build in by 2 °C and the A4 build in by 7 °C. BOSS-N1 cannot be ordered in
  A3 or A4 (`build_problems` refuses it).
- **Geometry carries the lesson** (`test_anatomy.py`): one supply and one
  processor are drawn and nothing second to light; the only things outside
  the chassis are room air and one wall socket; every unbought option is
  drawn dark and never lit.
- The numeric trace is pinned by a digest, and every number the labels and
  prose quote is checked against the engine.

Tour: nine beats, 256 s, signature step `no-second-anything`, pinned to the
trace step labelled "The power supply fails: there is no second one, and the
server is down". The question sits on the closet beat before it.

## The rings and the downtime band (DCI-231)

`exposedRegions` is `exposed` as region ids, one per part, mapped in
`engine.exposed_region_ids`; the frontend never reads the names.
`failedRegions` is the part that fails on the step and is empty on every
other step. `TowerView` rings each exposed region in red, with the count at
the chassis' corner, and draws a band of hours below the map. The geometry is
in `frontend/src/exposedGlyphs.ts` (pure, `npm test`), checked against a
fixture that `backend/tests/test_exposed_regions.py` keeps equal to the
engine.

- The number of rings equals `exposedSinglePoints` on every step of every
  build and of the power cut.
- The trace fails drive 2, so the third ring is on drive 1, the mirror member
  still working, from the fault to the end of the rebuild. The failed drive
  has no ring, because it can no longer stop the server.
- A ring is solid only on the step where its part fails, so in the traced
  year that is the supply on `psufail`.
- The band is one cell an hour up to a 60 h year and one per two hours above
  that. A half hour is half a cell. Planned cells come first.
- The bars in the builds table share one scale, the longest of the six years
  (53.5 h for one drive with no RAID).

The parts with no spare follow Dell's one-supply, one-processor design. The
hours in the band are the illustrative repair times listed below.

## The power cut (TI-117)

`GET /api/office?scenario=power-cut` (`#scenario=power-cut` on the landing
page) fails the mains under the traced build. `backend/app/powercut.py` is
pure. Query parameters: `cut` (minutes, default 240), `ups` (usable Wh,
default 0, which is no UPS) and `restart` (`last` or `on`, the BIOS AC Power
Recovery setting). `GET /api/scenarios` lists the choices the page offers;
`frontend/static.json` prebakes them for the hosted build.

Phases: `working -> cut -> (onbattery -> cleanshutdown | dead) ->
powerreturns -> recovered`. The outcome is `rode-through`,
`shut-down-cleanly` or `stopped-hard`. Every build is also run through a
2 minute and a 4 hour cut, with one more row for the traced build behind a
100 Wh UPS. The hero counter does not change: it counts parts of the server,
and the page says the socket is outside the chassis.

- A UPS rides through a cut that ends before the shutdown has to start
  (runtime less shutdown time), not merely before the battery is empty.
- With AC Power Recovery at Last, a server that was shut down cleanly stays
  off when the mains returns until somebody starts it.
- **Read from Dell:** the host does not power on for at least 90 s after AC
  is applied (T160 manual, System Security). Last as the default is from
  Dell's iDRAC9 guide read for the R650xs; the T160 page lists no default, so
  it is marked as an assumption.
- **Assumed:** UPS efficiency and energy, shutdown and boot times, the wait
  for someone to press the button, and that the UPS drops its outlet after a
  shutdown. No UPS model or price is named. A battery ages and no runtime
  curve is modelled.
- **Unknown:** what S160 does to the mirror after a hard stop. No Dell
  document read describes it (the S160 guide PDF returned 403), so the array
  reads "mirror state unknown".

## Below 20% load: the fitted loss curve (DCI-369)

`GET /api/losscurve` puts a second answer beside the held 20% figure.
`twinkit/psuloss.py` fits L(P) = a + bP + cP² (fixed, proportional, I²R; no
coefficient negative) to Dell's three targets, and
`engine.efficiency(psu, watts, loss_model="fitted")` uses it below 20% load
only. `loss_model="hold"` is the default and is what the trace and every table
of `/api/office` use, so nothing there moved.

- 300 W Bronze: a = 8.61 W, b = 4.73%, c = 0.000478 /W, through all three
  targets. 500 W Platinum: the curve through all three has b = −0.0074, so b
  is held at zero and a = 8.78 W, c = 0.000212 /W by least squares; the gaps
  at 20 / 50 / 100% are +0.18, −0.09 and +0.01 point.
- 500 W at the 60 W idle: 86.3% and 69.5 W at the wall (held: 90%, 66.7 W).
  Standby, 6 W: about 15 W at the wall on either supply (held: about 7 W),
  likely too high because the curve has no burst mode.
- The year on whole watts: 737 and 698 kWh, so the larger supply saves 39 kWh
  (held: 737 and 678, 59 kWh). From unrounded watts: 738.4 and 695.6, 42.8 kWh
  (held: 61.9).
- The 300 W figures do not move: its idle is exactly 20% of its rating.
- Dell's targets are the 80 PLUS Bronze and Platinum minimums at 115 V
  (<https://www.clearesult.com/80plus/80plus-psu-ratings-explained>, read
  2026-12-18), so the curve is a fit to minimums. It is the twin's estimate
  and the page says so.

## The odds behind the scripted year (DCI-368)

`GET /api/odds` (`backend/app/odds.py`, pure) keeps the scripted year as the
story and puts the distribution beside it: a fault at any moment of the week,
estimated failure rates, expected hours, the chance of an outage over 24 hours
in one and five years for seven builds, and what the mirror is exposed to.
[`spec_odds.md`](spec_odds.md) has the derivation, the results and the
differences from the catalog spec; `tools/t160_odds_tables.py` recomputes
every figure without the backend.

- The wait is integrated over the week exactly, in fractions: a
  next-business-day part takes 344/7 = 49.14 h on average, 13 faults in 14
  wait longer than the trace's 23 h, and the longest wait is 92 h.
- Expected outage is under two hours a year for every build. The builds are
  ranked by the five-year chance of an outage over 24 h: none on four-hour
  service, 2.0% with a second server, 4.0% with a spare supply, 7.5% as
  traced, 14.2% with one drive.
- The system board is a single point in the odds. The trace's counter and the
  map still leave it out.
- Every rate, repair time and calendar rule is an estimate. The one figure
  read from a source, Backblaze's 1.41% drive failure rate
  (<https://www.backblaze.com/cloud-storage/resources/hard-drive-test-data>,
  read 2026-12-18), is shown beside the 1.5% estimate and not used.
- Left out: public holidays, wear-out, overlapping faults (bounded on the
  page) and a standby server that is itself broken.

## What is sourced, what is illustrative, what is unpublished

**Sourced** from Dell's PowerEdge T160 Technical Guide, Rev. A03 (read as a
PDF from a third-party mirror, because Dell's own copy returned 403 to this
project's reader), and from the Installation and Service Manual pages on
dell.com (read through summaries): one AC cabled supply and no redundant
option (Table 15); 300 W Bronze and 500 W Platinum ratings, heat and
currents; the efficiency targets at 20/50/100% load at 115 V (Table 27);
ASHRAE A2 10-35 °C, A3 5-40 °C, A4 5-45 °C, and the A3/A4 restrictions (no
BOSS-N1, no card above 25 W); the thermal matrix and its note that a BOSS, a
PCIe card or a 2.5-inch drive needs the HPR PCIe fan; dimensions; the
processors; memory (modules rated 5,600 MT/s, run at 4,400 MT/s with one per
channel); drive bays and controllers; the acoustics table (4.0 B idle and
operating for the economy build); the replacement procedures for the cabled
supply and drives, which begin with a shutdown; four-hour and
next-business-day ProSupport response levels.

**Documents that disagree:** the manual's memory page says "up to 6400
MT/s"; the guide says 4,400 with one module per channel. The twin shows both.

**Illustrative**, and marked `estimated` in `CONSTANTS`: every DC wattage;
every repair, swap, rebuild and restore time; the 23-hour wait (Dell names the
service level, the hours are the twin's); the 38 °C closet; the 2,080
working hours in the year; the days on which things fail.

**Unpublished, and said so:** supply efficiency below 20% load (Dell's 10%
column is blank). The engine holds the 20% figure, which flatters the
supply, so every kWh at idle on the 500 W unit is a best case. What happens
above the ambient limit: the twin marks the step out of specification and
claims no failure. That iDRAC9 goes dark with the supply is the twin's
reasoning from the design (it runs on the same supply's standby output), not
a sentence in Dell's guide.

Cross-references: `DellPowerEdgeT560/` (the two-socket tower whose 1+1
supplies ride through the same fault), `DellIDRAC/` (the management
controller that goes dark here), `DellNativeEdge/` (sites with nobody on
site), `DellPERC13/` (the cached controller this server's default build does
without).

## Sources

- Dell, PowerEdge T160 Technical Guide, Rev. A03 (mirror):
  https://edshop.edsystem.cz/fileshare/products/datasheet/del/poweredge-t160-technical-guide%28818610%29.pdf
- Dell, the same guide on delltechnologies.com (not opened, 403):
  https://www.delltechnologies.com/asset/en-us/products/servers/technical-support/poweredge-t160-technical-guide.pdf
- Dell, T160 Installation and Service Manual pages and the shop page, listed
  in `backend/app/anatomy.py` and `sources.json`.

## Photos

None. The map is a self-made schematic.
