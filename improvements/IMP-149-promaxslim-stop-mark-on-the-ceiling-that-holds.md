# IMP-149 DellProMaxSlim: put a stop mark on the ceiling that is holding: rail, cooler or slot

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** M
- **Scope:** `DellProMaxSlim/frontend`

## Problem
The README and signature (`three-ceilings`) say the 360 W supply is not the first limit. The map draws only that one. `TowerView.tsx` has `budgetBar()`, a fill inside the supply, and nothing else. In `e2e/artifacts/DellProMaxSlim/phase-peak.png`, captured with the cursor on the sustained step, the supply bar is at 79% while the part that is full, the 125 W cooler, is an ordinary lit block. The reader is shown the limit with room to spare. `cpuBinding`, `primaryRailAmps`, `secondRailAmps` and `slotHeadroomWatts` reach only the telemetry list.

## Proposed change
Show each ceiling on the part that imposes it, in that part's own unit. The 12VA block gets a thin column of current against 18 A. The fitted cooler gets processor watts against its rating. The slot gets 75 W less `slotHeadroomWatts`. The supply keeps its bar.

The ceiling named by `cpuBinding` gets a stop mark: a heavy bar across the end of its meter, and the words "holds the processor". At the burst the mark is on 12VA (18.0 of 18 A). At the sustained step it moves to the cooler. Only one mark is ever drawn, and none when `cpuBinding` is "none". "turbo" and "base" are the processor's own limits, so the mark goes on the processor block.

The cooler that is not fitted is drawn as a dashed outline, so two coolers do not look installed at once.

## Implementation steps
1. Write a map from each `CpuBinding` value to a region id and caption; "total" maps to `psu`.
2. Add an optional `ceilings` prop to `TowerView.tsx` and draw the four meters from it.
3. Pass the cooler and rail choices the page already holds to pick the fitted cooler.
4. Cover every binding value in a unit test.

## Acceptance criteria
- Exactly one stop mark appears on each step with a binding other than "none".
- With the default build the mark moves from `rail-12va` to the cooler between "peak" and "sustained".
- Switching to two rails moves or removes the mark as `cpuBinding` says.
- Meters never exceed full; smoke passes.

## Risks
Whether one rail feeds the processor is an open question on the page (the rail choice exists for that reason). The stop mark must read as "in this build", not as a fact about the product. The rail blocks are 4 units tall, so amps may need to sit beside them.
