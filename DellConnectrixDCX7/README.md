# DellConnectrixDCX7 — Fibre Channel director digital twin

Same architecture as the other twins in this repo, applied to the **Dell
Connectrix ED-DCX7** (B-Series): the Dell-branded Brocade X7 Gen 7 Fibre
Channel director from Broadcom. The ED-DCX7-8B is a 14U chassis with eight
port-blade slots, two active/active core routing blades and two
active/standby control processor blades; with 48-port 64 Gb/s blades it
carries 384 device ports, and Dell's specification sheet also lists a 64-port
blade that takes it to 512. It is the repo's first storage-network (SAN)
twin: the fabric between the hosts and the arrays the storage twins model.

The one idea: **a device must log in before it can speak, and may speak only
to what it was zoned with.** Being cabled to a Fibre Channel fabric grants
nothing. A port performs fabric login (FLOGI) and is given an address,
registers with the name server, asks who is out there and is told only about
members of its own zones, performs port login (PLOGI) to a target, and only
then sends I/O, one buffer-to-buffer credit per frame.

The hero counter is **`framesOutsideZone`, which exists to be 0**. The trace
tests it: a host that is cabled, logged in, registered and zoned to one array
aims a port login at the other, and `framesDiscardedByZoning` moves to 1
while the hero counter stays at 0. The honest cost of the credit rule comes
next: that host becomes a slow-drain device, and the host sharing its array
port waits (`victimStallMicrosPerSec`) until the slow flow is quarantined.

```
backend/   app/{models,anatomy,engine,catalog,usecases,leveling,tour,main}.py + tests/
frontend/  src/{api,types,level}.ts, App.tsx, components/{FabricView,AnatomyPage,
           CatalogPage,UseCasePage,FabricControls,FabricCounters,LevelControl}.tsx
scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

## Run

- Everything: `./scripts/start_all.sh` (backend :8059 in the background,
  frontend :5232 in the foreground). Stop: `./scripts/stop_all.sh`.
- Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck and build: `cd frontend && npm run build`
- Vite proxies `/api` to `http://localhost:8059`. The trace endpoint is
  `GET /api/fabric`, returning `FabricResponse` (the trace, the active zone
  set, and the landing prose). Pages: `/` (trace), `#anatomy`, `#components`,
  `#usecases`, `#tour`; `#phase=<name>` and `#step=N` open the trace at a
  step.

## The trace

Phase order, which never regresses:

`off → boot → link → flogi → nameserver → zoning → plogi → io → probe → slowdrain → quarantine → steady`

The engine (`backend/app/engine.py`) is pure and AST-checked. The rule is
four small functions the tests pin directly:

- `zoned(a, b)`: two ports may talk if and only if some zone names both.
- `visible_targets(host)`: what the name server answers, which is the
  host's zone members and nothing else.
- `deliver(offers)`: every frame offered is delivered inside a zone or
  discarded. With `enforce=False` the probe frame is delivered across the
  zone boundary, which is how the tests know the zero is tested and not
  assumed.
- `transmit(credits, wanted)`: a port sends `min(credits, wanted)` and the
  rest wait.

Invariants in `tests/test_engine.py`:

- **No frame is ever delivered outside a zone**, on every step, and the
  discard counter is 0 before the probe and exactly 1 from it on.
- **The prober is genuinely inside the fabric**: logged in, registered,
  holding a legitimate zone and a running flow at the moment it probes.
- **Hosts that share an array port share no zone** and cannot address each
  other.
- **Permission comes in order**: each counter (fabric logins, name-server
  entries, zones, port logins) is zero until its phase, and there is no I/O
  before port login.
- **The control plane grants permission and carries no I/O**: control
  processors, fabric services and SANnav are dark from port login on. Each
  service is lit only in its own phase, and SANnav only while zones are
  applied.
- **No frame is ever sent without a credit.**
- **Waiting is not losing**: under slow drain nothing is discarded and
  nothing is sent without a credit; the victim's rate is the stall
  arithmetic (30 Gb/s × (1 − 0.7) = 9), only flows sharing the slow device's
  array port slow down, and quarantine frees the victim but not the slow
  device.
