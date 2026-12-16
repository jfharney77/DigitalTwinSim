# TI-112 DellPowerEdgeR7725: the placement that gives the lowest latency is not the one that scans memory fastest
- **Category:** Intelligence
- **Priority:** P1
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
The twin teaches that hot pages belong in DIMMs and ends with 2.5% of accesses on
CXL. That minimises latency. A scan that is limited by bandwidth wants both
memories busy. From the twin's own ceilings (DIMMs 1,228.8 GB/s, four x8 cards
128 GB/s), an ideal split sends 128 / 1,356.8 = 9.4% of traffic to CXL and reaches
1,356.8 GB/s. After tiering the ceiling is about 1,260 GB/s. At the spill step,
with 16.7% on CXL, the cards are the bottleneck and the ceiling is about 768
GB/s, below DIMMs alone. Show all three.

## Current state
- `DellPowerEdgeR7725/backend/app/engine.py`: `dimm_bandwidth_gbps()`,
  `cxl_bandwidth_gbps()`, `cxl_access_share()`, `mean_access_ns()`.
- Bandwidth appears only as the two separate ceilings and in prose; no function
  combines a traffic share with them. `usecases.py` calls a cold-tail scan
  link-bound.

## Proposed design
- Pure `mixed_ceiling(share, dimm, cxl) = min(dimm/(1-share), cxl/share)` with the
  0 and 1 edges handled, and `best_share = cxl/(dimm+cxl)`.
- A "What is the program limited by?" switch on the trace page: latency (today's
  view) or bandwidth. The bandwidth view draws ceiling against CXL share, a
  triangle-shaped curve, with a dot for spill, tiered, and the peak.
- Name the Linux weighted interleave policy as the way to ask for a ratio.
- API: additive `bandwidthCurve` block in `/api/memory`; trace steps unchanged.

## Implementation steps
1. Functions and tests.
2. Read the kernel documentation for weighted interleave, record the kernel
   version, and check Dell's CXL guide for the OS releases it lists.
3. Response block, chart, leveled copy, golden accept.

## Acceptance criteria
- Ceilings 768, 1,260 and 1,357 GB/s (to the nearest whole) at shares 16.7%, 2.5%
  and 9.4%.
- The curve never exceeds `dimm + cxl`.
- At share 0 it equals the DIMM ceiling.
- The view states that latency at the best-bandwidth split is higher than after
  tiering, and computes both.
- Existing trace fields unchanged.

## Sources to confirm
Linux weighted interleave (kernel docs, not yet opened for this spec). The CXL
ceiling assumes PCIe Gen5 x8 at about 4 GB/s a lane, which the twin already flags
as an assumption; the card's own four DIMMs at 4,400 MT/s are taken not to bind.
These are arithmetic peaks, not measurements.

## Risks
Two sockets are treated as one DRAM pool (the open DCI-220 question). Cross-socket
traffic would lower the DIMM ceiling; label it. Real gains from interleave are
workload dependent, so print "ceiling", never "speed-up".
