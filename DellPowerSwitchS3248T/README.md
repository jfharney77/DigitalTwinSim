# DellPowerSwitchS3248T

A digital twin of the **Dell PowerSwitch S3248T-ON** as the out-of-band
management switch for a row of racks (catalog item DCI-262).

**The one idea: a management network is sized by ports and by what it
survives, not by bandwidth.** Dell's port speeds add to 288 Gb/s, half its
576 Gb/s full-duplex fabric figure, and the two uplinks alone carry 200, so
the 48 copper ports can never fill them. What runs out is the ports: three
racks at 13 management ports use 39 of 48. What matters next is survival:
every iDRAC still answers while the data fabric is down, and one 550 W supply
carries the 212 W maximum at 38.5%.

## Start it

```bash
scripts/dev.sh DellPowerSwitchS3248T        # backend :8169, frontend :5342
```

| Page | Hash | What it shows |
|---|---|---|
| Management network | (none), `#step=N`, `#phase=<name>`, `#scenario=second-bmc-port` | The nine-step trace on the row map, the counters, and the ports card |
| Inside the row | `#anatomy` | The map, Dell's figures with their pages, and the open questions |
| Components & options | `#components` | The switch, supplies, airflow, OS and the two ways to cable a rack |
| Use cases | `#usecases` | Two illustrative build sheets |
| Guided tour | `#tour`, `#tour/<step id>` | Seven narrated beats; signature step `reachable-when-the-fabric-is-dark` |

API: `GET /api/oob` (the trace; `?scenario=second-bmc-port`, 404 for an
unknown id), `GET /api/scenarios`, `/api/anatomy`, `/api/catalog`,
`/api/usecases`, `/api/tour`, `/api/levels`, `/api/health`. Every content
route takes `?level=1..5`.

## The trace

`off` → `power` (AC on one cord, the network OS boots) → `redundant` (second
supply) → `endpoints` (39 copper ports link) → `uplinks` (both 100 GbE
uplinks reach the management core) → `fabric-down` (the data fabric stops in
rack 2; every iDRAC still answers) → `supply-pull` (one supply carries the
switch) → `port-fail` (a copper port fails, one PDU goes dark) → `steady`
(its cable moves to a spare port).

## Invariants (pytest)

- The port sum is 48 × 1 + 4 × 10 + 2 × 100 = 288 Gb/s, and twice it is
  Dell's 576 Gb/s exactly.
- 288 Gb/s of 64-byte frames is 428.6 Mpps: under the product page's 800
  Mpps, over the comparison page's 400 Mpps (line rate only from 70-byte
  frames).
- Copper against uplink is 48 / 200 = 0.24; one uplink alone exceeds all the
  copper. For any rack contents, the used copper stays under the uplinks and
  the spare ports are fewer than one more rack.
- One supply at Dell's maximum is 212 / 550 = 38.5%; two are 19.3% each.
  `supplyLoadPct` never passes 100 and the switch stays up through the pull.
- `portsUsed + portsFailed + portsFree = 48` on every step.
- `endpointsReachable` does not drop while `fabricDown` is true, and
  `idracsCutOff` is 0 on every step of both builds; the in-band comparison
  loses 8.
- A port failure costs one single-homed endpoint, then one spare port.
- 13 ports a rack gives 3 racks (39 used, 9 spare); 21 gives 2 (42, 6).
- The default trace is unchanged by the scenario; engine, budget, scenarios
  and tour modules are pure (AST-checked).
- The tour's signature step pins the `fabric-down` trace step by label.

## Sourced, illustrative, not found

**Read on 2026-12-19** (plain requests to dell.com; `sources.json`):

- Dell's S3248T-ON product page: the port counts, 576 Gbps (full duplex),
  800 Mpps, 212 W maximum, 349.06 BTU/hr, the 550 W supplies and both airflow
  directions, "80% or better" efficiency, 100–240 VAC, 0–45 °C, 8–90% RH,
  43.5 × 434 × 400 mm, 6.99 kg, Enterprise SONiC or SmartFabric OS10, Contact
  Sales (no price).
- Dell's data-centre switches comparison page: Trident3-X3, 288 Gbps, 400
  Mpps, 8 MB, 2.38 µs.
- Dell's blog of 16 October 2024: the out-of-band role in GenAI fabrics,
  "dual internal hot-swappable 80PLUS Platinum certified power supplies",
  Enterprise SONiC 4.4. The map's year (2024) is this blog's date.

**Where Dell's pages disagree** (shown side by side, none chosen; the map
page lists them as open questions):

- 576 Gbps and 800 Mpps (product page) against 288 Gbps and 400 Mpps
  (comparison page).
- 212 W maximum against 349.06 BTU/hr maximum on the same page (212 W is
  723.4 BTU/hr; 349.06 BTU/hr is 102.3 W). The supply load uses 212 W.
- "80% or better" (product page) against 80 PLUS Platinum (blog), and the
  second supply listed as an option that "adds redundancy" (product page)
  against "comes equipped with dual" supplies (blog).

**Illustrative, and labelled so in the UI:** what a rack holds (8 servers, 2
data-fabric switches, 2 PDUs, 1 controller; an input on the ports card), the
second management port, three racks in a row, the fault in the data fabric
and which rack it hits, which port fails, even load sharing between two
supplies, the layout of the map, and every elapsed time. The supply load is
Dell's maximum draw, a worst case and not a measurement.

**Not found, and not modelled:** typical power, fan count, MAC table size,
stacking. Dell's S3248T-ON spec sheet refused this project's request (HTTP
403) and nothing is taken from it. No trace step carries a measured wattage
and the map draws no fans.

## Layout

- `backend/app/budget.py` — constants with their sources and the arithmetic.
- `backend/app/engine.py` — the trace and the arithmetic block.
- `backend/app/scenarios.py` — the `second-bmc-port` build.
- `backend/app/anatomy.py`, `catalog.py`, `usecases.py`, `tour.py`, `viz.py`.
- `frontend/src/ports.ts` — pure helpers (cage layout, rack planner), tested
  with `npm test`.
- `frontend/src/components/FabricView.tsx` — the map; `PortsCard.tsx` — the
  rack planner and Dell's figures.
