# IMP-118 DellPowerEdgeR9810: draw a ghost line where a second socket would split the machine, with the accesses that would cross it

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** M
- **Scope:** `DellPowerEdgeR9810/frontend`

## Problem
The twin's counter exists to be zero, so the map has nothing to show for it. In `e2e/artifacts/DellPowerEdgeR9810/step-9.png` all 19 blocks have the same yellow outline. The steps "Memory training", "A workload is placed" and "no access crosses a socket" differ only in which rear cards are lit. Sixteen channel lines run from memory to the processor (`NodeView.tsx`), but eight of them pass behind the inner memory bars and show as short stubs between blocks.

The machine it is compared with is in the trace, as `cfCrossSocketAccessesM` (2,240, then 2,624), `cfCrossSocketPercent` (35, then 41) and `cfInterSocketLinks` (4). It reaches the reader only as dashed lines in two small counters.

## Proposed change
From the "topology" step on, a pale dashed line crosses the board horizontally through the middle of the processor, between channels 1-8 above and 9-16 below. It is labelled "a two-socket build would split here". Four short bars sit on it, one for each `cfInterSocketLinks`.

When the workload runs, a hollow dashed arrow passes over the line in each direction, with "2,240 M/s would cross (35%)". When threads migrate, it grows to 2,624 and 41%. The real machine's own count, "0 cross", stands beside it in solid type with no arrow.

Everything on the ghost is outline only, in one muted colour, so nobody reads it as hardware in the box.

Draw the outer channel lines down the sides of the inner memory bars, so all sixteen can be counted.

## Implementation steps
1. Add an optional `ghost` prop to `NodeView.tsx` from the `cf` fields; omit it on the anatomy page.
2. Set arrow width from `cfCrossSocketAccessesM / memoryAccessesM` in a pure, tested helper.
3. Hide the ghost while a sub-NUMA mode is selected, since that view divides the same block differently.
4. Re-route the outer channel lines.

## Acceptance criteria
- No ghost appears before the topology step.
- Printed figures equal the `cf` fields on every step.
- Sixteen separate channel lines reach the processor.
- No solid line or arrow ever crosses the split.
- The tour at `nothing-to-cross` still frames its regions, and the smoke run passes.

## Risks
The two-socket machine is a yardstick with the same total cores and memory, not a Dell product, and the label has to say "comparison". The processor's name sits near the top of its block and the split runs through the centre, so they do not collide, but the domain names do; hence the third step. The trace gives one crossing total, not one for each direction, so both arrows share one figure.
