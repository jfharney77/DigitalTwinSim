# DellOpenManageEnterprise — fleet-baseline digital twin

Same architecture as the other twins in this repo, applied to **Dell
OpenManage Enterprise** (OME; version 4.8, first released September 2026):
the one-to-many systems-management console for PowerEdge servers. It is
software, a virtual appliance, and it reaches every server through that
server's iDRAC (the integrated Dell Remote Access Controller, the management
processor on the motherboard).

The one idea: **the fleet is managed against a declared baseline, not one
server at a time.** A firmware baseline binds a catalog of versions to a set
of devices or groups. The console compares its inventory of every server
with it, reports drift per component, and closes the drift by staging
updates that apply at a reboot the operator schedules. The trace is one
baseline's life across six servers in three groups.

Hero counters:

- `unplannedReboots` exists to be 0. The model refuses any other value, and
  the engine counts it from the device table (a host down on a step with no
  window open). Staging is what makes it true.
- `devicesOutOfBaseline` is the console's stored inventory compared with the
  baseline, recomputed on every step. It falls to 0 only at the fresh
  inventory, one step after the servers themselves are fixed.
  `devicesActuallyDrifted` beside it is the twin's own view of the installed
  firmware; the gap between the two is the "verify after, do not assume"
  lesson.

Neighbours: `DellIDRAC/` is one management controller from the inside (its
`firmware-update-rollback` scenario is one server's view of this).
`DellCloudIQ/` watches an estate and changes nothing; this console changes
things. `DellNativeEdge/` does zero-touch onboarding outside the data
centre. `DellAutomationStudio/initial_spec.md` describes workflow automation
that could drive a cycle like this one.

```
backend/   app/{models,anatomy,engine,catalog,usecases,leveling,tour,main}.py + tests/
frontend/  src/{api,types,level}.ts, App.tsx, components/{FleetView,FleetTable,AnatomyPage,
           CatalogPage,UseCasePage,BaselineControls,BaselineCounters,LevelControl}.tsx
scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./scripts/start_all.sh` (backend :8072 background, frontend :5245
  foreground). Stop: `./scripts/stop_all.sh`.
- Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8072` (`API_TARGET` overrides).
  Trace endpoint is `GET /api/baseline` returning `BaselineResponse` (the
  trace plus the `baseline` it is measured against). Pages: `/` (trace),
  `#anatomy`, `#components`, `#usecases`, `#tour`, with `#phase=<name>` /
  `#step=N` deep links and `#tour/<stepId>`.

## What a canary can catch

A panel on the first page (`app/canary.py`, `GET` and `POST /api/canary`)
prices the canary group in the urgent-fix use case. Detection is the chance
the canary holds an affected server (hypergeometric) times the chance the
fault shows within the soak (`1 - exp(-soak/mean)`). With 48 servers and 3
affected, a canary of 2 holds one 12% of the time, 4 gives 23%, 8 gives 43%
and 14 gives 65%. If the fault follows a hardware variant, one server of each
variant is certain to include it.

- **The reader's inputs:** fleet size, affected count, mean time to show, soak
  and variant count. Dell publishes none of the defect figures.
- **Assumptions, stated on the page:** affected servers are placed at random;
  affected servers inside the canary show together (the independent-onset
  figure is shown beside it); the value of rehearsing the procedure is not
  counted.
- **Sourced:** Dell KB 000412381, read 2026-12-12, as the example of a fault
  that shows at once.

## The trace

Phase order, never regressing. Every phase is one step except `window`,
which rolls in two waves (11 steps):

`unmanaged → discover → inventory → catalog → baseline → check → stage →
window → reinventory → compliant`

Each `BaselineState` carries the whole fleet as `devices`. Each device holds,
per component (BIOS, iDRAC, network adapter, RAID controller), the version
**installed**, the version the console last **inventoried**, and a version
**staged** in the iDRAC job queue. Every counter is derived from that table.

Invariants, all in `backend/tests/test_engine.py`:

- **Every counter is recomputed.** `devicesOutOfBaseline`,
  `componentsOutOfBaseline`, per-device `drift`, `devicesActuallyDrifted`,
  `inventoryCurrent`, `updatesStaged`, `serversServing` and `plannedReboots`
  are recomputed by the tests from the device table on every step.
- **No server reboots outside the window.** A host is `rebooting` only on
  steps where `windowOpen` is true; `unplannedReboots == 0` throughout and
  `BaselineState` rejects 1.
- **Nothing is written before the compliance report exists.**
  `packagesWritten == 0`, nothing staged and every installed version
  unchanged up to and including `check`. The packages sent equal the
  components the report listed.
- **The report touches no server.** At `check` no iDRAC or host region is
  lit; it is computed from stored inventory.
- **Staged is not applied.** At `stage`, reboot-bound components keep their
  installed version and carry the baseline version as `staged`; all six hosts
  serve. The one iDRAC firmware update applies in place: the controller
  restarts, the host does not.
- **The window applies exactly what was staged**, and a host that did not
  restart applies nothing that needs a restart.
- **Compliant servers are never touched**: no package, no reboot, not lit
  during `stage` or `window`.
- **No group is ever entirely down**; each server reboots at most once.
- **Job success is not compliance.** After the last reboot
  `devicesActuallyDrifted == 0` while `devicesOutOfBaseline == 4`,
  `inventoryCurrent` is false and the report is `stale`. The counter reaches 0
  at `reinventory` and no earlier. `reportStatus == "compliant"` appears once,
  on the last step, and only with a current inventory.
- **The console is not in the data path.** At step 0 the servers serve with
  no console region lit; every workload region is lit on every step; a host
  region lights only while it reboots, and its iDRAC is lit with it.
- **The window is the unique longest stage**, and its dwell is computed from
  the server-minutes of downtime in the step (the first wave, 52
  server-minutes, holds the maximum; both window steps outrank every other
  step).

## The map

`anatomy.py`, stylized 100×66. Top to bottom: two catalogs, the console
band, its five services, six iDRACs each directly above its host, three
group labels, three workloads. Pinned in `backend/tests/test_anatomy.py`:

- exactly one region spans every group, and it is the console;
- every host has its own iDRAC in the same column, between it and the
  console, with nothing drawn between the two;
- every management block lies above every iDRAC, and every workload below
  every host: the data path is on the far side from the console;
- inventory, baseline, report and jobs read left to right in the order the
  work happens (the report is strictly left of the job engine);
- the two catalogs are drawn identically; servers and groups are uniform;
- the fleet covers more of the map than the console and its services.

`FleetView.tsx` derives the catalog feeds, the management bus with a drop to
each iDRAC, and the dashed data path from region kinds and positions. Hosts
down for a reboot are drawn dashed in amber and iDRACs holding queued
updates carry a dot; both come from the current trace step. `FleetTable.tsx`
shows the device table the counters are computed from. No images ship.

## Tour

`backend/app/tour.py`, nine beats, levels 1/3/5. Signature step:
`drift-closed-at-the-window`, pinned by label to the second window step
(installed firmware matches the baseline, four planned reboots, zero
unplanned, console's count still 4). The next beat, `verify-do-not-assume`,
is pinned to the fresh inventory.

## Sources and honesty

Web research for this twin was done by a research subagent on 2026-11-06;
every URL in the anatomy `sources` was opened and read by it through a
text-extracting fetch tool. Option labels quoted in the copy are as that
tool returned them.

**Sourced (Dell's OpenManage Enterprise 4.8 User's Guide and knowledge
base):** the workflow and menu path (Configuration > Firmware/Driver
Compliance); the catalog sources (Dell Enterprise Catalog, Infrastructure
Update Catalog, Network Path over NFS/CIFS/HTTP/HTTPS built with Dell
Repository Manager); baseline targets (devices or groups); the compliance
statuses and the Reboot Required values Yes / If Needed / No; Make Compliant
with Reboot server immediately or Stage for next server reboot; Reset iDRAC
and Clear job queue; that staged updates need a later inventory and Check
Compliance; that the console does not poll for firmware changes between
inventory tasks (KB 000510650); that it reboots the target even if the job
fails in iDRAC; group types; configuration compliance; version 4.8 and its
September 2026 date; 8,000 managed / 25,000 monitored devices; the licence
split; Dell Repository Manager 3.5.0; that iDRAC firmware is Dell's example
of an update needing no host reboot (KB 000134013).

**Known issues cited, both opened:** KB 000412381 (online catalog 26.01.05,
January 2026, carried a Dell Connectivity Client component that restarted
servers although marked as needing no reboot; removed in 26.01.07, supported
from OME 4.6.0) and KB 000270340 (OME 4.3.0/4.3.1 ignored the Reboot
Required filter; fixed in 4.3.2). The assignment described the first as
concerning "a particular iDRAC component"; the KB names the Dell
Connectivity Client, and the copy follows the KB.

**Dell's claims, labelled as Dell's:** "up to 97% faster security
operations" and "up to 3x faster detection of misconfigurations" from the
product page. Their basis was not examined.

**Illustrative (the twin's own):** the six servers, their groups and
workloads; every version string; which servers drift on which components;
all minutes (8 + 9 per update for a reboot, the elapsed clock); the dwell
formula.

**The twin's reading, not documented vendor behaviour:**

- BIOS, network adapter and RAID controller firmware are treated as needing
  a host reboot and iDRAC firmware as not. Dell's pages give the requirement
  per component in the report and name only iDRAC firmware as the no-reboot
  example.
- That iDRAC firmware selected in a job using Stage for next server reboot
  applies at once. Dell says a "No" component is applied immediately; the
  pages used do not spell out the combination.
- The two-wave rolling reboot, one server of each pair at a time, is good
  practice shown by hand. The pages used describe no rolling-update feature
  in the core console.
- `devicesOutOfBaseline` is shown from the moment a baseline and an
  inventory both exist, one step before the console presents it as a report.
  Whether creating a baseline runs a compliance check automatically is not
  stated in the topic used.
- That compliance is computed from stored inventory is strongly implied by
  Dell's pages (stale reports after external updates, the staged-update
  instructions) and not stated in one sentence.

**Not stated on the pages used, and not invented here:** a default inventory
schedule in the 4.8 pages (the 3.8 guide gives one, see the staleness section); appliance sizing; whether the Update Manager plugin needs a
licence; an explicit statement that firmware baselines and updates need no
licence (they were not described as licensed).

**Leads seen in search and not opened (unverified, not cited in the app):**
the OME 4.7 and 4.4 support-matrix KBs (000423997, 000276436); KB 000507286
(legacy Services plugin decommissioning); KB 000183461 (creating groups); KB
000234480 (iDRAC9 update job not starting); KB 000206353 (clearing the iDRAC
job queue); the OME 4.6 and 4.7 User's Guides and 4.6 release notes; the
OpenManage Portfolio Software Licensing Guide; Dell community threads on
4.6.0.59 and on reboots after updates; the iDRAC9/iDRAC10 User's Guides.

## Photos

None. The subject is software or a service, and Wikimedia Commons, searched by product name on 2026-11-27, holds no openly licensed image of it. A photograph of some other hardware would not show the product, so the tour keeps the schematic (the rule is in [`docs/IMAGE_PIPELINE.md`](../docs/IMAGE_PIPELINE.md)).

## The maintenance-window planner (DCI-150)

`POST /api/plan` (pure module `backend/app/windows.py`, panel
`frontend/src/components/PlanPanel.tsx` under the fleet table) answers "how
many windows does this baseline take?". The trace is untouched; the planner
reads the engine's own fleet and its illustrative reboot cost (8 + 9 minutes
per update).

- **Lock-step waves cost the sum of maxima; groups on their own clocks cost the
  maximum of sums.** On today's six servers both give 52 minutes. On a two-group
  toy with reboots (35, 17, 17) and (17, 35, 35) they give 105 and 87.
- **Capacity decides how many go down.** A group of `n` at utilization `u` whose
  survivors may run at most `c` may lose `n − ⌈n·u/c⌉`. `c = 0.9` is an
  estimate. Sixteen at 60 % may lose 5, at 80 % 1; a pair at 50 % none, and the
  group is shown as blocked ("cannot be patched without moving load"), never
  scheduled.
- **Within a group it is identical-machine scheduling.** Longest reboot first
  (LPT) is within `4/3 − 1/(3k)` of the optimum (tested against brute force);
  the lower bound `max(⌈Σt/k⌉, max t)` is reported beside it. Reboots are packed
  whole into windows (first-fit decreasing), so none crosses a window's end.
- **Seeded 48-server fleet** (xorshift32, seed 150; three groups of 16, one to
  three updates each): lock-step 470 minutes; on their own clocks k = 1: 398
  (bound 398, 4 windows of 120), k = 2: 199 (199, 2), k = 3: 138 (133, 2),
  k = 4: 104 (100, 1). The spec's scratch numbers (515, 407, 208, 147, 104)
  came from a different generator; the shape is the same.
- **What OME offers.** Dell KB 000144728 and the `ome_firmware` Ansible module
  (both read 2026-12-10) list Update Now, Schedule Later and Stage for next
  server reboot, and `schedule`/`reboot_type`; neither describes a per-group
  concurrency limit, so the planner's rule is this twin's reading, labelled as
  such. Groups are independent here; an order between groups is not modelled.

## Staleness between inventories (DCI-214)

`GET` and `POST /api/staleness` (`backend/app/staleness.py`, pure; panel
`frontend/src/components/StalenessPanel.tsx` under the planner). With one
out-of-band change per server every 90 days and 500 servers, the number shown
compliant while drifted is 0.69 at a 6 h interval, 2.77 at 24 h, 8.24 at 72 h,
18.95 weekly and 74.8 at 720 h. The best interval is
`T* = sqrt(2c / (w lambda))`: 170, 76 and 38 h at w = 0.01, 0.05, 0.2 with
c = 4 minutes. It goes as `lambda^-1/2`, and uses the small-`lambda T` form.

The chance the whole view is right depends on the schedule. Inventoried all at
once (one fleet task, like the default one), it is
`(1 - e^(-n lambda T)) / (n lambda T)`: 17.9% daily. Spread over the interval
it is `(1 - f)^n`: 6.2% daily. A seeded simulation (seed 214) checks both.

Sources, opened 2026-12-12: the 3.8 User's Guide (Default Inventory Task,
every day at 05:00) and the 4.5 User's Guide (alert policy actions; none takes
an inventory, so there is no alert-triggered row). Whether a remote script
action could call the API to start one was not checked. **All rates and costs
are estimates.**
