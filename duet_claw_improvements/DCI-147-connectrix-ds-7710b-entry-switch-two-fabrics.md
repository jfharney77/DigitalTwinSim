# DCI-147 Connectrix DS-7710B twin: an 8-to-24-port 64G Fibre Channel switch in 1U, where ports are a licence, the box has one power-and-fan unit by Dell's own page, and redundancy has to come from a second switch and a second fabric

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** L
- **Added:** 2026-12-09

## Summary

A new twin, `DellConnectrixDS7710B/`, for the **Dell Connectrix DS-7710B
Fibre Channel Switch**: the smallest Gen 7 (64G) switch in Dell's
Connectrix B-Series, a 1U box sold with 8 ports enabled and grown in
kits of 8 to 24. It is the SAN switch for a small site: two to a dozen
hosts and one or two arrays.

The repo's only Fibre Channel twin is `DellConnectrixDCX7/`, the 384-port
director, whose redundancy is inside the chassis (two core routing
blades, two control processors). The DS-7710B is the other end of the
family and teaches the opposite design: **the switch is not redundant,
the SAN is.** Every host and every array has one port on fabric A and
one on fabric B, two separate switches that never talk to each other,
and host multipathing chooses between them.

The one idea, as three builds the twin steps through:

| Build | Switches | Ports a host loses when one switch fails | Paths left per LUN |
|---|---|---|---|
| One DS-7710B, every host dual-cabled to it | 1 | both | 0 (outage) |
| Two DS-7710Bs, one fabric each (A and B) | 2 | one | 1 of 2 |
| Two DS-7710Bs cross-linked by an ISL into one fabric | 2 | one | 1 of 2, but one zoning mistake or fabric event now reaches both |

The second idea is the licence: ports 9 to 24 are cabled and lit only
when a Ports on Demand kit enables them, 8 at a time. The twin's trace
adds a ninth host and shows the port refusing to come up until a kit is
applied, with `portsLicensed` and `portsCabled` as two counters.

## Product facts (confirmed 2026-12-09)

From Dell's US product page, "Connectrix DS-7710B Fibre Channel Switch"
(dell.com, page metadata "Last Refreshed on 12/08/2026", read
2026-12-09 from a stored copy retrieved 2026-12-08), and the Canada page
(same product, same figures, Contact Sales):

- Ports: base of 8 enabled, maximum 24, "8 – 24 ports"; each Ports on
  Demand kit enables 8 more, at 32G or 64G.
- Speeds: auto-sensing 8, 16, 32 and 64 Gbps; line rates 8.5, 14.025,
  28.05 and 57.8 Gb/s full duplex per port.
- 1U; about 428.8 × 42.9 × 306.6 mm; 4.24 kg.
- Power and cooling: the body says "a single integrated power and fan
  unit", hot-swappable, rear-to-front airflow; the heading says "Three
  integrated fans". Redundancy is not stated. Input 100 to 240 VAC,
  50 to 60 Hz. No maximum wattage on the page.
- Operating 0 to 40 °C; storage −40 to 70 °C.
- Management with SANnav; hardware zoning with ACLs; user-defined RBAC.
- No price; the only purchase action is Contact Sales.
- The page's metadata says "8- to 32-ports" and "32Gb/s" while the body
  says 8 to 24 ports and up to 64 Gbps. The twin uses the body and shows
  the metadata figure as an open question.

From the family spec sheet "Connectrix B-Series DS-7700B Switches"
(Dell H18424.7, no date, read 2026-12-09), which covers the larger
DS-7720B and DS-7730B, not the DS-7710B: Gen 7 locally switched latency
460 ns including FEC, 24K frame buffers per switching ASIC, BB credit
recovery as a fabric service, 0 to 40 °C. The twin may quote these only
as family figures, labelled so, until a DS-7710B sheet is found.

## Motivation

- The repo models one SAN product, a director. Most Dell SAN buyers
  start with an edge switch, and the most common SAN design mistake,
  treating two cables into one switch as redundancy, cannot be shown on
  a director.
- Dell's own page leaves the power-and-fan redundancy unstated and
  contradicts itself on fans; a twin that shows the answer does not
  matter if the SAN is built as two fabrics is a better lesson than one
  that guesses.