- **The director's boot and self-test is the unique longest stage**
  (`cycleCost`), paid before any device is heard.

## The map

`backend/app/anatomy.py`, a stylized 100×66 map. The middle row is the path
a frame takes: hosts, the host-side port blade, two core routing blades, the
storage-side port blade, array ports. Above it sit the control processors
and the fabric services (login, name server, zone database), with SANnav
small and to the side. `tests/test_anatomy.py` pins the geometry:

- every host is strictly left of the director and every array port strictly
  right, with only blades between them;
- the core blades sit between the port blades;
- the control plane sits above the data row and never on it;
- SANnav is the smallest block drawn and outside the chassis;
- redundant pairs (core blades, control processors, port blades) are drawn
  identical.

`FabricView.tsx` derives the device links, the blade-to-core paths, the
chassis outline and the management spur from region kinds. Zone membership
(a coloured dot per zone), the refused path (dashed red, stopped inside the
director) and regions waiting on credit (dashed orange) come from the trace.

## Tour

`backend/app/tour.py`, nine beats, built on `twinkit.tour` and played by the
shared `TourPlayer`. Signature step: **`nothing-outside-the-zone`**, pinned
to the trace step labelled "A frame aimed outside its zone goes nowhere".
The layers are ordered so that peeling to the data path ghosts the control
plane.

## Sources and honesty

Product facts come from Dell's ED-DCX7 specification sheet (h18421, © 2024),
with Broadcom's Brocade X7 product brief and quick reference guide, and
trade coverage of the 64-port blade; the URLs are in the anatomy `sources`.

- Figures for bandwidth, latency, frame buffers, fabric limits and
  availability are Dell's and are labelled so.
- Dell's sheet is inconsistent about port counts: its overview says "up to
  512 64Gb ports or up to 384 32Gb/s ports", while its chassis section and
  blade list give 384 at 64 Gb/s with 48-port blades and 512 with the
  64-port blade. The twin follows the per-blade arithmetic (8 × 48, 8 × 64)
  and says so in the catalog.
- Which port's hardware performs the zone check (ingress or egress) is a
  platform detail we could not source, so the twin does not assert it: the
  refused frame is drawn stopping inside the director.
- Feature names for congestion handling (Fabric Performance Impact
  monitoring, slow-drain device quarantine, Traffic Optimizer) are
  Broadcom's. How completely quarantine relieves a shared array port depends
  on the traffic; the full recovery in the trace is the twin's reading.
- Flow rates, the 700 ms/s stall, boot duration and the clock are
  illustrative. Dell's sheet gives no maximum power draw we could quote for
  a blade mix, so the twin shows no watts.
- One fabric is drawn. A production storage network builds two that share
  nothing (A and B); the copy says so.
- The only visual is `frontend/public/dcx7-login-and-zoning.svg`, a
  schematic made by this project and credited as such. No product photos.

## Cross-references

- `DellQuantumX800/`: InfiniBand's credit-based flow control is the same
  lossless-by-construction rule, with the same cost (senders wait).
- `DellPowerSwitchSN6000/`: the Ethernet opposite, where losslessness has to
  be achieved under congestion instead of being built in.
- `DellPowerMax/`: the array behind the PowerMax port, and the one that
  takes FICON from a mainframe.
- `DellPowerStore/`: the array behind the PowerStore port.

## Photos

The guided tour shows licensed photographs, fetched once through the pipeline in [`docs/IMAGE_PIPELINE.md`](../docs/IMAGE_PIPELINE.md) (`images.json` is the manifest, `photos.lock.json` the record). Each caption says what the photo actually shows.

