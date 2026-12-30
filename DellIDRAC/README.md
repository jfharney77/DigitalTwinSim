# iDRAC9 Inside

Interactive web app that visualizes the **iDRAC9 baseboard management
controller** — the always-on service processor embedded in every PowerEdge
server — as a digital twin. It shows what wakes up *before* the server does:
iDRAC's own firmware bring-up, its internal architecture, its licensed
capabilities, and the management scenarios it enables. The fifth component in
the DigitalTwinSim family, alongside the GPU, PowerEdge R760, PowerStore, and
Alienware twins, and the natural companion to the R760 power-on twin (iDRAC is
the "brain" that orchestrates that boot).

## Architecture

Same as the R760 twin: a Python/FastAPI backend owns the **deterministic
bring-up engine** and all content as data; the React frontend fetches the
`BringUpState[]` trace and animates it on its own clock (the UI owns the
clock — a core spec invariant).

```
backend/   FastAPI + pure engine
  app/
    models.py    SubsystemMap, Block, BringUpState (pydantic; camelCase JSON)
    anatomy.py   the iDRAC9 block diagram (blocks in a normalized space)
    engine.py    pure simulate() -> BringUpState[]  (AC → ready controller)
    powercap.py  pure host power-cap model (TI-050)
    telemetry.py pure telemetry-streaming budget (DCI-284)
    catalog.py   license tiers + capabilities (Basic/Express/Enterprise/Datacenter)
    usecases.py  management scenarios (lights-out deploy, fleet, telemetry)
    main.py      FastAPI: /api/health, /api/anatomy, /api/bringup, /api/catalog, /api/usecases
  tests/         trace + geometry + catalog invariant tests

frontend/  React + Vite + TypeScript, Dell clean-design skin
  src/
    api.ts, types.ts
    components/  BlockView (SVG), AnatomyPage, CatalogPage, UseCasePage,
                 BringUpControls, BringUpCounters
    App.tsx      composition root; owns the playback clock

scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

## Run it

```bash
./scripts/start_all.sh      # backend :8004 (background) + frontend :5177 (foreground)
./scripts/stop_all.sh       # stop both
```

Open http://localhost:5177. Vite proxies `/api` to the backend on :8004.
Ports are offset from the other twins (GPU 8000/5173, R760 8001/5174,
PowerStore 8002/5175, Alienware 8003/5176) so all five run together.

## Develop

```bash
cd backend && . .venv/bin/activate && python -m pytest -q   # backend tests
cd frontend && npm run build                                 # typecheck / build
cd frontend && npm test                                      # the boot ribbon's arithmetic
```

## Pages

- **Bring-up** — iDRAC's own boot from AC standby to a ready, watching
  controller, animated over the block diagram (the host stays powered off).
- **Inside the controller** — the annotated block diagram: SoC, memory/flash,
  sideband buses, management NIC, remote-presence engines, Root of Trust.
- **Capabilities & options** — the license tiers and what each unlocks.
- **Use cases** — lights-out OS deployment, zero-touch fleet provisioning,
  predictive telemetry at scale.

Content is grounded in Dell's iDRAC9 documentation (see the Sources panel on
the anatomy page); timings and wattages are illustrative, not measured.

## Boot ribbon: where the seconds go (DCI-361)

Under the block map on the bring-up page is a strip with one segment per
trace step, as wide as the step's seconds and as tall as its watts, coloured
by the kind most of the step's lit blocks have (a tie goes against the SoC,
which is lit on almost every step). The playhead writes the time, the watts
and the energy so far. `frontend/src/bootRibbon.ts` is the arithmetic (pure,
tested by `npm test` against `frontend/test/fixtures/traces.json`, which
`backend/tests/test_boot_ribbon_fixture.py` keeps equal to the engine);
`frontend/src/components/BootRibbon.tsx` draws it. No engine or served answer
changed.

Read from the bring-up trace, with a step's length taken as its stamp minus
the stamp before it (the engine's convention):

| Figure | Value |
|---|---|
| Step lengths, s | 1, 2, 3, 4, 8, 6, 6, 25, 7, 6, 6, 6, 6 (86 s in all) |
| To ready (step 12) | 80 s, 568 J, 7.1 W on average |
| Longest step | Lifecycle Controller init, 25 s (31.25% of the 80 s) and 200 J (35% of the 568 J) |
| Management NIC has its address (step 9) | 62 s, 77.5% of the way to ready |

The firmware-update trace gets the same strip with its own two marks, read
from `managementReachable`: management dark at 210 s and reachable again at
330 s. The predictive-failure and memory scenarios are told in days and
weeks and get no ribbon.

**All of it is illustrative.** The seconds and watts are the engine's
plausible values, not measurements, and the strip says so in its own corner.
The 62 s is not a figure for real hardware.

## Failure scenario: a firmware update that rolls back

Both traces stamp `elapsedSeconds` at the end of each step, so a step's length
is its stamp minus the one before it. The Telemetry panel shows that length and
names the longest step (Lifecycle Controller init in the bring-up, the flash
write in the rollback). The picker lists this scenario as "Firmware rollback".

The sim page has a scenario picker. The second trace is the iDRAC firmware
update lifecycle and its failure, the loudest iDRAC theme in the community
threads collected in `RESEARCH_ASSETS.md`: upload, signature verification,
staging to the inactive flash partition, the iDRAC restart, a failed boot check
on the new image, automatic rollback to the previous partition, and iDRAC back
on the old version with a Lifecycle log entry. The host is powered on and
running on every step. Management is lost for a while; the workload is not.

- Deep link: `/#scenario=firmware-update-rollback`, which composes with the
  existing links (`/#scenario=firmware-update-rollback&phase=bootcheck`,
  `&step=7`). Phases: `ready → upload → verify → stage → reboot → bootcheck →
  rollback → restored`.
