# DellPowerEdgeC6600 — four-sleds-in-2U digital twin

Same architecture as the other twins in this repo, applied to the **Dell
PowerEdge C6600**: a 2U enclosure that holds four independent server sleds,
either single-socket AMD **C6615** (EPYC 8004, six DDR5 DIMMs) or
dual-socket Intel **C6620** (4th/5th generation Xeon Scalable, sixteen DDR5
DIMMs). Dell's guide restricts a chassis to one sled type.

The one idea: **four servers share power and cooling and nothing else.** The
enclosure contributes two hot-swap power supplies, four fans (not hot
swappable), the
midplanes and power distribution board, and a chassis management board.
Processor, memory, boot drives, the front drive bays (cabled per sled),
network ports and the iDRAC9 management controller all belong to one sled.
StorageReview's C6615 review says it in a line: "Other than cooling and
power, the nodes do not share any other resources." There is no chassis
console to log into.

It is the deliberate counterpoint to `PhysicsMX7000/` (nothing in the
chassis belongs to a sled) and to `DellVxRail/` (four nodes boot in lockstep
and pool their drives). `DellIDRAC/` follows one of the four controllers.

```
backend/   app/{models,anatomy,engine,scenarios,catalog,usecases,leveling,tour,main}.py + tests/
frontend/  src/{api,types,level}.ts, App.tsx, components/{ChassisView,AnatomyPage,
           CatalogPage,UseCasePage,PowerOnControls,PowerOnCounters,LevelControl}.tsx
           public/c6600-lanes.svg (self-made schematic, credited)
scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./scripts/start_all.sh` (backend :8056 background, frontend :5229
  foreground). Stop: `./scripts/stop_all.sh`.
- Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8056`. Trace endpoint is
  `GET /api/poweron` returning `PowerOnResponse`. Pages: `/` (trace),
  `#anatomy`, `#components`, `#usecases`, `#tour`, `#tour/<stepId>`, plus
  `#phase=<name>` / `#step=N` deep links.

Phases (chassis level): `off → standby → first → staggered → running →
fault → service → rejoin → steady`. The sleds do not move through these
together: every step carries `sledPhases`, one of `off · standby · post · os
· failed · removed` per sled, and the four differ on most steps.

The story: AC wakes the supplies, the fans and four iDRACs. The sleds power
on when their owners ask, on four separate clocks (the long stage). Four
workloads run. Sled 3 halts on a hardware fault, is pulled from the rear and
its slot blanked, and a replacement boots alone. Sleds 1, 2 and 4 never
change state or draw.

Hero counters on `PowerOnState`, both of which exist to be 0:

- `sharedBeyondPlant` — parts serving more than one sled that are not
  power, cooling or their boards. Counted from the anatomy by
  `engine.count_shared_beyond_plant`.
- `neighboursDisturbed` — bystander sleds whose draw moved on a step where
  only another sled changed state. Counted from the trace by
  `engine.count_disturbed`.

Also on each state: `sledPhases`, `sledWatts`, `plantWatts`, `powerWatts`,
`fanPercent`, `psusOnline`, `bmcsUp`, `sledsInOs`. Nothing numeric is typed
in: the engine authors four sled phases per step and derives the rest.

Key invariants (enforced in `backend/tests/`):

- **Both counters are zero on every step, and neither zero is vacuous** —
  each counting function is fed a doctored input (a datastore drawn across
  the lanes, a chassis console, a neighbour whose watts moved) and counts it.
- **The bystanders do not change** — from `running` to the end, sleds 1, 2
  and 4 stay in their OS at the same watts lighting the same regions; from
  the fault on, only sled 3 changes state.
- **A sled's draw depends only on its own phase**, and a sled lights only
  its own lane.
- **Never in lockstep** — in `first`, `staggered` and `rejoin` the four
  sleds are never all in one state; they reach POST at three or more
  different steps.
- **The staggered boot is the unique longest stage** — four servers are
  four boots.
- **Wall power = four sleds + plant, exactly**, and it fits inside one
  supply, so the pair is redundant.
- **The fans follow the hottest sled** — the one honest coupling. It costs
  plant watts and no compute, and when the hottest sled fails the fans slow.
