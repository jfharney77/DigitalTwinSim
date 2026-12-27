# TI-105 DellPowerEdgeR760xa: two bridged pairs speed up a flat four-card ring by nothing, and a pair-first exchange by about two times

- **Category:** Intelligence
- **Priority:** P2
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
The twin counts which card pairs cross sockets and says the bridge never removes one. It does not say what that does to a job.
Timing one gradient exchange shows that the bridge is worth nothing to a naive ring and a lot to a topology-aware one.

## Current state
`DellPowerEdgeR760xa/backend/app/builds.py` `peers()` returns total, cross-socket and bridged pairs (4 of 6 cross; 2 bridged in
`dw4-bridge`). The engine serves `peer_bytes_cross_socket`. DCI-167 states "Counted, not timed".

## Proposed design
Engine: pure `exchange_time(build, bytes, algorithm)` with two link rates, bridge and PCIe (cross-socket treated as PCIe, no extra UPI
penalty, stated). Algorithms: ring, time = 2 (N-1)/N x S / slowest hop; pair-first (halve with the bridged partner, then across),
time = S/B_bridge + 0.5 x S/B_pcie for four cards.
Estimate with S = 10 GB, B_pcie = 63 GB/s (Gen5 x16 theoretical), B_bridge = 300 GB/s per direction: ring 0.24 s with or without the
bridge; pair-first 0.11 s bridged, 0.24 s unbridged.
API: additive `exchange` block on the builds or a `/api/exchange?build=&gb=` route; trace unchanged.
UI: on the "Cards exchange results" step, two arrows diagrams (ring order 31, 33, 36, 38 and pair-first) with each hop labelled and the
slowest one marked, plus the two times. For two cards, one hop, where the bridge does help a ring.

## Implementation steps
1. Confirm the link rates and record them as constants with sources.
2. Implement and test both formulas, including `dw2` and `dw2-bridge`.
3. Route, diagram, Explain text at three levels, use-case line.

## Acceptance criteria
- For four cards, ring time is equal with and without the bridge.
- Pair-first bridged is under 0.55 of ring at the stated rates.
- For two cards the bridge changes ring time by the ratio of the link rates.
- Doubling S doubles every time.
- `/api/poweron` digests unchanged.

## Sources to confirm
- NVIDIA's bridge bandwidth for the card class (the card here is an estimate, "H100 class") and the PCIe Gen5 x16 rate after encoding.
  Not read for this spec.
- Both rates are ceilings; real collectives add latency and protocol cost.

## Risks
- Libraries such as NCCL may already choose a better ordering; say the flat ring is the comparison case, not what software must do.
- The 12-card A2 build has no bridge; show only the ring there.