- API: `GET /api/bringup?scenario=firmware-update-rollback` serves it on the
  same route and the same `BringUpState` model, extended with optional fields
  (`hostPowered`, `activePartition`, `runningVersion`, `writingPartition`,
  `signatureVerified`, `bootableImages`, `managementReachable`,
  `managementOutageSeconds`, `failedRegions`, `logEntry`). The bring-up never
  sets them and the route drops unset fields, so `GET /api/bringup` returns
  what it always did. `GET /api/scenarios` lists the traces with their sources.
- Engine: `simulate_firmware_rollback()` in `app/engine.py`, pure like
  `simulate()`. Scenario metadata and sources live in `app/scenarios.py`.
- Invariants (`tests/test_firmware_rollback.py`): the host power state never
  changes; nothing is written before the signature verifies, and never to the
  running partition; there is always at least one bootable image, and the trace
  reaches that floor twice (during the write, and after the rejected image);
  the management outage is real, tracks the clock, and stays under
  `MAX_MANAGEMENT_OUTAGE_S`; the failed flash block stays marked to the end,
  because a rollback leaves one good image until the administrator re-stages
  the update; and the bring-up trace is pinned unchanged.
- The hero counter is **management outage** in seconds. The block holding the
  rejected image is drawn dashed in the error colour (`--dell-error`).

What is sourced: Dell signs firmware packages with SHA-256 hashing and
2048-bit RSA and aborts one that fails validation with a Lifecycle Controller
log error; iDRAC keeps two operating-system images "to ensure a bootable
iDRAC"; an iDRAC update or rollback needs no server reboot, and an iDRAC reset
does not affect the running operating system (KB 000126703); SD card or TFTP
recovery is the documented last resort. Sourced with a qualification: RED007,
unable to verify update package signature, is published in an iDRAC7 and
iDRAC8 article, and the SUP0516, RAC0182, SUP0520 sequence is published in
KB 000343194, which describes an iDRAC10 case on 17G servers — the message
identifiers are Dell's, the generations are not this twin's, and the prose
says so at both steps. What is inferred: that the switch to the other image is
automatic. Dell's two-image KB implies it and does not describe the mechanics.
Reported rather than documented: the fans ramping up while iDRAC is away. Dell
documents a full-speed ramp as a sign of a hard iDRAC reset, not of an update,
so the reboot step calls it reported behaviour. What is illustrative: every
timing, the version strings, the partition letters, the cause of the failed
boot check (a staged copy damaged in the flash write), the single boot
attempt, and the RAC0182 reason text. Real failures do not always end this
cleanly: KB 000343194 includes a case that needed AC power removed, and the
last step of the trace says so. The guided tour still
narrates the bring-up only; opening it switches the scenario back.

## Scenario: predictive failure (DCI-004)

The third trace is iDRAC's day job: sixty days of a working host in which a
fan bearing and a power supply wear out. Seeded noise hides the start; a
rolling ten-day least-squares line projects when each reading reaches its
limit; when that is seven days away or less on two days running, a warning is
logged, an alert goes out, a service window is booked and the part is swapped
before it fails. Every step also carries the same day of a second branch with
no trend line, which ends with a seized fan (day 40) and an overcurrent trip
that takes the host down (day 54). The equations, their derivation and what
they leave out are in [`MODEL.md`](MODEL.md).

