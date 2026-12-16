# IMP-020 NvidiaConnectX8: route the socket and RDMA paths around block labels, not across them

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** M
- **Scope:** `NvidiaConnectX8/frontend`

## Problem
The twin's point is two routes between the same endpoints. In `e2e/artifacts/NvidiaConnectX8/step-2.png` the dashed socket route is a set of long diagonals that cut through blocks it does not visit, passing over the PCIe, TCP/IP stack and ConnectX-8 boxes, so the order of the detour (GPU memory, PCIe, host RAM, TCP/IP stack, adapter) cannot be followed by eye. The RDMA route is a faint line along the bottom of the hardware row when not moving.

`routes()` in `NvidiaConnectX8/frontend/src/components/PathView.tsx` (around line 217) joins the centres of the regions in order, with a vertical offset only in the hardware row.

## Proposed change
The routes become right-angled. The socket route runs in the empty gutter between the kernel row and the hardware row, drops into each block it visits and comes back out, so every block on the route has a visible entry and exit and no block off the route is touched. Where it enters a block it ends in a small filled dot at the block's edge, clear of the label.

Host RAM, the block where a copy happens, gets a small "copy" tag under its label on both servers while the counterfactual is shown, so the two copies counted by `socketHostMemoryCopies` can be seen as two places. The RDMA route runs in a second lane below the hardware row, touching the underside of each block, solid and in the accent colour as today. Moving markers, where the view already draws them, follow the new polylines; under reduced motion the lines are static. The footer legend "solid: RDMA · dashed: socket" is unchanged.

## Implementation steps
1. Replace the centre-to-centre `line()` in `routes()` with an orthogonal router: exit bottom or top, run along a named lane y, enter the next block.
2. Derive the two lane positions from the row bounds in `anatomy.regions`.
3. Add the two "copy" tags, keyed on the host-RAM region ids.
4. Unit-test the router against `anatomy.paths`.

## Acceptance criteria
- No segment of either route intersects the rectangle of a region that is not in that route's `regionIds` (test).
- No segment crosses a region's label box (label assumed in the top third).
- Each route visits its regions in the order given by the API.
- `scripts/smoke.sh NvidiaConnectX8` passes.

## Risks
The gutter between rows may be too small for two parallel runs on the sending and receiving sides; widening it means editing `backend/app/anatomy.py`, which the geometry tests and tour cameras pin.