- It is a real, current dell.com product (page refreshed 12/08/2026)
  that appears nowhere on `main`, `add-ai-factory-twins` or in this
  catalog ("DS-77" has no match on either branch).

## Current state

- `DellConnectrixDCX7/` (on `add-ai-factory-twins`): engine with
  `zoned`, `visible_targets`, `deliver`, `transmit`, the 12-phase trace
  `off → … → steady`, three hosts and two array ports on one fabric.
  Its zoning and credit functions are what this twin should reuse.
- `scripts/new_twin.py` scaffolds a twin in the repo's standard layout.
- No twin models dual fabrics, host multipathing or port licensing.

## Proposed design

`DellConnectrixDS7710B/` scaffolded with `scripts/new_twin.py`, engine
`backend/app/engine.py` (pure, AST-checked like the others):

- Data: `Switch(id, fabric, ports_licensed, ports_cabled, unit_ok)`,
  `Port(switch, n, device, licensed, online)`, `Path(host, lun, switch)`.
- Functions with tests:
  - `port_online(port)`: cabled, licensed and the switch's unit is up.
  - `paths_up(host, lun, switches)`: count of online paths; multipathing
    keeps I/O flowing while it is at least 1.
  - `outage(build, failed_switch)`: hosts with 0 paths.
  - `pod_needed(devices)`: kits to apply, `ceil(max(0, devices − 8) / 8)`,
    capped at 2.
- Trace phases: `off → boot → login → zoning → io → grow → pod → io2 →
  unitfail → failover → steady`, on the two-fabric build. `grow` adds a
  ninth host whose port stays offline until `pod`. `unitfail` fails
  fabric A's switch (the twin's reading: one power-and-fan unit, so the
  switch stops); `failover` shows every host on its B path, I/O
  continuing at half the path count.
- Hero counter `hostsWithoutAPath`, which exists to be 0 on the
  two-fabric build. The counterfactual field `hostsWithoutAPathOneSwitch`
  runs the same failure on the single-switch build and reads the full
  host count.
- Map `SanView`: two switch faceplates with 24 port cells each (8 bright,
  16 dim behind a "Ports on Demand" bar), hosts and arrays with two
  cables each, fabric A and B in two colours.
- Catalog page: the 8-, 16- and 24-port builds, the four speeds, both
  airflow statements and the open questions.

## Implementation steps

1. Ask Dell for, or find, a DS-7710B hardware installation guide or spec
   sheet: confirm whether the power-and-fan unit is one FRU or two,
   maximum watts, and whether the 64G ports need 64G optics bought
   separately. Record each answer in `sources.json`.
2. Scaffold with `scripts/new_twin.py`; copy `zoned` and `transmit`
   from DCX7 into `twinkit` if DCI-110's pattern for shared types has
   landed, otherwise import from DCX7's module path as the other
   neighbours do.
3. Write `engine.py` functions and their tests first (the three-build
   table above pinned, `pod_needed` for 8, 9, 16, 17, 24 and 25 devices).
4. Build the trace, `SanView`, counters, catalog, use cases and tour.
5. README with the open questions and both Dell statements quoted.

## Acceptance criteria

- `hostsWithoutAPath` is 0 on every step of the two-fabric trace and
  equals the host count in the single-switch counterfactual at
  `unitfail`.
- The ninth host's port is offline until `pod` and online after it.
- Every product figure in the twin cites the dell.com page or H18424.7
  and says which; the 8-to-32 and three-fans statements appear as open
  questions, not as facts.
- The twin's tests, build and smoke pass.

## Effort estimate

L (1 to 2 days). A new twin from the scaffold with a small engine (four
functions, one trace of eleven steps), one new map, the usual catalog,
use-case and tour pages, and a source hunt for the power unit.

## Risks

- Dell's page contradicts itself on fans and port maximum; if the
  hardware guide says the unit is redundant, the `unitfail` step becomes
  "both units fail" or a cable pull, and the lesson stays the same.
- Real multipathing adds path-failover timers and queue behaviour the
  twin does not model; the step's prose says so.
- Optics and licence prices are not on the page; the twin shows none.

## Status history

- 2026-12-09: Proposed (04:00 ET slot).
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
