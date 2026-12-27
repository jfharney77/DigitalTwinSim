# IMP-145 DellPro5Micro: fill the adapter with ninety one-watt cells, so the brick is seen running out

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** M
- **Scope:** `DellPro5Micro/frontend`

## Problem
"The brick is the budget" is the signature, and the brick is drawn as a red box labelled "90 W adapter". In `e2e/artifacts/DellPro5Micro/phase-sustained.png`, captured at the loaded step, the arrow into the box says only "19.5 V" and the arrow to the USB devices says "USB". `DeskView.tsx` hard-codes both. The numbers sit under the map, in a flow legend and a ledger diagram, away from the part they describe. The supply picker can also choose a supply that is short by many watts (`SupplyStep.overWatts`), and the map does not change at all.

## Proposed change
Put a 10 by 9 grid of cells in the adapter block, one cell per rated watt. Cells are claimed in a fixed order by package, memory, storage, platform and USB ports; unclaimed cells are hollow. At the loaded step 85 are filled and 5 are hollow. Idle fills 12.

When the reader picks a smaller supply, the grid is redrawn at that supply's `sourceWatts`, and watts that do not fit are drawn outside the brick's lower edge as crossed cells, one per watt short. That is a picture of demand with nowhere to come from, and a caption says the twin does not model what the firmware would do.

The arrows carry watts as well: "85 W at 19.5 V" and "15 W". Cell groups use the colours of the existing ledger diagram, and each group has a title with its name and watts.

## Implementation steps
1. Write a pure helper that rounds the five parts to whole cells so their sum equals the rounded `systemWatts`.
2. Draw the grid in `DeskView.tsx` inside region `adapter`, under the label, behind an optional prop.
3. Feed it from `PowerState`, or from `SupplyStep` when a supply other than the trace's is selected.
4. Replace the two fixed arrow captions when values are available.

## Acceptance criteria
- Filled plus hollow cells equal the supply's rating on every step.
- Crossed cells equal `overWatts` rounded to the nearest watt.
- The unplugged step shows an empty outline, not ninety hollow cells, because `adapterConnected` is false.
- The grid stays inside the region at phone width; smoke and keyboard runs pass.

## Risks
At 17 by 14 units the cells are about 1.3 units each, small on a phone; below some width fall back to five blocks. For USB-C supplies the limit at the board is lower than the source rating, so use the same quantity the picker uses for its verdict. I did not check every supply in the picker.
