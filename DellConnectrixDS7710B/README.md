# DellConnectrixDS7710B — the switch is not redundant, the SAN is

## What's missing

Registered as `partial` by `scripts/new_twin.py`; the twin itself is built to DCI-147's acceptance list. Before the status moves to `built`: flip it in `scripts/gen_components.py`, add a `budgets.json` row (`scripts/check_budgets.py --update DellConnectrixDS7710B`), add the signature id to the root CLAUDE.md, and run `npm install` at the repository root so the lockfile learns the workspace. Spec step 1 (find a DS-7710B hardware installation guide: one power-and-fan FRU or two, maximum watts, whether 64G optics are separate) was not done: the family spec sheet refused and no guide was opened.

A digital twin of two **Dell Connectrix DS-7710B** Fibre Channel switches
built as a two-fabric SAN. The DS-7710B is the entry Gen 7 (64G) switch in
Dell's Connectrix B-Series: 1U, sold with 8 ports enabled and grown in Ports
on Demand kits of 8 to 24. (Catalog item DCI-147.)

## The one idea

The repo's other Fibre Channel twin, `DellConnectrixDCX7/`, is a director
whose redundancy is inside the chassis. This one teaches the opposite
design: **the switch is not redundant, the SAN is.** Fabric A and fabric B
are two switches that never talk to each other; every host and every array
has one port on each; host multipathing chooses between them.

| Build | Switches | Ports a host loses when one switch fails | Paths left per LUN | Hosts pathless on a switch failure | on a fabric event |
|---|---|---|---|---|---|
| One DS-7710B, every host dual-cabled to it | 1 | both | 0 | 7 | 7 |
| Two DS-7710Bs, one fabric each (the trace) | 2 | one | 1 of 2 | 0 | 0 |
| Two DS-7710Bs joined by an ISL into one fabric | 2 | one | 1 of 2 | 0 | 7 |

The table is computed by the engine (`outage`, `fabric_event_outage`) and
served in the trace's `arithmetic.builds`.

- **Hero counter:** `hostsWithoutAPath`, which exists to be 0, beside
  `hostsWithoutAPathOneSwitch`: the same hosts with both cables in one
  switch, the one whose unit fails. It reads 7 at `unitfail`.
- **The licence:** ports 9-24 are present and dark until a kit enables
  them. `portsCabled` and `portsLicensed` are two counters; the seventh
  host, the ninth device on each switch, waits at `grow` and comes up at
  `pod`.

## Run

```
scripts/dev.sh DellConnectrixDS7710B    # backend :8130, frontend :5303
```

- Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
- Frontend build: `cd frontend && npm run build`
- Trace: `GET /api/fabric`, with an `arithmetic` block (licence constants,
  the port map, the three-build table).
- Pages: the trace (`/`), `#anatomy`, `#components`, `#usecases`, `#tour`
  and `#tour/<stepId>`; `#phase=<name>` and `#step=N` open the trace at a
  step.

## The trace

Phases, one step each, on the two-fabric build: `off → boot → login →
zoning → io → grow → pod → io2 → unitfail → failover → steady` (11 steps).

Engine data and functions (`backend/app/engine.py`, pure):
`Switch(id, fabric, ports_licensed, ports_cabled, unit_ok)`,
`Port(switch, n, device)`, `Path(host, lun, switch)`;
`port_online(port, switch)` (cabled, licensed, unit up);
`paths_up(host, switches)`; `outage(build, failed_switch)`;
`pod_needed(devices)` = ceil(max(0, devices − 8) / 8), capped at 2.

Invariants (`backend/tests/test_engine.py`):

- `hostsWithoutAPath == 0` on every step; at `unitfail` and `failover`
  switch A is really down (no port online on it) and every host has exactly
  one path.
- `hostsWithoutAPathOneSwitch` equals the hosts in service while switch A is
  down (7 at `unitfail`), 0 otherwise.
- Port 9 is offline on both switches until `pod` and online after it
  whenever its switch is up; `pod_needed` is pinned for 8, 9, 16, 17, 24
  and 25 devices.
- `portsLicensed == 8 + 8 × kits`, `podNeeded == pod_needed(portsCabled)`,
  and no online port is past either count.