- **Management is per sled** — a failed sled's iDRAC stays up and is the
  only sled-3 region lit; a pulled sled takes its controller with it
  (`bmcsUp` 3) and its drive bays go dark with no neighbour adopting them.
- **Geometry carries the lesson** (`test_anatomy.py`) — everything that is
  not plant sits inside exactly one lane; everything that crosses a lane
  boundary is a fan, a supply or the distribution boards, and crosses all
  four; the four lanes are identical; the chassis board is smaller than any
  iDRAC and in nobody's lane.

Tour: nine beats, 258 s, signature step `neighbours-never-notice`, pinned to
the trace step labeled "Sled 3 faults; three neighbours never notice".

## The shared fans (DCI-196)

The map carries the one thing a neighbour can move. A fan bar holds one tick
per sled (each sled's own `fan_percent_for`), the winning tick ringed, and the
fan watts the winner alone causes: 21 W of sled 3 when all four run. At the
fault step the fans fall from 75 to 63 %, so sleds 1, 2 and 4 get less air
with unchanged draw, and `neighboursDisturbed` stays 0 because it counts draw.
A second bar puts the wall draw against one supply: 1,034 W of 2,400 W at
peak. Taking the highest request is this twin's fan rule (Dell's guide does
not publish one), and the fan watts and the supply rating are illustrative.
The drawing helpers are `frontend/src/fanGlyphs.ts` (`npm test`).

## A shared part fails (TI-093)

`GET /api/poweron?scenario=shared-part-fails` (`GET /api/scenarios`, 404 for
an unknown id, `#scenario=shared-part-fails` in the UI, `&step=N` or
`&phase=<name>` after it). Phases: `running → supply-fault → supply-restored
→ board-fault → board-service → board-restored → standby → staggered →
steady`. A supply fails and is hot-swapped: the other carries 1,034 W of
2,400 W (illustrative) and no sled changes. The power distribution board
faults and is replaced with the system off: four sleds down, then four
staggered boots. Scenario steps add `failedRegions` and
`serversDownForOneRepair` (the most sleds out of an operating system during
the repair under way: 0 for the supply, 4 for the board); the default trace
carries neither and is unchanged. The rows are in `app/scenarios.py`.

- That a board fault cuts power to all four sleds is **this twin's
  assumption**: the manual says how to replace the board, not what its fault
  does. No failure rate is published, and none is given.
- No repair duration is modelled; the scenario's clock is order only and the
  UI says so.
- No fan is swapped with sleds running, and the chassis management board is
  not failed: nothing read says what its fault does.

## Honesty notes

- The map is a logical map, not a floorplan. In the real box the sleds sit
  two high on either side of the power supplies at the rear.
- Fans: Dell's C6600 and C6615 Technical Guide (Rev. A02, read on
  2026-12-12 from a reseller-hosted copy) says "Fan modules are not hot
  swappable". The twin called them hot-swap until then. The C6620 guide could
  not be re-read.
- Power supply hot swap and the power-off board procedure are from Dell's
  Installation and Service Manual, read on the ManualsLib mirror.
- Watts, fan speeds and timings are illustrative. PSU ratings, the fan
  count, the board list, the mixed-sled restriction and the blanking
  requirement are from Dell's C6620 technical guide; the "nothing else
  shared", "no dedicated chassis management" and "drives cabled per node"
  statements are StorageReview's.
- Not published, and stated as the twin's reading: what the chassis
  management board does in detail, and how the enclosure arbitrates the four
  sleds' cooling requests (the twin takes the hottest sled's).
- Hot removal of a sled is described by resellers ("hot-swappable sleds");
  this build did not confirm it in a Dell manual (the sled removal page read
  on 2026-12-12 does not say either way).
- The use cases are representative, not named customers.

Sources are carried in the anatomy's `sources` field.

## Photos

None. Wikimedia Commons was searched on 2026-11-27 by product name, by product family and through its Dell hardware categories. It holds no openly licensed photograph of this product, so the tour keeps the schematic and shows no look-alike (the rule is in [`docs/IMAGE_PIPELINE.md`](../docs/IMAGE_PIPELINE.md)).
