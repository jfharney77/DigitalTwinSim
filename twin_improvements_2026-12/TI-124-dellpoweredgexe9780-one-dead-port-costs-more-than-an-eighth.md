# TI-124 DellPowerEdgeXE9780: one dead on-board port can halve a collective's cross-server speed, and no slot card can stand in
- **Category:** Scenario
- **Priority:** P2
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
The twin names the cost of moving the NICs onto the GPU board in prose. Show it.
If GPU 5's port goes down and its traffic is handed over NVLink to GPU 6's NIC,
that port now carries two shares while the others wait: with a fixed split the
cross-server phase takes twice as long, not 8/7. Only a library that re-splits
the payload over seven ports gets back to 8/7.

## Current state
- `DellPowerEdgeXE9780/backend/app/engine.py`: `fabric_path()` gives each GPU
  exactly one road (GPU, SuperNIC, cage); `gpuFabricPortsUp` is 0 or 8; no
  scenario.
- DCI-156 draws the eight roads and air; it has no fault state.

## Proposed design
- Scenario `port-down`: `ready -> link-lost -> rerouted -> repaired`.
- Pure `cross_time_factor(ports_up, split)`: `fixed` gives the shares on the
  busiest port (2.0 while each dead port, up to four, has a different live
  neighbour), `even` gives 8 / ports_up.
- Counters: `gpuFabricPortsUp` 7, `sharesOnBusiestPort`, `crossTimeFactor`,
  `pcieSlotsUsedForGpuNetworking` still 0.
- Map: the dead road goes grey; a dashed NVLink detour to the neighbour's NIC.
- Two repair rows, stated as far as sourced: a cable or optic (external) against
  a SuperNIC (GPU tray).
- `GET /api/poweron?scenario=port-down`; default unchanged.

## Implementation steps
1. Read NVIDIA's collective library documentation for behaviour on a failed
   interface: does a running job fail, restart, or rebalance.
2. If a running job aborts, add an `aborted` step before `rerouted`.
3. Scenario, digests, map state, tests, smoke entry.

## Acceptance criteria
- Fixed split with one dead port: factor 2.0; even split: 1.14.
- `slots_on_gpu_fabric_paths` is 0 in every step.
- The NVLink domain stays 8 throughout.
- Default digest unchanged.

## Sources to confirm
Library failover behaviour and the service procedure for a SuperNIC fault (the
README says no manual was opened). The factor is a bandwidth bound that ignores
latency and the NVLink hop, which is far faster than a port.

## Risks
The same detour could be drawn on a card-based server; the difference here is
only that no spare slot NIC is on a GPU's path. Say that, and do not imply the
XE9680 survives a dead NIC for free.