- Logins, paths and fewest paths per LUN follow from the ports online.
- Each fabric is zoned on its own (6 zones on each, then 7).
- The wait for the repair (`failover`) is the unique longest stage; shared
  invariants via `twinkit.testing`.

Tour: eight beats, 200 s. Signature step `the-san-is-redundant`, pinned to
the trace step labelled "Switch A's power-and-fan unit fails, and switch A
stops". The question on the beat before it asks how many of the seven hosts
lose their storage.

## When it goes wrong: zoned on one fabric only

`#scenario=half-zoned` (`GET /api/fabric?scenario=half-zoned`, listed by
`GET /api/scenarios`, 404 for any other id). Host 7 arrives and its zone is
entered on fabric A and missed on fabric B. Phases: `off → boot → login →
zoning → io → grow → pod → io2 → unitfail → hostdown → zonefix → failover →
steady` (13 steps; the first six are the default trace's own).

| Step | Hosts without a path | Fewest paths per LUN | Zones configured, A / B |
|---|---|---|---|
| `pod`, `io2` | 0 | 1 | 7 / 6 |
| `unitfail`, `hostdown` | 1 | 0 | 7 / 6 |
| `zonefix`, `failover` | 0 | 1 | 7 / 7 |
| `steady` | 0 | 2 | 7 / 7 |

The page adds a path check table, one row per host and one column per fabric,
from `scenarios.path_checks`: `path`, `switch down` (zoned, switch not
running) or `no path`. From `pod` to `hostdown` its one `no path` cell is
(host-7, fabric B). Zoning is a set of `(host, switch)` pairs
(`engine.paths_up(..., zones=...)`); the default trace passes none, meaning
every pair. `zonesA` / `zonesB` count zones in force on a running switch (0
on a stopped one, as in the default trace); `zonesConfiguredA` / `B` count
each switch's zone database and exist only in the scenario.

A missed cable or an array that does not present the LUN on fabric B would
leave the same hole; only the zone is modelled. The mistake and its timings
are illustrative, and no multipath message is named, since how a single-path
LUN is reported depends on the host OS. The guided tour plays the default
trace only.

## Sourced, read as, illustrative

**Sourced** (Dell's US DS-7710B product page, read 2026-12-10 through
ordinary access): "8 – 24 ports"; "Base configuration: 8 ports enabled out
of the box"; Ports on Demand kits each enable 8 more at 32G or 64G;
auto-sensing 8/16/32/64 Gbps; line rates 8.5, 14.025, 28.05 and 57.8 Gb/s
full duplex; "a single integrated power and fan unit with hot-swappable
rear-to-front airflow cooling", 100–240 VAC 50–60 Hz; 1U, about 428.8 × 42.9
× 306.6 mm, 4.24 kg; 0 to 40 °C operating, −40 to 70 °C storage; SANnav;
hardware zoning with ACLs; user-defined RBAC; no price (Contact Sales).

**The twin's reading:** one unit whose failure stops the switch. The page
heads the section "Three integrated fans" and states no redundancy. If a
hardware guide shows two units, `unitfail` becomes "both units fail" or a
cable pull, and the lesson stays the same.

**Illustrative:** seven hosts and two arrays, the cabling order (arrays on
ports 1-2, hosts on 3-9), which array holds each host's LUN,
single-initiator zoning, the repair at `steady`, and every elapsed time.
Multipathing is modelled as a path count; real failover timers and queueing
are not. The anatomy's `year` field (2026) is the year of the page read, not
a launch date, and is not shown in the UI.

**Open questions, on the anatomy page and not resolved:**

- One power-and-fan unit (body) or "Three integrated fans" (heading)?
  Redundancy unstated.
- 8 to 24 ports at up to 64 Gb/s (body) against "8- to 32-ports" and
  "32Gb/s" in the page metadata as recorded in the DCI-147 spec; this
  project's read did not show the metadata. The twin uses the body.
- The DS-7700B family sheet (H18424) covers the DS-7720B and DS-7730B, and
  refused this project's request (403, 2026-12-10). Its 460 ns latency and
  24K frame buffers are therefore not used, even as family figures.

**Not found:** maximum wattage, optics included or not, kit and switch
prices.

## Photos

None. The map photo slot holds a schematic drawn for this project
(`frontend/public/ds7710b-two-fabrics.svg`), credited as such.