- `fc-sfp-transceiver`: A generic Fibre Channel SFP+ optical transceiver (a QLogic-branded 16 Gb/s part, not Dell's). Every port on a director's port blade takes a module like this one, and the fibre plugs into the module. Credit: Antonio Kless · CC BY-SA 4.0 · Wikimedia Commons. [Source](https://commons.wikimedia.org/wiki/File:QLogic_FC_transceiver_2.jpg).

## Slow drain from credits (DCI-148)

`GET /api/fabric` still plays the constant slow-drain model (an illustrative
700,000 µs/s stall, the victim at 9 Gb/s, full recovery at quarantine), byte
for byte. `GET /api/slowdrain?scenario=slow|stuck` serves the same trace with
the last three steps derived from buffer-to-buffer credits, and the trace
page shows it beside the constant figures on those steps ("The same step,
worked out from credits"). Changing the nominal trace is left to the owner.

- Derivations: [`spec_slowdrain.md`](spec_slowdrain.md). Closed forms:
  `backend/app/slowdrain.py`; the credit trace: `backend/app/credits_trace.py`
  (both pure). Frame-level check: `scripts/slowdrain_tables.py` (21 rows,
  all within 3 %; the backend tests run it at 20 ms).
- **Coupling.** Everyone sharing a full credit pool with a slow device runs at
  its drain over its demand: with the engine's own numbers the victim gets
  **3 Gb/s, not 9** (900,000 µs/s). The engine's 700,000 matches a 3 Gb/s
  drain, not its own 1.
- **First hop.** The victim shares the PowerStore port with the slow host, so
  quarantine (which acts past the first hop) leaves it at 3 Gb/s; only the
  array offering the slow host no more than it drains gives it 30 back. A
  victim meeting the slow host only on a shared VC is whole after quarantine.
- **Two regimes, two signals.** Slow: nothing discarded, frames wait ~34 µs.
  Stuck: frames leave only by hold-time discard, 16 a second at 500 ms with 8
  credits. host-h3's port is at zero transmit credit 98.3 % of the time,
  host-h2's never; a throughput-drop alarm flags both flows below demand.
- Estimates: 57.8 Gb/s line rate (not re-read), 8 F_Port credits and a 500 ms
  edge hold time (search excerpts only; the Fabric OS guide mirrors refused to
  open: https://www.manualowl.com/m/Dell/Brocade-G620/Manual/591647?page=133
  and https://www.manualowl.com/m/Dell/Brocade-G620/Manual/591648?page=175,
  search excerpts, not opened), a 2.5 µs zero-credit tick, demand-proportional
  interleave (assumption A1), backplane VCs keyed by destination and the VC
  arbiter (this twin's reading).

## Zoning planner (TI-056)

The fabric page counts why zones are cut small. A zone is also a notification
list: when a port changes state, the ports zoned with it are sent a registered
state change notification (RSCN). `GET /api/zoning?style=&hosts=&targets=`
(pure module `backend/app/zoning.py`) gives, for a style, the port pairs that
may talk and the ports notified by each port's flap; "Flap this port" rings
them on the map. The trace and `GET /api/fabric` are unchanged.

| Style, at this trace's 3 hosts and 2 array ports | Pairs | host to host | h3 flap | s2 flap |
|---|---|---|---|---|
| This trace's three zones | 3 | 0 | 1 | 2 |
| One zone for everything | 10 | 3 | 4 | 4 |
| One host per zone, with every array port | 7 | 0 | 2 | 4 |
| One host and one array port per zone | 6 | 0 | 2 | 3 |
| One peer zone per array port | 6 | 0 | 2 | 3 |

At 64 hosts and 4 array ports (an example): one zone allows 2,278 pairs and
each flap notifies 67 ports; one peer zone per array port allows 256 pairs in
4 zones (one host and one port per zone takes 256 zones for the same pairs), a
host flap notifies 4 and an array port flap 64. One host per zone with every
array port allows 262, because the array ports then share zones too.

A peer zone is modelled with a principal field: members talk to the principal
and not to each other. The planner's styles give every host every array port,
so the trace's refused probe (h3 to s1) is permitted under all of them.

Limits: the counts cover port state changes within zones, assume every port
registered for notifications, and leave out fabric-wide notifications. A
recipient is not an outage and no pause duration is modelled. No zone-database
size limit is quoted.

Sources: the peer zone rule and the RSCN comparison between zoning styles are
from Broadcom's Fabric OS 9.2.x
[Peer Zoning](https://techdocs.broadcom.com/us/en/fibre-channel-networking/fabric-os/fabric-os-administration/9-2-x/Administering-Advanced-Zoning-AG/v26773885.html)
and
[comparison](https://techdocs.broadcom.com/us/en/fibre-channel-networking/fabric-os/fabric-os-administration/9-2-x/Administering-Advanced-Zoning-AG/v26773885/v26773654.html)
pages (read through a summarising fetch on 2026-12-12, and opened directly on
2026-12-19). That unaffected nodes receive no RSCN
is from an older Brocade
[zoning white paper](https://community.hpe.com/hpeb/attachments/hpeb/itrc-248/37355/1/326763.pdf);
no current Fabric OS statement of the delivery scope was found.

## Login ladder and directory cards (DCI-321)

The map shows what each device knows. `GET /api/rungs` (pure module
`backend/app/logins.py`) gives, for every phase of the trace, each device's
rung (address, registered, zoned, session), its address, and for a host the
targets the name server returned. `FabricView` joins it to the trace by phase
and draws:

- four rungs to the outside of every device, lit from the bottom. An array
  port opens no session of its own, so its top rung counts the hosts logged in
  to it (1 on the PowerMax port, 2 on the PowerStore port);
- the address under each device from the `flogi` step on;
- a card in each host from the `zoning` step on, listing only what the name
  server told it. On the `probe` step the test host's card gains `s1`, struck
  through and tagged "not in directory".

`sees` is `engine.visible_targets` and `refused` is the engine's `PROBE`, so a
card cannot disagree with the zoning rule. `tests/test_logins.py` checks that
the rungs add up to the trace's own counters at every step.

`GET /api/fabric` and the trace are unchanged: the rungs are a separate route,
not a field on `FabricState`.

**The addresses are an illustration.** Domain `01` is Fabric OS's factory
domain ID (quoted, not re-read); the area is the port's index on the chassis
counting 48 ports to a blade, which gives `01 00 00` to `01 02 00` for the
hosts and `01 30 00`, `01 31 00` for the array ports. A real ED-DCX7 numbers
areas by slot and addressing mode. The map says so under the diagram.

## What zoning style costs the control plane (DCI-324)

`GET /api/rscn?storm_hosts=` (pure module `backend/app/rscn.py`) counts a boot
storm on a full chassis: 64 array ports log in, then the hosts one at a time,
each host zoned to two array ports spread round-robin. A login sends one
notification to every logged-in port that may talk to the newcomer; each
notified port, and the newcomer, queries the name server and is returned the
logged-in ports it may talk to.

| Style, 320 hosts and 64 array ports | Zones | Notices, boot storm | Directory entries returned | Notices per host link bounce | Per array port bounce |
|---|---|---|---|---|---|
| One zone, every port | 1 | 73,536 | 18,874,240 | 766 | 766 |
| One zone per host, with its 2 array ports | 320 | 672 | 4,864 | 4 | 22 |
| One zone per host and array port | 640 | 640 | 4,160 | 4 | 20 |
| One peer zone per array port | 64 | 640 | 4,160 | 4 | 20 |

One zone sends about 115 times the notices. The module computes each row twice,
by replaying the logins and by a closed form that never replays them, and
`tests/test_rscn.py` requires the two to agree on the full chassis and on every
fabric of up to 12 hosts and 6 array ports. The notice count does not depend on
the login order (each pair that may talk is notified once, whichever logs in
second); the entry count does.

The zone-per-host row is above the peer row because a plain zone holding one
host and two array ports lets those two ports hear each other. Broadcom's
[comparison](https://techdocs.broadcom.com/us/en/fibre-channel-networking/fabric-os/fabric-os-administration/9-2-x/Administering-Advanced-Zoning-AG/v26773885/v26773654.html)
page says peer zoning's RSCN traffic "is the same as for single-initiator
zoning"; on this model that is exact only with one host and one array port per
zone. Both are shown.

Estimates and limits:

- The drain time assumes the active control processor answers 1,000
  name-server queries a second. That rate is this twin's estimate. No Fabric
  OS figure was found, and the panel labels it.
- Counts are taken before any coalescing or suppression, for a serial login
  order. A real fabric batches notifications and can suppress them per port.
- Entries are counted, not bytes.
- 384 ports is the chassis's port count as this README already states it; the
  split into 320 hosts and 64 array ports is an example.
