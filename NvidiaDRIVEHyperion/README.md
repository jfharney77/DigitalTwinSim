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

Engineers call this property fail-operational. The word is the industry's;
NVIDIA's published wording is "redundant compute, sensors, and functional
safety mechanisms".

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

## Where research changed the brief

- **"Fail-operational" is not NVIDIA's word.** None of the NVIDIA pages or releases read uses it, or "minimal-risk manoeuvre". NVIDIA says the compute and sensors are redundant. The twin uses the industry terms and says they are the industry's.
- **The handover is not published.** NVIDIA publishes the parts list and no arbitration, no handover time, no fallback behaviour, no sensor fan-out and no power topology. The brief's suggested trace is therefore built as an explicitly labelled model (hot standby, cross-check, no arbiter, command hold, stop on the survivor), not as a description of NVIDIA's design.
- **A second honest counter was added.** A redundant design has a real gap in fresh commands while the fault is detected. Claiming zero for that would be false, so the hero counter is defined as time without a healthy, verified, computing channel aboard, and the command hold is counted separately and shown as 120 ms.
- **The honest cost is a stop.** Research (the one reported NVIDIA description, via Fierce Sensors) and level 4 practice both point to a safe stop, not trip continuation, so the longest stage is the minimal-risk manoeuvre.
- **The certification claims are narrower than "ASIL D vehicle".** NVIDIA's statements cover its development process, DriveOS 6.0 and the Thor-X SoC ("assessed as ASIL D conformant"). In January 2025 the DriveOS statement was "pending certification release". Vehicle-level certification is the vehicle maker's. The Halos AI Systems Inspection Lab is an inspection body, not a vehicle certifier.
- **Sensor redundancy is diversity, not duplication.** There is one lidar. The twin's fault analysis treats cameras, radars and lidar as three long-range kinds and ultrasonics as short range only.

## Sourced, illustrative, unpublished

**Sourced (NVIDIA's statements, labelled as NVIDIA's):**

- Two DRIVE AGX Thor computers on the Blackwell architecture, each more than 2,000 FP4 teraflops / 1,000 INT8 TOPS; 14 cameras, 9 radars, 1 lidar, 12 ultrasonics; "makes any vehicle L4-ready"; "safety-certified" DriveOS (October 28, 2025 release).
- "Redundant compute, sensors, and functional safety mechanisms meet all ISO 26262 ASIL-D requirements"; dual Thor SoCs (Hyperion product page).
- "Hyperion integrates DRIVE AGX compute and diverse sensors in a redundant safety architecture"; DriveOS 6.0 "certified ASIL D conformant"; Thor-X SoC "assessed as ASIL D conformant"; TÜV SÜD process certification; 22,000+ platform safety monitors; classical stack beside the AI stack (Halos page).
- ISO 21434 process certification by TÜV SÜD; TÜV Rheinland UNECE assessment of DRIVE AV; DriveOS 6.0 ASIL D "pending certification release"; Thor designed to run an end-to-end stack and a safety stack in parallel (January 6, 2025 release).
- Halos OS three-layer architecture; BYD, Geely, Isuzu, Nissan; Uber rollout from Los Angeles and the San Francisco Bay Area in the first half of 2027, 28 cities by 2028; "when and if available" caveat (March 16, 2026 release).
- Uber target of 100,000 vehicles; Stellantis, Lucid, Mercedes-Benz; partner lists (October 2025 release).

**Shipping status:** NVIDIA calls Hyperion "production-ready". DRIVE AGX
Thor was to be available in the first half of 2025 by NVIDIA's January 2025
release. The first driverless service NVIDIA names on Hyperion is Uber's, in
the first half of 2027. No level 4 vehicle on Hyperion 10 was confirmed in
public service in the material read (November 2026).

**Names:** NVIDIA's October 2025 release says "DRIVE AGX Hyperion 10"; its
current product page and 2026 releases say "NVIDIA Hyperion" or "DRIVE
Hyperion" with no version number. The twin uses DRIVE Hyperion and names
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
the rule that ultrasonics alone cannot drive. The vehicle's actuators are
excluded from the single-point-of-failure count because their redundancy is
the vehicle maker's, and the copy says so. No Thor power draw is quoted
anywhere; the cost of the standby is counted in time, not watts.

## Sources

Opened and read:

- NVIDIA DRIVE Hyperion product page — https://www.nvidia.com/en-us/solutions/autonomous-vehicles/drive-hyperion/
- NVIDIA press release, October 28, 2025 (Uber, Hyperion 10) — https://nvidianews.nvidia.com/news/nvidia-uber-robotaxi
- NVIDIA press release, January 6, 2025 (safety and cybersecurity milestones) — https://nvidianews.nvidia.com/news/nvidia-drive-hyperion-platform-achieves-critical-automotive-safety-and-cybersecurity-milestones-for-av-development
- NVIDIA Halos for autonomous vehicles — https://www.nvidia.com/en-us/ai-trust-center/halos/autonomous-vehicles/
- NVIDIA press release, March 16, 2026 (Hyperion level 4 adoptions, Halos OS) — https://nvidianews.nvidia.com/news/drive-hyperion-level-4

All five were read through a fetch tool that summarises the page, so quoted
phrases are as that tool returned them.

Read second-hand (search excerpts only):

- ANSI/ANAB, June 22, 2026, accreditation of the Halos AI Systems Inspection Lab (ISO/IEC 17020; first participants; onsemi first to pass).
- Counterpoint Research on Hyperion 10 and NVIDIA's spec table (also lists 4 interior cameras and a microphone array, which the twin does not draw).
- eeNews Europe, "Nvidia certifies Drive OS to ASIL-D, but on Orin".
- NVIDIA IGX Thor safety brief (Thor SoC, ASIL B for random hardware integrity). It appears to differ from the Halos page's "ASIL D conformant" wording; the twin reports both and does not reconcile them.
- A third-party note that an L2++ configuration is in production in the Mercedes-Benz CLA; not used in the copy.

Could not be opened:

- Fierce Sensors, "Sensors are key to Nvidia tie-up with Uber for 100k robotaxis" (HTTP 403). The statement attributed to NVIDIA's Ali Kani, that a redundant system steps in so a moving vehicle can get to a safe stop, is used from a search excerpt and labelled as such wherever it appears.

## Cross-references

- `DellPowerEdgeC6600/` — the template. There a faulted sled's neighbours never notice; here the neighbour's whole job is to notice.
- `DellProRugged14/` — another machine that never turns off, by swapping the thing that would stop it.
- `DellPowerStore/` — its `node-loss-failover` scenario: the surviving node keeps serving indefinitely, where this twin's survivor stops the vehicle.
- `DellFortZero/` — an architecture that assumes any single element may already have failed.

## Not verified here

The browser smoke test (`scripts/smoke.sh`) was not run: the component is
not yet in `components.json`, which the lead integrates. `frontend/smoke.json`
is written for it.
