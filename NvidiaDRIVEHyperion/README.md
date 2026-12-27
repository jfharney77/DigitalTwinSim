# NVIDIA DRIVE Hyperion — digital twin

A narrative twin of **NVIDIA DRIVE Hyperion**, the reference architecture
vehicle makers build automated vehicles to: two DRIVE AGX Thor in-vehicle
computers, a qualified sensor suite and DriveOS. Same pattern as the other
twins in this repo: a pure FastAPI engine that emits a whole trace as data,
and a React/Vite frontend that plays it on its own clock.

```
NvidiaDRIVEHyperion/backend/   app/{models,anatomy,engine,catalog,usecases,leveling,tour,main}.py + tests/
NvidiaDRIVEHyperion/frontend/  src/{api,types,level}.ts, App.tsx, components/{VehicleView,AnatomyPage,CatalogPage,UseCasePage,DriveControls,DriveCounters,LevelControl}.tsx
NvidiaDRIVEHyperion/scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./NvidiaDRIVEHyperion/scripts/start_all.sh` (backend :8097, frontend :5270). Stop: `./NvidiaDRIVEHyperion/scripts/stop_all.sh`.
- Backend tests: `cd NvidiaDRIVEHyperion/backend && . .venv/bin/activate && python -m pytest -q`
- Frontend build: `cd NvidiaDRIVEHyperion/frontend && npm run build`
- Trace endpoint: `GET /api/drive` returning `DriveResponse` (trace, leveled intro, and three counterfactual ledger results). Pages: `/`, `#anatomy`, `#components`, `#usecases`, `#tour`.

## The one idea

**A fault at speed, and no gap.** A vehicle with no driver cannot reboot its
computer on the motorway, so the fallback has to be on board and already
running. The twin draws Hyperion's two computers as two identical control
channels and follows one drive in which the channel holding authority faults
at 90 km/h. The other channel was verified before departure and has computed
the same drive in parallel ever since. It takes authority after a short
command hold and brings the vehicle to a stop.

