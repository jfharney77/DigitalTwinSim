# DellNativeEdge — edge-orchestration digital twin

Same architecture as the other twins in this repo, applied to **Dell
NativeEdge** — Dell's edge operations software platform (2023; 2.0 in 2024;
renamed Dell Distributed Private Cloud in May 2026). It manages estates
of servers, gateways, workstations, and desktops deployed *outside* the
datacenter: factory floors, retail branches, substations, ships, trackside
garages. Built from `initial_spec.md` (loop iteration 1's spec), post-loop.

The one idea: **nobody touches the device.** Every hardware twin in this
repo assumes a person at the moment of truth — someone presses the R760's
power button, racks the XE9712, plugs in the Alienware. Edge estates break
that assumption at scale: four hundred sites, no IT staff at any of them.
NativeEdge inverts the direction of trust — the device wakes, proves
cryptographically that it is the machine Dell built, and asks the central
Orchestrator what it is supposed to become. `operatorActions` is this
twin's `droppedPackets`: it exists to be **1** (power and a network cable)
and never increments again.

Like the CloudIQ twin, the subject is software, so both metaphors adapt:
the "anatomy" is a platform architecture diagram (a uniform band of
identical endpoints → WAN → secure onboarding → the singular Orchestrator →
blueprints, catalog, policy, observability), and the "power-on trace" is
the **zero-touch onboarding of one site** — sealed crate to managed estate.

```
backend/   app/{models,anatomy,engine,catalog,usecases,leveling,main}.py + tests/
frontend/  src/{api,types,level}.ts, App.tsx, components/{PlatformView,ArchitecturePage,
           CatalogPage,UseCasePage,OnboardControls,OnboardCounters,LevelControl}.tsx
scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./scripts/start_all.sh` (backend :8014 background, frontend :5187
  foreground — the ports the spec reserved). Stop: `./scripts/stop_all.sh`.
- Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8014`. Trace endpoint is
  `GET /api/onboard` returning `OnboardResponse`. Pages hash to
  `#architecture` / `#capabilities` / `#usecases` (CloudIQ style).

Key invariants (enforced in `backend/tests/`):

- **Exactly one on-site human action** (one site, four devices; central voucher and blueprint work is named, not counted) — `operatorActions` is 0 before the `power`
  phase, 1 there, and 1 forever after. The twin's reason for existing.
- **Nothing runs before trust is established** — no endpoint counts as
  online and no workload phase is reached until attestation passes;
  zero-touch without attestation is just an unauthenticated machine on
  your network.
- **Trust is never revoked mid-sequence** (monotone once established).
- **The Orchestrator is never the thing being onboarded** — it is excluded
  from `endpointsOnline`, which tops out at exactly the anatomy's endpoint
  count.
- **The estate scales in lockstep** — endpoint regions light together; a
  site is provisioned as a set.
- **Attestation is the longest stage** (unique max `cycleCost`) — proving
  integrity is genuinely the slow part, dwelt on rather than skipped.
- **Geometry carries the lesson** — the endpoint band is uniform (N ≥ 4:
  an estate is one building block repeated), the Orchestrator is singular,
  central, and the largest block, and the estate sits strictly left of the
  control plane.

Referenced by `CustomerSetup/McLarenRacing/` as the trackside
edge-management block (representative — McLaren's sources name trackside
operations, not the tooling). Cross-references: `DellProMaxPlus/` (its
disconnected field engineer's laptop is one endpoint in this estate),
`DellCloudIQ/` (NativeEdge deploys and enforces; AIOps watches and
predicts), `DellIDRAC/` (the same "device brings itself up before anyone
arrives" idea, one machine at a time), and `DellFortZero/` (the Zero Trust
argument this platform applies per endpoint).

## Failure scenario: one device fails attestation

`GET /api/onboard?scenario=attestation-fails` serves a second pure trace
(`backend/app/scenarios.py`); `GET /api/scenarios` lists what can be
selected. Without the parameter the endpoint returns the happy path, byte
for byte what it returned before (pinned by digest in
`backend/tests/test_scenarios.py`). On the sim page the Scenario picker sits
above the playback buttons, and `#scenario=attestation-fails` deep-links to
it, composing with `&phase=<name>` or `&step=N`, for example
`/#scenario=attestation-fails&phase=quarantine`.

The story: four devices are plugged in and one cannot prove it is the
machine Dell built for this tenant. Its boot measurements are off, or its
ownership voucher names another owner. It is quarantined, drawn in the error
colour, and receives nothing. The other three onboard on the happy path's
schedule. The failed unit is returned and a replacement is plugged in, which
is a second human action and is counted as one (`recoveryActions`), while
`operatorActions` keeps its ceiling of one.

Phase order: `crated → power → attest → quarantine → onboard → provision →
blueprint → workload → managed → replace → recovered`. The state is
`ScenarioState`, an `OnboardState` with four added fields: `endpointTrust`
(a verdict per device), `failedEndpoints`, `deployedTo` and
`recoveryActions`.

What must hold because the failure happened:

- **Nothing is deployed to an unattested device.** Every id in `deployedTo`
  has a true verdict of its own on that step, and the quarantined endpoint
  is never lit during provision, blueprint, workload or managed.
- **One bad device never blocks the estate.** The healthy three reach every
  phase at the same `elapsedSeconds` as on the happy path, and are managed
  before any recovery work starts.
- **Trust is per device.** Every step carries a verdict for all four
  endpoints, healthy trust is never revoked, and the failed hardware is
  never trusted: the slot only turns trusted after a swap.
- **The failure is real.** A test asserts a device is in fact quarantined,
  so the other assertions are not passing on an empty set.

Sourced from Dell documentation (URLs in the scenario data and shown under
the diagram): the voucher mismatch and its event text (KB 000216857, event
0x00301006, "Public Key of the voucher is not matching NativeEdge
Orchestrator"), the endpoint not appearing in the Orchestrator's onboarding
list, the Device Attestation Key in the TPM, the minimal factory OS, and the
central fix for an Orchestrator-side key change (rotate the identifier,
reboot the endpoint), and whole-unit replacement with Dell's voucher system
associating the new unit's voucher with the customer account (NativeEdge
Service Manual). Illustrative: a single device failing on its own (the KB
documents that event only with the Orchestrator-side cause, which would not
single out one box), the tampered-firmware variant, the word "quarantine"
(the twin's, not Dell's), every timing, the three-day replacement, and
recovery compressed into one step. `recoveryActions` counts on-site human
actions; the administrator's support case with Dell is central work and is
described in the prose, not counted.

The guided tour narrates the happy path only. Its steps drive the shared
playback cursor by index, so opening the tour switches the sim back to the
happy-path trace.

## Scenario: the device arrives before its voucher

`GET /api/onboard?scenario=voucher-missing`, or `/#scenario=voucher-missing`
(`backend/app/voucher.py`, tests in `backend/tests/test_voucher_missing.py`).
One of the four ownership vouchers was never loaded. The device asks the
rendezvous server for its owner, gets an error and retries. The other three
onboard on the usual clock. Head office loads the voucher and the fourth
attests and joins where it stands. Operator actions stays at 1, central actions
rises to 1, nothing is quarantined or returned. The page adds a rendezvous block
to the map and a two-row comparison with the attestation failure.

Sourced: the FDO exchanges (register, look up, verify), the error when nobody
has registered, the retry, the 120 s ± 30 s fallback delay, Dell's public
rendezvous server (KB 000319166), the voucher upload preceding onboarding, and
Dell's token-based voucher fetch with a 2025 fault in it (KB 000333293).
Illustrative: the missed voucher and every timing. Not published: what the
console shows for the unclaimed device and the retry delay Dell sets.

## Who acted (DCI-261)

The strip under the map (`frontend/src/components/ActorStrip.tsx`, pure logic in
`frontend/src/actorLanes.ts`) draws each step in the lane of whoever does it, on
the trace's own clock. The lanes are derived from `phase` and not stored, so the
trace is unchanged. Happy path: person at the site 120 s, device 180 s,
Orchestrator 420 s, then a thin line for the managed site.

- A jump of more than an hour breaks the axis and is never counted as work. The
  act after it (the swap, or head office loading a voucher) is a narrow block
  with no length, because the trace does not say how long it takes.
- The missing-voucher scenario adds a fourth lane for the person at head office.
- `recovered` sits in the Orchestrator lane although it includes the
  replacement's own attestation: the trace keeps it as one step.

Every time is illustrative, and who does each step is the twin's reading of its
phases. `frontend/test/actorLanes.test.ts` (`npm test`) runs on `traces.json`,
which `backend/tests/test_actor_lanes.py` keeps equal to the engine.

## Provisioning over a bad WAN (DCI-265)

`GET` and `POST /api/wan` (`backend/app/wan.py`, pure; panel
`frontend/src/components/WanPanel.tsx` under the trace). The trace gives the
provision step 240 s and no link speed. The model adds a link and its outages
and leaves the trace and its prose untouched.

Four devices pull 6 GB each, 24 GB in all, then take 48 s to verify and install.
The link is up 190 min and down 10 min on average, both exponential, and a
reconnect costs 30 s. Expected minutes:

| Link | No outages | Resume | Restart from zero |
|---|---|---|---|
| 1 Gb/s | 4.0 | 4.2 | 4.2 |
| 100 Mb/s | 32.8 | 34.6 | 37.6 |
| 50 Mb/s | 64.8 | 68.3 | 81.1 |
| 20 Mb/s | 160.8 | 169.6 | 265.7 |
| 10 Mb/s | 320.8 | 338.5 | 880.6 |

Invariants (`backend/tests/test_wan.py`): the defaults give the trace's 240 s at
1 Gb/s; resume is never slower than restart; with no outages both equal the
clean time; the 240 s is read from the engine.

**Every input is illustrative.** The install time was chosen so that 1 Gb/s
reproduces the trace, so the implied link is a consequence of the assumed
download size and not a Dell requirement. That downloads resume is the trace's
claim. Real outages cluster, and devices may not pull in lockstep; neither is
modelled.

## Availability: two nodes and a witness (DCI-210)

`GET` and `POST /api/availability` (`backend/app/availability.py`, pure;
panel `frontend/src/components/AvailabilityPanel.tsx` under the trace, and a
note on the retail use case). The deployment trace is untouched.

With the estimates MTBF 100,000 h, repair 72 h, witness reachable 99.9% and
400 sites: one node is down 2,521 site-hours a year; two nodes without a
witness 5,040 (worse, under a strict-majority rule; Dell requires a witness);
two nodes and a witness 6.9, of which 1.8 is both nodes down and 5.0 one node
down with the witness unreachable. Visits: about 70 a year. A witness link
ten times better (99.99%) gives 2.3; repair twice as fast gives 3.0; repair
three times as fast (24 h) gives 1.9; nodes failing twice as often gives 17.3.
The length of a witness outage does not move these long-run averages.

Sources, opened 2026-12-12: the NativeEdge 4.2 Administration Guide
(a two-node cluster requires a software-based quorum witness; only one
endpoint failure is permitted), Dell's InfoHub clustering white paper for
Distributed Private Cloud (where the witness can run, up to 200 ms latency,
applications continue if the witness fails) and KB 000457924. **None states a
vote count; 2 of 3 is the twin's assumption.** MTBF, repair time and witness
availability are estimates. Sites are treated as independent; a central host
running many witnesses would correlate them, a follow-up.

## Photos

None. The subject is software or a service, and Wikimedia Commons, searched by product name on 2026-11-27, holds no openly licensed image of it. A photograph of some other hardware would not show the product, so the tour keeps the schematic (the rule is in [`docs/IMAGE_PIPELINE.md`](../docs/IMAGE_PIPELINE.md)).
