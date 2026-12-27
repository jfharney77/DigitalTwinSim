# DellPowerSwitchS5448F — a leaf pair that looks like one switch

A digital twin of two **Dell PowerSwitch S5448F-ON** switches at the top of a
rack. The S5448F-ON is a 1RU data-centre leaf: 48 ports of 100 GbE (SFP56-DD)
for servers, 8 ports of 400 GbE (QSFP56-DD) for uplinks, a 16 Tb/s full-duplex
fabric, running SmartFabric OS10 or Enterprise SONiC. It is a shipping product
(Dell's spec sheet is dated 2022).

## The one idea

**Two switches look like one to the server.** A server's standard LACP bond
(link aggregation, IEEE 802.3ad) only combines links that end on one partner.
Two leaves in a VLT domain (Virtual Link Trunking in OS10; MC-LAG in SONiC)
share state over an interconnect and answer LACP with one shared system MAC,
so a server with one cable to each leaf sees a single switch. Either leaf can
then be reloaded for an upgrade, or lost, and the server's bond stays up on
the other.

The trace forms the pair, brings up the bonds, and then upgrades the secondary
leaf: image staged, reload, rejoin, delay-restore, ports back.

- **Hero counter:** `bondsDown`, which exists to be 0. It is computed on every
  step from which leaves are forwarding, and it sits beside
  `singleSwitchServersDown`: the same rack with one top-of-rack switch, where
  the same reload takes all 48 servers offline.
- **The honest cost:** `capacityPercent` drops to 50 from the reload until the
  delay-restore timer expires. Server-facing capacity goes from 9,600 to
  4,800 Gb/s and uplink capacity from 4,800 to 2,400 Gb/s. For the same
  window the rack has no redundancy at all, and frames in flight on the
  reloading leaf's links are lost. No bond down is a claim about
  reachability, not about throughput or individual frames.

It completes other twins here instead of repeating them: `DellVxRail/` draws a
top-of-rack pair above its nodes and this is that pair; `DellPowerStore/` has
two active/active nodes, which is the same redundancy idea in storage (no
standby, so no spare capacity when one is lost); `DellPowerSwitchE3200/`
follows a single switch through its ONIE boot, which this twin skips;
`DellPowerSwitchSN6000/` and `DellPowerSwitchZ9964F/` are AI fabrics whose
lessons are losslessness and radix, where this one's is the server's two
cables.

## Run

```
./scripts/start_all.sh        # backend :8082 (background), frontend :5255 (foreground)
./scripts/stop_all.sh
```

- Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
- Frontend build: `cd frontend && npm run build`
- Vite proxies `/api` to `http://localhost:8082`. The trace endpoint is
  `GET /api/pair`, returning the trace plus an `arithmetic` block with the
  port counts, timers and capacities the counters are computed from.
- Pages: the trace (`/`), `#anatomy`, `#components`, `#usecases`, `#tour` and
  `#tour/<stepId>`; `#phase=<name>` and `#step=N` open the trace at a step.

## Layout

```
backend/app/   models, anatomy, engine, scenarios, catalog, usecases, leveling, tour, main
backend/tests/ test_anatomy, test_catalog, test_engine, test_leveling, test_tour,
               test_scenarios
frontend/src/  api.ts, types.ts, level.ts, App.tsx,
               components/{FabricView,AnatomyPage,CatalogPage,UseCasePage,
               FabricControls,FabricCounters,LevelControl}.tsx
frontend/public/s5448f-pair.svg   self-made schematic, credited as such
```

## The trace

Phases, in order: `off → boot → pair → bond → traffic → stage → reload →
rejoin → restore → steady` (13 steps).

Invariants (`backend/tests/test_engine.py`):

- **No bond is ever down.** `bondsDown == 0` on every step.
- **The claim is tested under a real outage.** There are steps where leaf B
  is not up, the bonds exist, all 48 are up, and each has exactly one member.
- **The counter can be nonzero.** `bonds_down()` returns 48 with no leaf
  forwarding, and 48 for a single-homed rack whose switch is away; a bond
  that never formed is not counted as down.
- **A single switch would have taken the rack down.**
  `singleSwitchServersDown` is 48 exactly while leaf B is not up, 0 otherwise.
- **Every counter is recomputed from the leaf states**: members per bond,
  bonds up and down, server-facing and uplink Gb/s, capacity percent.
- **Capacity halves while a leaf is out**: exactly 50%, one member per bond,
  on every `reload` and `rejoin` step, and 100% with two members otherwise.
- **Up is not forwarding.** In `rejoin` both leaves are up and only one
  forwards: that is delay-restore, and it lasts its 90 s default.
- **The secondary is upgraded and the primary never changes.** Leaf A is
  primary from the election on and never stops forwarding.
- **The pair forms before any bond**, and the shared identity is never
  withdrawn. The logical switch stays lit through the reload.
- **Versions are mixed only after the upgraded leaf returns.**
- **The reload is the longest stage** (unique max `cycleCost`), and it is
  longer than delay-restore.
- **Lit regions agree with the leaf states**: no interconnect or heartbeat
  lit toward a peer that is down; bonds and servers lit as sets.
- **Dell's 16 Tb/s is recomputed**: (48 × 100 + 8 × 400) × 2 = 16,000 Gb/s.
- Shared invariants via `twinkit.testing`: phase order, real regions only,
  determinism, engine purity (AST-checked).

Geometry (`backend/tests/test_anatomy.py`), a 100 × 66 rack map:

- exactly two leaves, same size and row, mirrored about the centre (neither
  is privileged);
- the interconnect and the heartbeat sit strictly between the leaves, drawn
  apart, the heartbeat smaller;
- the logical switch spans both leaves, lies under them and over every bond;
- every server has exactly one bond directly above it, and the drawn servers
  sit half under each leaf;
- spines over uplinks over leaves over the logical switch over bonds over
  servers; the uplink band spans both leaves.

`FabricView.tsx` derives the cables from region kinds: every bond to *each*
leaf, every leaf to every spine. A cable to a leaf that is not forwarding is
drawn dashed. The logical switch is always drawn dashed, because it is not
hardware.

Tour: nine beats, 250 s, signature step `no-bond-goes-down`, pinned to the
trace step labelled "Leaf B reloads; every bond drops to one member".

## When the link between the leaves fails

`GET /api/pair?scenario=vlti-down` and `?scenario=split-brain`, listed by
`GET /api/scenarios` (404 for an unknown id), opened in the UI with
`#scenario=<id>` (optionally `&phase=<name>`). The engine of both is
`backend/app/scenarios.py`; the default upgrade trace is unchanged.

| Scenario | What fails | Outcome at the settled step |
|---|---|---|
| `vlti-down` | interconnect; heartbeat alive | secondary shuts its server ports: one primary, 50%, 0 bonds down |
| `split-brain` | interconnect and heartbeat | two primaries, 100%, 0 bonds down, `pairConsistent` false |

50% is the safe state and 100% the broken one. The design lesson, shown as a
two-option build choice: run the heartbeat on a path that cannot fail with the
interconnect. Failure states add `vltiUp`, `heartbeatUp`, `pairConsistent` and
`leavesClaimingPrimary`. Recovery restores the interconnect first and ends on
the healthy trace's counters.

How it was read (all OS10; SONiC MC-LAG may differ and is not modelled):

- Dell KB 000317732 does **not** describe what happens to the ports when the
  VLTi or the heartbeat fails; it says only that heartbeats handle VLTi failure.
- Secondary shutting its VLT ports, and delay-restore after a VLTi flap: Dell's
  OS10 10.5.0 user guide, through search excerpts only.
- Both links down, both nodes primary: a 2015 blog quoting an older Dell
  Networking VLT reference guide. **Not confirmed for OS10.**
- Assumed: which leaf yields when a split brain heals (leaf B).
- Not modelled: orphan ports, role preemption, any traffic-loss figure.
  Elapsed times are illustrative apart from the 30 s heartbeat and 90 s
  delay-restore.

## When to upgrade, and how long to hold the ports (DCI-378)

`GET /api/plan` and the panel on the use-case page price two things the trace
takes as given: the 90 s delay-restore and the hour. Too short a timer opens
leaf B's ports before its tables are ready and drops the half of the traffic
that hashes to it; too long a timer keeps the rack on leaf A's 2.4 Tb/s. The
cost is convex in the timer and the best one is where
`P(not ready at d) = 2E / (kappa D)`. The trace does not read any of this.

Under the default estimates: 90 s leaves an 8.8% chance of opening early and
2.9 s of expected drop; at the 15:00 peak the best timer is 129 s (7% cheaper
than 90 s); at 03:00 the best timer runs to the 600 s ceiling and the upgrade
costs 0.01 against 23.1 at 90 s. With 90 s at both hours the peak costs 19
times the quiet hour; with each hour's own timer the ratio is about 40,000,
and that figure rests on the tail of the demand estimate. At the peak, 90 s
is the balance point only if a dropped bit is priced at 5.9 waiting bits.

- Dell's (read 2026-12-18 on Dell's InfoHub VLT reference architecture
  article): the 90 s default, what the timer waits for, the advice to raise
  it on a scaled setup, and its example of 150 s. Dell gives no
  synchronisation time and the page gives no permitted range.
