# IMP-030 DellPowerStore: draw the acknowledged write, host to both NVRAM drives and back

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** M
- **Scope:** `DellPowerStore/frontend`

## Problem
The signature tour beat is `mirrored-ack`, "Two copies before the answer": a write lands on a mirrored NVRAM pair before the host is answered, and the node interconnect is not part of it. The map has no way to show a path. `ChassisView.tsx` draws only blocks; "4× NVMe NVRAM" is one small block at the foot of the drive bay, and the interconnect is a 1.6-unit-high bar with no visible label (`e2e/artifacts/DellPowerStore/poweron-step-last.png`), which a reader can easily take for the route the second copy travels.

## Proposed change
On the "Serving I/O" step and the signature tour beat, the NVRAM block shows two drive slots side by side. A path is drawn: in from an I/O module on the right, to that node's CPU, then left to the NVRAM block, where it forks into both slots, each receiving a small square. An arrow then returns along the same route labelled "ack". The squares are drawn before the ack arrow, so the order reads on a still frame: in the static form the two copies are marked "copy" and the return arrow "then ack".

The interconnect bar gets the label "heartbeat only" above it and is deliberately off the path.

With motion, one square travels in, splits, and the ack travels back, once per loop; under reduced motion the full path is shown still. The path is solid and thick, unlike any other line, so it does not depend on colour. In the node-loss scenario the path uses the surviving node's modules only.

## Implementation steps
1. Add `flow_paths` to `DellPowerStore/backend/app/anatomy.py` using the shared `twinkit/flow.py` type, one set per node.
2. Render with `FlowLayer` and `FlowLegend` from `packages/twin-ui`, active only on steps whose regions include `nvram` while serving.
3. Add the two slot shapes and the interconnect caption in `ChassisView.tsx`.
4. Extend the tour stage to show the path on the signature beat (future enhancement 11 notes tours do not draw flow paths yet).

## Acceptance criteria
- The path's points never touch the interconnect region (test).
- Both NVRAM slots receive a mark before the ack is drawn.
- No path on power-on steps before front-end ports are online.
- Golden digest updated for the anatomy change; `scripts/smoke.sh DellPowerStore` passes.

## Risks
Which I/O module and CPU to draw as the entry is illustrative. The PowerStore 500 has no NVRAM drives, as the DIMM description already says; the map is the 5200T and the caption should keep that.
