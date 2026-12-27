# DCI-392 Dell PowerSwitch S5224F-ON twin: a 1U top-of-rack switch with 24 × 25 GbE down and only four 100 GbE ports up, so 1.5 : 1 alone becomes 3 : 1 the moment two of the four carry the VLT interconnect, 32 MB of shared buffer is about 0.43 ms per server port, and Dell lists 200 W typical against 455 W maximum

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** L
- **Added:** 2026-12-17

## Summary

The S5224F-ON is the small member of Dell's S5200 family: 24 SFP28
(25 GbE) server ports and 4 QSFP28 (100 GbE) ports in 1U. The repo models
the big leaf (`DellPowerSwitchS5448F`, 48 × 25 GbE with 400 GbE uplinks,
eight of them, two spent on the VLT interconnect) and campus and data
centre switches around it, but nothing the size of a 24-server rack.
On this switch the arithmetic that is comfortable on the S5448F becomes
the design decision: there are only four uplink ports, so every port
given to the VLT interconnect is a quarter of the rack's way out.

This twin teaches one idea: **on a small top-of-rack switch the uplink
count, not the speed, sets the rack's oversubscription, and redundancy
is paid for out of it.**

## Product confirmation

- dell.com US product page "PowerSwitch S5224F-ON" (`/en-us/shop/ipovw/
  networking-s5224f-on`), read 2026-12-17: listed, Contact Sales (no
  price, no Add to Cart), "25GbE top-of-rack switch", 1RU fixed ports,
  100 to 240 VAC, 0 to 45 °C, performance listed as 1.42 Bpps.
- dell.com Canada S-series 25/100GbE overview page, read 2026-12-17:
  lists S5212F-ON, S5224F-ON (1RU, 954 Mpps), S5232F-ON, S5248F-ON and
  S5296F-ON, Contact Sales.
- Dell Technologies "Dell EMC Networking S5200-ON" specification sheet
  (delltechnologies.com asset, read 2026-12-17), S5224F-ON column:
  24 × SFP28 and 4 × QSFP28; switching capacity 1.08 Tbps; forwarding
  720 Mpps; 32 MB packet buffer; latency 881 ns; 2 AC PSUs; 4 fan
  modules, either airflow direction (I/O panel to PSU or PSU to I/O
  panel); typical power 200 W, maximum 455 W; maximum current 4.2 A at
  110 VAC, 2.1 A at 220 VAC; maximum thermal output 1,552 BTU/h; 8 GB
  CPU memory, 32 GB SSD.
- **Conflicts to carry, not resolve:** the forwarding rate reads 720 Mpps
  (spec sheet), 954 Mpps (Canada overview) and 1.42 Bpps (US product
  page). The twin shows the spec sheet's figure and lists the others
  with their sources. The 1.08 Tbps capacity is more than the ports add
  up to one way (24 × 25 + 4 × 100 = 1,000 Gb/s); the twin states the
  port sum and labels 1.08 Tbps as Dell's figure.
- Consistency check that does hold: 455 W × 3.412 BTU/h per W = 1,552
  BTU/h, the sheet's own thermal figure.

## The model

Let `D = 24 × 25 = 600 Gb/s` of server-facing capacity and `U = 4 × 100
= 400 Gb/s` of 100 GbE ports.

| Build | Uplink to spines | Oversubscription `D / up` |
|---|---|---|
| One switch, all four ports up | 400 Gb/s | **1.5 : 1** |
| VLT pair, VLTi on 2 × 100 GbE per switch | 200 Gb/s per switch | **3.0 : 1** |
| VLT pair, VLTi on 1 × 100 GbE per switch | 300 Gb/s | 2.0 : 1 (single interconnect link) |
| VLT pair, VLTi on 2 × 25 GbE server ports | 400 Gb/s, 22 servers | 550 / 400 = 1.375 : 1, two fewer servers per switch |
| VLT pair, one switch reloading | 200 Gb/s for the whole rack (VLTi idle) | dual-homed servers at half bandwidth, 3.0 : 1 on the survivor |

The VLTi choice is the lesson: the S5448F twin spends two of its eight
400 GbE ports on the interconnect and keeps six for the spines (a
quarter of its uplink ports); here the same two ports are half.

Buffer per port: `32 MB / 24 = 1.33 MB`, which drains a 25 GbE port in
`1.33e6 × 8 / 25e9 = 0.43 ms`, or absorbs a burst from four uplinks
into one server port (400 into 25 Gb/s, net fill 375 Gb/s) for
`1.33e6 × 8 / 375e9 = 28 µs` if each port were held to its share. The
twin explains that the buffer is shared (so one hot port can take more)
and points to PhysicsFabric's dynamic-threshold item (DCI-139) rather
than re-deriving it.