Engineers call this property fail-operational. NVIDIA's product page says
"redundant compute, sensors, and functional safety mechanisms"; an NVIDIA
blog post of September 10, 2026 uses the word itself ("Its redundant compute
and sensing design supports fail-operational driving if a sensor or compute
component fails."). NVIDIA renamed DRIVE Hyperion to NVIDIA Hyperion in
September 2026; the directory and titles keep the older name.

The idea is carried three ways:

1. **Hero counter** `secondsWithoutASafeController`, which exists to be 0,
   counted from the authority ledger by `engine.unsafe_ms`. The same
   function run on a cold-standby design returns 20 s and on a
   single-computer design 47.12 s. A second counter,
   `singlePointsOfFailure`, exists to be 0 and is counted from the map by
   removing each region in turn.
2. **Geometry**: two identical lanes, sensor strips that reach both, and
   nothing between the computers and the vehicle that both channels pass
   through (no arbiter).
3. **Signature tour step** `fault-without-a-gap`, pinned to the `fault`
   trace step.

Two numbers are deliberately not zero and are shown beside the hero
counters: `handoverGapMs` (120 ms during which the actuators hold the last
valid command; 3.0 m at 90 km/h) and `shadowMs` (660.12 s of standby compute
nobody used, the standing price of the design).

## Trace

Phase order: `parked → selftest → ready → engage → cruise → fault → handover → mrm → stopped`
(nine steps). Each step is a stretch of time; `elapsedMs` is the clock at
its end.

## Invariants (`backend/tests/`)

Engine (`test_engine.py`):

- Shared trace invariants, determinism and engine purity (`twinkit.testing`, with a full `TraceProfile`).
- `secondsWithoutASafeController` is 0 on every step and equals the ledger function's result.
- The fault is really there: at the fault step channel A is `faulted`, `thor-a` is in `failedRegions` and not lit, A's software and command path are dark, A's ledger column stops, `safeControllers` falls 2 → 1, and the vehicle is still automated at 90 km/h.
- The counter would count: cold standby 20,000 ms, single computer 47,120 ms, and a doctored script in which the standby is mid-boot or also faulted.
- The authority ledger closes with no tolerance: `authorityMsA + authorityMsB + authorityMsHeld + authorityMsNobody == elapsedMs` on every step (660,000 + 57,000 + 120 + 25,000 = 742,120 at the end), and each column grows only while its holder holds.
- Authority is only ever held by a channel in state `driving`; never two at once.
- Automation engages only with two safe controllers, and is not re-engaged on one.
- The handover gap is nonzero, equals the held column, is within the 200 ms budget, and is exactly 3.0 m (`gap_millimetres(90, 120) == 3000`).
- The standby's command path is dark, and B's column zero, until the handover.
- `shadowMs` at the handover equals every automated millisecond before it.
- The minimal-risk manoeuvre is the unique longest stage (`cycleCost` max). It is the honest cost: the spare buys a stop, not the rest of the trip. Speed never rises after the fault.
- Lit and failed regions are derived from the two channel states; a channel lights only its own lane; a command path is lit exactly while its channel holds authority; the cross-check is lit exactly while a standby is watching.

Anatomy (`test_anatomy.py`):

- Two computers, one per lane, drawn the same; the two lanes are identical in parts, sizes and positions.
- Everything a channel needs (feed, computer, software, command path) sits wholly inside its own lane.
- Every sensor group spans both lanes; the counts are NVIDIA's (14, 9, 1, 12) and are on the labels; the three long-range groups are three different kinds.
- No arbiter: nothing between the computers and the actuators crosses both lanes. The only regions both channels touch are the sensors and the vehicle.
- The cross-check is small, between the lanes, and in neither.
- `count_single_points_of_failure` is 0, and counts 1 when an arbiter or a shared feed is drawn, 4 when the second channel is deleted, and 1 when sensor diversity is stripped. Two simultaneous failures can stop the vehicle and the model says so.
- Regions carrying the twin's reading say in their descriptions that NVIDIA does not publish it.

Tour (`test_tour.py`): shared tour invariants; the signature step's cursor
is the `fault` trace step (compared by label and state); no beat lights a
region the trace has dark; scripts authored at levels 1, 3 and 5.

## When it goes wrong: `both-computers-fault`

`GET /api/drive?scenario=both-computers-fault` (UI:
`#scenario=both-computers-fault`, listed by `GET /api/scenarios`; an unknown
id is a 404) serves a second pure trace, `backend/app/doublefault.py`, built
with the engine's own ledger functions. The happy path is byte-identical,
pinned by digest in `tests/test_scenarios.py`.

The trace starts at the happy path's cruise. Channel A faults; 60 ms into the
command hold, before its commands are accepted, channel B faults too.

- **What fails:** no computer is left. `secondsWithoutASafeController`, zero
  on the happy path, reads 6.39 s by the same function. The car stops in its
  lane and does not pull over.
- **What still holds:** no step has authority `none`. The actuators hold the
  last valid command for exactly the 200 ms budget (5.0 m), then the
  vehicle's own brake controller stops the car at 4 m/s2 in 6.25 s and
  78.1 m. The authority ledger gains a fifth column, `authorityMsVehicle`,
  and still sums to the elapsed time. `singlePointsOfFailure` stays 0: this
  took two faults.
- **Illustrative throughout.** NVIDIA publishes the goal (a minimal-risk
  condition that depends on the failure) and nothing about a fault in both
  computers. The 60 ms, the 200 ms hold, the in-lane stop by the vehicle
  maker's brake controller, the deceleration and the distances are this
  twin's illustration, and the UI says so.

## When it goes wrong: `silent-wrong-answer`

`GET /api/drive?scenario=silent-wrong-answer[&rule=self-check|plausibility|third-voter]`
(UI: `#scenario=silent-wrong-answer&rule=...`), a third pure trace in
`backend/app/wrongoutput.py`. Channel A keeps sending well-formed wrong
steering commands with its heartbeat good. Two voters can see that they
disagree and cannot say which is wrong. `rule` omitted (or `none`) means no
arbitration; an unknown rule, or a rule on another scenario, is a 404.

| Rule | Decides at | Furthest from the path | Cannot catch |
|---|---|---|---|
| none | never; both dropped at 200 ms | 1,290 mm, out of the lane | never locates the fault |
| self-check | 80 ms | 20 mm | a fault that takes the monitor with it |
| third voter (a ghost, not a named part) | 150 ms | 57 mm | an error two of three share |
| plausibility (250 mm envelope) | 500 ms | 540 mm | errors inside the envelope |

- Drift while the wrong command is obeyed is a t^2 / 2 (2 m/s^2): it would use
  the 800 mm beside a 1.9 m car in a 3.5 m lane at 894 ms.
- The furthest point is more than the drift at the decision, because the car
  still carries sideways speed: a t^2 if a computer steers back at the same
  2 m/s^2, and much more for a brake controller that cannot see the road.
- Both hero counters stay 0: a good computer is aboard on every step.
- Every time, distance, width and acceleration is an estimate. NVIDIA's safety
  report mentions "checks supported by a diverse modular stack" and publishes
  no way of deciding between two computers. The twin compares designs; it does
  not claim Hyperion cannot do this. A constant wrong acceleration is the
  simplest error shape; a real fault may be intermittent.

## What the command hold costs (DCI-354)

`GET /api/holdcost` (pure, `backend/app/holdcost.py`; derivations in
`spec_hold_cost.md`) prices the trace's 120 ms hold in four manoeuvres. The
data-path page shows the table under the trace on the `fault` and `handover`
steps of the default drive (`#phase=fault`). The trace does not change: its
fault is on a straight road, which is the first row.

| Doing at the fault | The hold keeps | After 120 ms | After 200 ms (the budget) |
|---|---|---|---|
| Cruising straight | straight-ahead steering | 0 mm sideways | 0 mm |
| Entering a motorway bend (clothoid, A = 250 m) | straight-ahead steering while the road's curvature grows | 0.072 mm sideways | 0.333 mm |
| Middle of a lane change (3.5 m in 4 s) | that instant's steering while the plan's jerk peaks at 2.16 m/s^3 | 0.622 mm sideways | 2.879 mm |
| Car ahead starts to brake | the cruise request | 3.0 m of gap, 0.12 s of a 2 s headway (6%) | 5.0 m, 0.20 s (10%) |

- Sideways error is j t^3 / 6, with j the lateral jerk the plan wanted
  (v^3 / A^2 on a clothoid, (2 pi)^2 W / T^3 at a sine lane change's peak). It
  grows with the cube of the hold, so the worst steering case at the full
  budget is 0.36% of the 800 mm beside the car.
- Lost gap is v t for any braking the car can match: it grows with the hold
  itself, and it is the trace's own 3.0 m (`gap_millimetres(90, 120)`). The
  hold is paid for in headway, not in lane position.
- Tests (`tests/test_hold_cost.py`) check each formula against a calculation
  that does not use it: the clothoid walked by its definition, the lane
  change's planned path, and two cars stepped in time at 2, 4 and 8 m/s^2.
- **All of it is estimated.** The speed, the hold and the budget are the
  trace's illustrative figures. The clothoid parameter and the 2 s gap were
  not read from any source. The 4 s lane change is brisk on purpose: measured
  means are 4.3 s on a highway (Huang, Zhang and Peng, 2018,
  https://arxiv.org/abs/1808.00869) and 7.568 s for passenger cars moving left
  on German motorways (Li, Yang, Pan and Ma, 2022,
  https://arxiv.org/abs/2108.06640), both read as PDF text on December 18,
  2026. NVIDIA publishes no hold, no handover time and no arbitration. The
  hold is ideal: real steering drifts, brakes may ramp to a safe state, and a
  car that cannot match the lead's braking loses more than v t.

## Where research changed the brief

- **"Fail-operational" is NVIDIA's word after all (corrected November 2026).** The first build said no NVIDIA page used it. The verification pass found it in NVIDIA's September 10, 2026 blog post, and found "minimal-risk condition" and "fallback strategy" in the NVIDIA Autonomous Vehicles Safety Report. The copy now says so. "Minimal-risk manoeuvre" (the stop itself) is still the regulators' term; NVIDIA's is "minimal risk condition".
- **The handover mechanism is not published; the goal is.** NVIDIA's safety report says a level 3 or 4 system "must continue to operate safely and reach a minimal-risk condition", that redundant and diverse functionality lets the vehicle "continue to operate safely when a fault is detected or reconfigure itself to compensate for a fault", and that "the minimal risk conditions vary according to the type and extent of a given failure". It publishes no arbitration, no handover time, no sensor fan-out, no power topology, and does not say which condition follows the loss of one computer. The trace is therefore an explicitly labelled model (hot standby, cross-check, no arbiter, command hold, stop on the survivor). A stop is one documented outcome, not the only one, and the copy says that too.
- **A second honest counter was added.** A redundant design has a real gap in fresh commands while the fault is detected. Claiming zero for that would be false, so the hero counter is defined as time without a healthy, verified, computing channel aboard, and the command hold is counted separately and shown as 120 ms.
- **The honest cost is a stop.** NVIDIA's safety report ("If significant danger is detected, the system is designed to come to a safe stop"), the reported Ali Kani remark (Fierce Sensors, search excerpt only) and level 4 practice point to a safe stop, so the longest stage is the minimal-risk manoeuvre. NVIDIA does not rule out continued, degraded operation.
- **The certification claims are narrower than "ASIL D vehicle".** NVIDIA's statements cover its development process, DriveOS 6.0 and the Thor-X SoC ("assessed as ASIL D conformant"). In January 2025 the DriveOS statement was "pending certification release". NVIDIA's IGX Thor safety brief (PDF text read) splits the grade: development process ASIL D, Thor SoC random hardware integrity ASIL B; the safety report gives the same split for Orin. No document read gives a random-hardware grade for DRIVE AGX Thor by name. Vehicle-level certification is the vehicle maker's. The Halos AI Systems Inspection Lab is an inspection body, not a vehicle certifier, and was first accredited by ANAB by January 2025, not June 2026.
- **Sensor redundancy is diversity, not duplication.** The October 2025 release says one lidar; NVIDIA's September 10, 2026 blog post says three. The twin draws one and reports both. The fault analysis treats cameras, radars and lidar as three long-range kinds and ultrasonics as short range only.

## Sourced, illustrative, unpublished

**Sourced (NVIDIA's statements, labelled as NVIDIA's):**

- Two DRIVE AGX Thor computers on the Blackwell architecture, each more than 2,000 FP4 teraflops / 1,000 INT8 TOPS; 14 cameras, 9 radars, 1 lidar, 12 ultrasonics; "makes any vehicle L4-ready"; "safety-certified" DriveOS (October 28, 2025 release).
- "Redundant compute, sensors, and functional safety mechanisms meet all ISO 26262 ASIL-D requirements"; dual Thor SoCs (Hyperion product page).
- "Hyperion integrates DRIVE AGX compute and diverse sensors in a redundant safety architecture"; DriveOS 6.0 "certified ASIL D conformant"; Thor-X SoC "assessed as ASIL D conformant"; TÜV SÜD process certification; 22,000+ platform safety monitors; classical stack beside the AI stack (Halos page).
- ISO 21434 process certification by TÜV SÜD; TÜV Rheinland UNECE assessment of DRIVE AV; DriveOS 6.0 ASIL D "pending certification release"; Thor designed to run an end-to-end stack and a safety stack in parallel (January 6, 2025 release).
- Halos OS three-layer architecture; BYD, Geely, Isuzu, Nissan; Uber rollout from Los Angeles and the San Francisco Bay Area in the first half of 2027, "28 cities and four continents by 2028" (the release's summary says "28 markets"); "when and if available" caveat (March 16, 2026 release).
- "For L2/L2+, we must detect and mitigate failures (returning control to the driver), and for L3/L4 we must continue to operate safely and reach a minimal-risk condition"; "Every NVIDIA autonomous driving system includes a fallback strategy"; "The minimal risk conditions vary according to the type and extent of a given failure"; "TÜV SÜD certified the NVIDIA DriveOS 6.0 operating system to be conformant with ISO 26262 Automotive Safety Integrity Level (ASIL) D standards"; Thor at "1,000 INT8 TOPS/1,000 FP8 TFLOPS/500 FP16 TFLOPS" (NVIDIA Autonomous Vehicles Safety Report, June 2026 edition, PDF text).
- "Its redundant compute and sensing design supports fail-operational driving if a sensor or compute component fails"; Hyperion 10 with "three lidars" (NVIDIA blog, Ali Kani, September 10, 2026).
- "Thor SoC meets the applicable ISO 26262 requirements for random hardware integrity of ASIL B" (NVIDIA IGX Thor functional safety brief, PDF text).
- Uber target of 100,000 vehicles; Stellantis, Lucid, Mercedes-Benz; partner lists (October 2025 release).

**Shipping status (re-checked November 27, 2026):** NVIDIA calls Hyperion
"production-ready". The Hyperion iteration with DRIVE AGX Thor was to be
available in the first half of 2025 by NVIDIA's January 2025 release. The
first driverless service NVIDIA names on Hyperion is Uber's, in the first
half of 2027. NVIDIA's May 31, 2026 release adds an Uber and Autobrains
programme in Munich "later this year" and a Foxconn service in 2028; its
October 21, 2026 release describes European programmes as future. No level 4
vehicle on Hyperion was found in public driverless service. Press reports
(search excerpts) have Uber, Lucid and Nuro in driverless testing without
public riders in the Bay Area in late November 2026; whether that vehicle is
a Hyperion build was not established.

**Names:** NVIDIA's October 2025 release says "DRIVE AGX Hyperion 10". An
editor's note on NVIDIA's 2026 releases says "The name of NVIDIA DRIVE
Hyperion was changed to NVIDIA Hyperion in September 2026", and the current
product page says "NVIDIA Hyperion" with no version number. The twin keeps
DRIVE Hyperion in its directory and titles, states the rename, and names
Hyperion 10 where the sensor and computer counts come from.

**Illustrative (the twin's stand-in numbers):** every duration (20 s
self-test, 5 s ready, 60 s to speed, 10 min cruise, 2 s planning, 45 s
manoeuvre, 10 s secured), 90 km/h, the 120 ms command hold, the 200 ms
budget, and the roughly 560 m stopping distance.

**Unpublished, and the twin's own reading:** which Thor drives and what the
other does (modelled as a hot standby); whether the two run the same
software; how sensors are wired to the two computers (drawn as every group
reaching both); separate power feeds and separate command paths (drawn one
per channel; the vehicle maker's to build); the cross-check; the absence of
an arbiter; actuators holding the last valid command; engagement gated on
two verified channels; a minimal-risk manoeuvre on the surviving channel;
the rule that ultrasonics alone cannot drive. NVIDIA's safety report
documents the goal these serve (reach a minimal-risk condition; redundant
and diverse functionality) and none of the mechanisms. The vehicle's actuators are
excluded from the single-point-of-failure count because their redundancy is
the vehicle maker's, and the copy says so. No Thor power draw is quoted
anywhere; the cost of the standby is counted in time, not watts.

## Sources

Re-read on November 27, 2026; `VERIFICATION.md` has one row per source.

Read as raw PDF text:

- NVIDIA Autonomous Vehicles Safety Report (June 2026 edition) — https://images.nvidia.com/aem-dam/en-zz/Solutions/auto-self-driving-safety-report.pdf
- NVIDIA IGX Thor functional safety product brief — https://developer.download.nvidia.com/assets/igx/robotics-product-brief-igx-thor-safety-4473375.pdf

Read through a summarising fetch that was asked for exact sentences; every
quoted phrase in the twin was returned verbatim:

- NVIDIA Hyperion product page — https://www.nvidia.com/en-us/solutions/autonomous-vehicles/drive-hyperion/
- NVIDIA press release, October 28, 2025 (Uber, Hyperion 10) — https://nvidianews.nvidia.com/news/nvidia-uber-robotaxi
- NVIDIA press release, January 6, 2025 (safety and cybersecurity milestones) — https://nvidianews.nvidia.com/news/nvidia-drive-hyperion-platform-achieves-critical-automotive-safety-and-cybersecurity-milestones-for-av-development
- NVIDIA Halos for autonomous vehicles — https://www.nvidia.com/en-us/ai-trust-center/halos/autonomous-vehicles/
- NVIDIA press release, March 16, 2026 (Hyperion level 4 adoptions, Halos OS) — https://nvidianews.nvidia.com/news/drive-hyperion-level-4
- NVIDIA blog, Ali Kani, September 10, 2026 (fail-operational; three lidars) — https://blogs.nvidia.com/blog/robotaxi-leaders-full-stack-open-platform/

Also read the same way for shipping status and the inspection lab, and not
cited in the app: NVIDIA's May 31, 2026 and October 21, 2026 Hyperion
releases, the Halos OS blog post of June 10, 2026, NVIDIA's robotaxi glossary
page and its Halos safety-certification page.

Read second-hand (search excerpts only):

- Counterpoint Research on Hyperion 10 and NVIDIA's spec table (also lists 4 interior cameras and a microphone array, which the twin does not draw).
- eeNews Europe, "Nvidia certifies Drive OS to ASIL-D, but on Orin".
- Press reports of Uber, Lucid and Nuro driverless testing in the Bay Area, November 2026.

Could not be opened (HTTP 403 in November 2026, as before):

- ANSI/ANAB, June 22, 2026, on the Halos AI Systems Inspection Lab — https://www.ansi.org/standards-news/all-news/6-22-26-anab-accredits-nvidia-halos-ai-inspection-lab. The accreditation itself is confirmed from NVIDIA's pages; what the June 2026 announcement added is not stated in the twin.
- Fierce Sensors, "Sensors are key to Nvidia tie-up with Uber for 100k robotaxis" — https://www.fiercesensors.com/sensors/sensors-are-key-nvidia-tie-uber-100k-robotaxis. The statement attributed to NVIDIA's Ali Kani, that a redundant system steps in so a moving vehicle can get to a safe stop, is used from a search excerpt and labelled as such wherever it appears.

## Cross-references

- `DellPowerEdgeC6600/` — the template. There a faulted sled's neighbours never notice; here the neighbour's whole job is to notice.
- `DellProRugged14/` — another machine that never turns off, by swapping the thing that would stop it.
- `DellPowerStore/` — its `node-loss-failover` scenario: the surviving node keeps serving indefinitely, where this twin's survivor stops the vehicle.
- `DellFortZero/` — an architecture that assumes any single element may already have failed.

## Not verified here

The browser smoke test (`scripts/smoke.sh`) was not run: the component is
not yet in `components.json`, which the lead integrates. `frontend/smoke.json`
is written for it.

## Photos

Each photograph is a local file under `frontend/public/photos/`, fetched from
Wikimedia Commons and locked by `scripts/fetch_images.py` (the repo's
[image pipeline](../docs/IMAGE_PIPELINE.md)); nothing is hotlinked. The manifest
is [`images.json`](images.json), the record of source, licence, author and
hashes is [`photos.lock.json`](photos.lock.json), and the credits are collected
in [`IMAGE_CREDITS.md`](../IMAGE_CREDITS.md). Each Commons page was read before
the file was added. A photograph shows on the tour beat named (behind the
"Show the photo" button) and on the anatomy page for the region named.

| Image | Tour beat | Region | What it actually shows | Credit |
|---|---|---|---|---|
| `roof-lidar-volvo-ex90` | `thirty-six-sensors` | `lidar` | A lidar above the windscreen of a Volvo EX90 (made by Luminar). An example of the sensor type on a production car; it is not a picture of the Hyperion reference sensor set. (Commons file "Volvo EX90 LiDAR by Luminar.jpg") | Ciggsaftrcryi · CC0 · Wikimedia Commons |
| `drive-px-2015` | `two-verified-channels` | `thor-a` | Not a DRIVE AGX Thor: NVIDIA DRIVE PX, the first computer in the DRIVE line, shown by NVIDIA at Computex in 2015, with two Tegra X1 processors on one board. Hyperion's two Thor computers are its descendants. (Commons file "NVIDIA Drive PX, Computex Taipei 20150601.jpg") | NVIDIA Taiwan · CC BY 2.0 · Wikimedia Commons |

Searched on Commons, 2026-11-27 and 2026-11-30: "Nvidia Drive", "Drive Hyperion", "Nvidia Drive AGX", "Drive PX 2", "Nvidia autonomous vehicle", "Volvo EX90 lidar", "Waymo Jaguar sensors". No photograph of DRIVE AGX Thor or of a Hyperion 10 vehicle was found; the photographs are of the 2015 ancestor and of a lidar on a production car, and are captioned as those.
