# TI-113 DellPowerEdgeR7725xd: with two copies kept on different nodes, a node takes writes at half the rate it serves reads
- **Category:** Intelligence
- **Priority:** P2
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
The twin's trace is read-only, so the 800 GbE looks like a single 100 GB/s limit.
In software-defined storage a write also has to reach a second node. In a
balanced cluster that shares one network for clients and replicas, each node
receives W from clients and W of peers' copies, so 2W fits in 100 GB/s and W is
50 GB/s: half the read ceiling, with drive write bandwidth mostly idle. It is the
figure a buyer sizing ingest needs.

## Current state
- `DellPowerEdgeR7725xd/backend/app/bandwidth.py`: read-side functions only
  (drive side, Gen5 link, wire, degraded read, local rebuild).
- `engine.py`: `simulate(rebuild_mode)`; `BandwidthState` has one `wireGbps` and
  no direction and no client writes. The wire is treated as one number.

## Proposed design
- `bandwidth.py`: `write_ceiling_gbps(wire, copies, shared_network)` and, for an
  erasure code spread across nodes, the same with a factor `(k+m)/k`.
- A third scenario `ingest` with phases `idle -> write-burst -> wire-full ->
  steady`, carrying `wireInGbps`, `wireOutGbps`, `clientWriteGbps`,
  `replicaGbps`, `driveWriteGbps`.
- A control: copies 2 or 3, and "separate replica network".
- UI: two arrows on the NIC regions, one per direction, each with its fill.
- Existing two scenarios byte-identical.

## Implementation steps
1. Read one software-defined storage product Dell names for this server for its
   protection scheme and write path (does the primary forward, or the client).
2. Model that path; if clients write both copies themselves, the node-side
   halving still holds (each node takes in 2W/2 per client byte across the pair)
   and the copy must be rewritten to match.
3. Scenario, presets, golden digests, UI, tests.

## Acceptance criteria
- Two copies, shared network: client write ceiling 50 GB/s; three copies: 33.3.
- With a separate replica network of equal size: 100 GB/s for two copies.
- `wireInGbps` and `wireOutGbps` never exceed 100.
- Drive write bandwidth used is stated against a sourced or flagged per-drive
  write rate.

## Sources to confirm
Which storage software and its write path (not read). Per-drive sequential write
rate (estimate unless read from Micron). The 800 GbE figure is the twin's
existing one. The two-copy arithmetic assumes writes spread evenly over nodes.

## Risks
The lesson depends on the software's data path. Word it as "two copies over the
same network" and do not attribute a scheme to a named product until step 1.