- Deep link: `/#scenario=predictive-failure` (`&phase=fan-alert`, `&step=N`).
  Phases: `baseline → fan-alert → fan-window → psu-watch → psu-alert →
  psu-window → renewed`.
- API: `GET /api/bringup?scenario=predictive-failure` adds optional
  `day`, `health` and `counterfactual` fields to each step and a `prognosis`
  object (limits, alert, swap and counterfactual failure days) to the
  response. The other two scenarios never set them.
- Code: `app/prognostics.py` (wear, noise, detector, the server's heat and
  power, the seed sweep) and `app/predictive.py` (trace and prose), both pure
  and AST-checked. Frontend: `components/PrognosisPanel.tsx`, two sensor
  charts with the fitted line and the projected crossing, and the
  no-prediction branch beside them, with a table of the readings.
- Tests: `tests/test_predictive_failure.py` (shared trace invariants, the
  predictive branch never reaches a hard failure, every alert precedes the
  projected and the real failure, noise off recovers the exact crossing day,
  hand calculations, and a 250-seed sweep: at least 95 % detected with at
  least 3 days' lead, under 5 % false alarms). `tests/test_trace_pin.py` pins
  the bring-up and rollback traces byte for byte.

Sourced (Dell KB 000178016, KB 000391086, KB 000127944, the iDRAC Telemetry
Reference Guide and Dell's telemetry streaming article): agent-free monitoring
of fans and supplies, `RPMReading` every five seconds, the SEL, alerts by
email, SNMP and remote syslog, telemetry streaming with the Datacenter
licence, FAN0000 and FAN0001, and that one of two redundant supplies can be
removed with the server on. Dell's telemetry article places failure
prediction in analytics tools fed by the stream, not inside iDRAC.
Illustrative: the wear curves, every threshold value, the efficiency sensor
and its noise, the detector, the log wording, the load and every day number.
The guided tour narrates the bring-up only.

## Scenario: which DIMM to replace (DCI-058)

The fourth trace reads iDRAC's log of correctable memory errors (CEs). Twelve
weeks on three DIMMs: A1 has one bad cell read often (40 CEs), B2 a bad row
(6), A3 a bad bank that later spreads to other banks (7). The addresses, not
the count, settle each device's fault mode in two or three events; the mode
and a small Markov chain give the probability of an uncorrectable error (UE)
over a horizon; and one action per DIMM follows: A3 is replaced, B2's row is
repaired by post-package repair, A1 is kept. The derivation is in
[`spec_memfault.md`](spec_memfault.md).

- Deep link: `/#scenario=memory-ce-history` (`&phase=widening`, `&step=N`).
  Phases: `quiet → first-errors → patterns → widening → verdict`, read from
  the data, not the calendar.
- API: `GET /api/bringup?scenario=memory-ce-history` adds `week` and `memory`
  (per DIMM: CE count, per-device posterior, P(UE) and action for every growth
  setting and horizon 1 to 5 years) to each step, and a `memfault` object (the
  mode table, every parameter with its source) to the response. The panel's
  horizon slider and growth toggle only pick precomputed entries.
- Code: `app/memfault.py` (overlap, the chain by uniformisation, the
  posterior, the recommendation) and `app/memhistory.py` (scripted faults,
  trace, prose), pure. Frontend: `components/MemFaultPanel.tsx`.
- Tests: `tests/test_memfault.py` reproduces the spec's three tables with its
  illustrative fixture, checks overlap against a seeded Monte Carlo and
  uniformisation against scaling and squaring, and pins the scenario's claim
  that the DIMM with the most CEs is not the one replaced.

Sourced: the DDR5 16 Gb x4 geometry (Micron's addendum), 25 FIT per device
and the fault-mode mix (Sridharan et al., ASPLOS 2015, Hopper, DDR3), and
post-package repair at the next reboot (Dell KB 000053203, DDR4 generation).
Estimated: ten devices per codeword, device-correcting ECC, the growth rates,
and the 0.1% threshold (a choice). The recommendation is the twin's model, not
Dell's policy.

## Power cap (TI-050)

`/#powercap` shows what an iDRAC power cap can and cannot do. The host is a
fixed 220 W (fans, memory, drives, network cards and board) plus processors
that draw 60 W idle, 400 W flat out, and no less than 130 W at their slowest
under heavy load. Delivered power is `min(demand, max(cap, floor))`, where the
floor is `min(demand, 350 W)`, so a 300 W cap on 20 loaded servers promises
6,000 W and draws 7,000 W. Performance is the square root of the share of
processor watts delivered. A timeline shows the load step, the overshoot and
the settling; a rack view sets servers x cap, the settled draw and servers x
floor against a circuit.

- API: `GET /api/powercap?cap=&load=&servers=&circuitW=&level=`, and a `POST`
  with the same names (plus `level`) in the body, which the page uses so that
  the hosted site can run the model in the browser. `frontend/static.json`
  prebakes the default inputs.
- Code: `app/powercap.py` (pure), `components/PowerCapPage.tsx`, tests in
  `tests/test_powercap.py`. The catalog gains a Power control category.
- The bring-up trace is unchanged, and breakers are PhysicsRackPower's subject.

Sourced: power capping needs Enterprise or Datacenter (the User's Guide's
licensed-features table and KB 000202926); it is enforced by adjusting
performance; power may exceed the cap until the adjustment completes; a cap
under the minimum recommended value may not hold. Estimated: every watt, the
2 s reaction and 2 s settling, and the performance curve. The Dell pages read
give no response time. Treating memory, drives, fans and network cards as
outside the cap is the model's simplification.

## Photos

None. Wikimedia Commons was searched on 2026-11-27 by product name, by product family and through its Dell hardware categories. It holds no openly licensed photograph of this product, so the tour keeps the schematic and shows no look-alike (the rule is in [`docs/IMAGE_PIPELINE.md`](../docs/IMAGE_PIPELINE.md)).

## Telemetry budget (DCI-284)

The capabilities page (`/#components`) carries a panel under the licence tiers
that puts numbers on telemetry streaming: what a reporting interval costs on
the management network, at the collector and on its disk, and which limit
breaks first as the interval shortens.

- **Model** (`app/telemetry.py`, pure): per server `metrics x bytes x 8 /
  interval`; per switch that times 48 against a 1 GbE uplink; at the collector
  the fleet's JSON against a parse rate per core; on disk the fleet's samples
  at a stored size, kept for 30 days. Each limit reports the interval below
  which it breaks, and `binding_limit` is the one that breaks first.
- **Read from Dell on 2026-12-19:** the minimum report interval, which two
  Dell white papers give differently (5 s in June 2020, 10 s in May 2021 for
  custom reports on firmware 4.40 and later; the panel shows both and the
  model uses 10 s); 60 s recommended for the large reports; that a report
  carries every poll inside its interval (5 s polls in a 60 s report are 12
  samples); 262 metric ids in 24 reports; one sample report, measured at 179
  bytes a value.
- **Estimates, all listed in the panel as inputs:** 400 values a server, 250
  bytes a value, 48 servers a switch, 100 MB/s parsed per core, 8 cores, 30
  days on 2 TB. The 1.37 stored bytes a sample is the Gorilla paper's average
  on Facebook's data.
- **Not read:** Dell's per-report table of interval bounds (the Telemetry
  Reference Guide answered 403), so no per-report table is drawn.
- **Results with the defaults:** 0.8 Mb/s a server at 1 s, which iDRAC does
  not take; at the 10 s minimum, 0.08 Mb/s a server, 0.384% of the uplink, and
  for 1,000 servers 0.864 TB of JSON and 4.7 GB stored a day. The network is
  the last limit at every interval; at 50,000 servers the disk breaks before
  iDRAC's minimum.
- API: `GET /api/telemetry?interval=&fleet=&poll=&level=`. The page fetches
  the defaults once and works the sliders with `src/telemetry.ts`, which
  `test/telemetry.test.ts` runs against a fixture that
  `tests/test_telemetry.py` keeps equal to the backend.
- The tour's beat `how-often-to-listen` (added 2026-12-26) follows the
  signature step on the same trace step and points from the wear scenario's
  daily records to the streaming interval, with the panel's own figures. The
  tour's step cap in `tests/test_tour.py` went from nine to ten for it (5 min
  4 s in all, inside the shared 2 to 6 minutes). The panel still links the
  wear scenario.

## Air density in the prognostics (DCI-320)

`prognostics.run_server(ideal_gas=True)` takes the air's density from the 22 °C
inlet (`twinkit.air.density`) in place of 1.2 kg/m³. Only the exhaust moves, by
0.3% of its rise. The served scenario leaves it off.

The standard atmosphere's pressure formula (https://www.engineeringtoolbox.com/air-altitude-pressure-d_462.html) and
the gas constant of dry air (https://en.wikipedia.org/wiki/Density_of_air) are as
`twinkit/air.py` read them on 2026-12-19.