Power: 200 W typical, 455 W maximum, from the sheet; the difference is
optics, fans at full speed and worst-case traffic, which the sheet does
not split. The twin draws the two figures as a band, with the current at
110 and 220 VAC, and does not invent a per-optic wattage.

## Motivation

- Small racks (edge rooms, a 24-node VxRail or PowerFlex block, a lab)
  use this size of switch, and the repo's VxRail and PowerFlex twins
  already draw small racks with no switch of their size.
- The VLTi trade-off is the most common design question for a pair of
  small ToRs and is invisible on the existing S5448F twin because it
  has ports to spare.

## Current state

- `add-ai-factory-twins` at `5f368ec`: `DellPowerSwitchS5448F` (VLT pair
  and upgrade trace; its engine docstring says the split of eight
  400 GbE ports into two for the interconnect and six for spines is
  illustrative), `DellPowerSwitchE3200`, `DellPowerSwitchSN6000`,
  `DellPowerSwitchSN6600`, `DellPowerSwitchZ9964F`, PhysicsFabric.
  "S5224F" appears nowhere on either branch (`git grep -i` on both).
- Catalog: DCI-142 (S5212F-ON, half-width), DCI-232 (S5232F-ON spine),
  DCI-262 (S3248T-ON), DCI-382 (N2248PX-ON), DCI-387 (Z9432F-ON). The
  S5296F-ON was considered in an earlier slot and dropped for lack of
  figures; none of these is the 24-port model.

## Proposed design

- `scripts/new_twin.py DellPowerSwitchS5224F --template
  DellPowerSwitchS5448F`, so the VLT pair, bond and delay-restore logic
  come from the existing twin.
- `backend/app/budget.py` (pure): `oversub(servers, server_gbps,
  uplinks, uplink_gbps, vlti_ports, vlti_on)` returning down, up and the
  ratio; `buffer_per_port_ms(buffer_mb, ports, gbps)`; `power_band()`
  returning the sheet's typical, maximum and currents. Every constant
  carries its source.
- Scenario fields: `vlti_on` (`"100g"`, `"25g"`, `"none"`),
  `vlti_ports` (1 or 2), `servers` (up to 24), `pair` (bool).
- Trace: the S5448F story (form VLT, bond, upgrade one switch, return)
  with `uplinkGbps`, `oversub` and `serverGbpsAvailable` per step, so
  the reload step shows the rack at half bandwidth and 3 : 1.
- Frontend: reuse `FabricView`; add a four-port uplink strip on each
  switch, each port coloured by role (spine, VLTi, unused), and a ratio
  badge. A small table on the catalog page lists the five builds above.

## Implementation steps

1. Re-read the spec sheet live and the OS10 VLT configuration guide for
   the VLTi port rules (minimum links, whether 25 GbE ports are
   allowed) and cite them; until then the 25 GbE VLTi row is marked
   "to confirm".
2. Scaffold with `new_twin.py`; write `budget.py` with tests pinning
   600 / 400 Gb/s, 1.5, 3.0, 2.0 and 1.375 : 1, 1.33 MB and 0.43 ms,
   455 W = 1,552 BTU/h and 4.2 / 2.1 A.
3. Adapt the trace and presets (`one-switch`, `vlt-pair-100g`,
   `vlt-pair-25g`, `upgrade-one`).
4. Add the uplink strip and the builds table; write `sources.json`
   with the three Dell pages and the conflict note.

## Acceptance criteria

- Every number on the page comes from `budget.py` or a cited constant.
- The three forwarding-rate figures are shown with their sources, and
  the twin does not pick one silently.
- The reload step shows half the rack's bandwidth and no bond down for
  dual-homed servers, as in the S5448F twin.
- Twin checks (`tools/check_twins.py`) and golden traces pass.

## Effort estimate

L (1 to 2 days): a new twin from a close template, one pure budget
module with tests, a trace adapted from the S5448F's, a frontend strip
and the usual sources, tour and catalog pages.

## Risks

- VLTi port rules differ by OS10 release; the twin cites the guide it
  read and says which release.
- The overview pages call the product "Contact Sales"; if it leaves
  dell.com, `status_watch.json` gets an entry.

## Status history

- 2026-12-17: Proposed (catalog run, 08:00 ET slot, started from the
  channel). Product confirmed on dell.com (US product page and Canada
  S-series overview) and Dell's S5200-ON specification sheet, all read
  2026-12-17.
- 2026-12-27: Approved by John ("Yes, update the catalog", 11:29 UTC, in answer
  to a question about approving DCI-351 to DCI-406).
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