- From the engine: 2.4 Tb/s on one leaf and the 335 s the trace spends at
  half capacity besides the timer (both illustrative there).
- Estimates, labelled in the panel: demand by hour, its one-second spread,
  the readiness time (lognormal, median 40 s), the weight of 20 on a dropped
  bit, the 5 to 600 s bounds, the one-hour soak before leaf A.

Derivation, the tables and the differences from the catalog spec:
[`spec_window.md`](spec_window.md). `tools/vlt_window_tables.py` recomputes
every number by a different method and `backend/tests/test_plan.py` compares
the two and checks both by Monte Carlo.

## Sourced, illustrative, unpublished

**Sourced** (Dell's S5448F-ON spec sheet, 2022, unless noted):

- 1RU; 48 × 100 GbE SFP56-DD (2 × 50G PAM4; QSFP28 optics do not work in
  them), 8 × 400 GbE QSFP56-DD, 2 × 10 GbE SFP+; multi-rate support.
- 16 Tb/s full-duplex switch fabric, 2.6 Bpps; 920 W maximum, 250 W typical;
  two hot-swap PSUs (1+1), six fan trays (11+1 rotors); either airflow
  direction; Intel C3758 8-core CPU, 32 GB memory; 256K MAC addresses.
- ONIE; SmartFabric OS10; VLT, Routed VLT, VRRP Active/Active, PFC/ETS/DCBX,
  routable RoCE, OSPF and BGP listed as OS10 features.
- Enterprise SONiC: marked "roadmap" on the 2022 spec sheet; Dell's
  Enterprise SONiC versions article (KB 000181766) and its 2025 SONiC spec
  sheet list the S5448F-ON (seen in search excerpts).
- VLT behaviour, from Dell KB 000317732: the VLTi port channel, heartbeat
  every 30 s over the backup destination, election by lower system MAC and
  non-preemptive, the role not affecting data traffic, the optional
  `vlt-mac` and the port-channel flap without it, same OS10 version on both
  peers.
- From Dell's VLT reference architecture article on dell.com/en-us/infohub,
  **opened and read on 2026-12-18**: delay-restore default of 90 s and the
  secondary holding its VLT port channels down until it expires.
- From Dell's VLT reference architecture guide and upgrade videos, **read
  only through search-result excerpts**: the
  out-of-band management network recommended for the backup link; the
  secondary shutting its VLT ports when the VLTi fails with the heartbeat
  up; "upgrade one switch at a time starting with the secondary"; version
  mismatch acceptable during the upgrade; "always a risk of traffic loss".
- SONiC MC-LAG (Dell KB 000213968, search excerpts): peer link, keepalive
  session that also synchronises state, MC-LAG system MAC, active/standby
  roles; an example output showing delay-restore at 300 s.

**Illustrative** (the twin's choices, labelled in the copy):

- the split of the eight 400 GbE ports: two to the interconnect, six to the
  spines, and so the 2:1 oversubscription and the 2,400 / 4,800 Gb/s figures;
- a rack of 48 dual-homed servers, four of them drawn; two spines;
- every elapsed time except the 90 s delay-restore, including the 300 s
  reload and the "about seven minutes" at half capacity;
- the use cases, which are not named customers.

**Unpublished or not found, and said so in the copy:**

- The switching chip. Dell does not name it. The spec sheet says only that
  the "NPU pipeline is programmable using NPL", which is Broadcom's language;
  the twin does not assert a chip model.
- Any Dell figure for VLT or MC-LAG convergence time, or for reload time.
  None was found, so the twin makes no sub-second claim and counts bonds,
  not frames.
- The default MC-LAG delay-restore in Enterprise SONiC (only an example
  value was found).
- Which OS10 and Enterprise SONiC releases first supported the platform.

**Where research changed the brief.** The suggested idea held. Four details
moved: the 100 GbE ports are SFP56-DD (not QSFP28-family) and will not take
QSFP28 optics; Dell does not publish the ASIC, so the twin does not name
one; Dell's order is secondary first, so the trace reloads leaf B and the
primary never changes (the role swap happens only when leaf A's turn comes,
and is described, not traced); and delay-restore means the half-capacity
window is longer than the reload, which became its own step. The hero
counter is deliberately "bonds down" and not "packets lost", because Dell
itself warns of traffic loss during a VLT upgrade.

**Sources that could not be opened:**

- Dell's spec sheet PDF on dell.com was not located; the copy read is Dell's
  2022 PDF as hosted by a reseller (netsolutionworks.com, redirecting to
  cdn.blueally.com).
- `infohub.delltechnologies.com` VLT reference architecture guide pages
  (best practices, graceful LACP, delay-restore) redirect to a Dell InfoHub
  landing page; read through search excerpts only.
- Dell support videos on upgrading OS10 in VLT; search excerpts only.
- Dell KB 000213968 and KB 000181766; search excerpts only.
- The VxRail OS10 switch configuration guide on InfoHub; title seen only.
- xbyte.com (403) and expresscomputersystems.com (429) reseller listings.
- No Dell S5448F-ON product page or launch press release was opened.

## Photos

None. Wikimedia Commons was searched on 2026-11-27 by product name, product family and part type. One candidate was read and declined; `images.json` records which and why. Nothing else openly licensed shows this product, so the tour keeps the schematic.
