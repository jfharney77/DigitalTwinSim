# IMP-027 DellPrivateCloud: show what each pool holds, so storage can double while compute stands still

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** M
- **Scope:** `DellPrivateCloud/frontend`

## Problem
The trace's first payoff is a step where `storageTb` goes from 200 to 400 while `computeUnits` stays at 48, and `workloads` stays at 120. On the map (`e2e/artifacts/DellPrivateCloud/tour-signature.png`, `estate-step-last.png`) "Compute pool" and "Storage pool" are empty boxes of fixed size, so nothing distinguishes the step before from the step after except lighting. `StackView.tsx` draws a per-host strip only in the drain what-if during the switch phase.

## Proposed change
Each pool box holds units it contains. Compute: 48 small squares in three rows. Storage: blocks of 50 TB each, four at first, eight after expansion, the new four arriving with a plain outline so they can be told apart for that step, while the compute squares visibly do not change. A count sits under each: "48 servers", "400 TB".

Workloads appear as a row of small dots inside each active hypervisor tile, ten workloads per dot, 12 dots in all. At the switch step some dots slide from the VMware tile to the second hypervisor's tile, and the total stays 12; a "0 s downtime" note from `workloadDowntimeSeconds` sits between them. Inactive hypervisor tiles stay dimmed and empty. Under reduced motion dots change tiles without sliding.

When the existing host strip is showing, it replaces the compute squares, so the two never stack.

## Implementation steps
1. In `StackView.tsx`, add a `pools` prop with servers, TB, workloads and hypervisor count, filled from the step in `App.tsx`.
2. Draw the squares, blocks and dots using the region rectangles already there.
3. Decide the split of dots between hypervisors in a pure helper; if the trace does not say how many workloads moved, add that field to the engine state rather than guessing.
4. Unit-test the helper over the whole trace.

## Acceptance criteria
- Unit counts equal `computeUnits`, `storageTb / 50` and `workloads / 10` at every step.
- Compute squares are identical before and after the storage step.
- No squares or blocks are drawn at step 0.
- `scripts/smoke.sh DellPrivateCloud` passes, including the what-if route.

## Risks
Adding an engine field changes the golden digest (`python3 scripts/golden.py --accept DellPrivateCloud`, with the reason in the commit).
