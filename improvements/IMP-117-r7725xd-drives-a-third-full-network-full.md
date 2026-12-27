# IMP-117 DellPowerEdgeR7725xd: fill each drive and network card to what it is carrying, so idle drives beside a full wire can be seen

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** M
- **Scope:** `DellPowerEdgeR7725xd/frontend`

## Problem
The idea is that 24 drives can read over three times what the network can send. On the map a drive reading flat out and a drive reading at a third look the same: lit. In `e2e/artifacts/DellPowerEdgeR7725xd/saturate.png` 23 bays, both cards, processors, memory, fans and supplies share one yellow outline. From "Clients start reading" to "The wire is full" only the numbers change. During the rebuild, when the drives go from 129 to 322 GB/s and the clients notice nothing, the map shows no difference at all. The three bars in `LedgerPanel.tsx` do show it, under the map.

`ServerView.tsx` already fills arrows on the network cards, but only for the ingest story (`wireArrows`).

The OCP, BOSS and iDRAC blocks have no names either: they are 3.4 units tall and the label rule asks for more than 3.4.

## Proposed change
Every drive bay fills from the bottom to `driveReadGbps / driveSideGbps`, spread evenly over the healthy drives. At the saturated step they stand at 30%. Both network cards fill to `wireGbps / wireCeilingGbps` and stand at 100% with a flat cap across the top.

In the rebuild every healthy bay rises to the top while the cards do not move. The rebuild's share of the fill is hatched. The failed bay stays empty with its dashed outline. In the network-rebuild scenario the cards carry a hatched band of `rebuildGbpsOnWire`, taken from the clients, which is the contrast between the two ways.

Print one line above the bays: "100 of 336 GB/s". Let labels draw on the three small blocks.

## Implementation steps
1. Write a pure helper from the step to a fill and a hatched part for each bay and each card.
2. Draw the fills inside the existing regions, under the bay numbers.
3. Change the label test to `r.h >= 3.4` in this component and check the type still clears the border.
4. Leave the ingest story's arrows alone and do not combine the two.

## Acceptance criteria
- Bay fills, weighted by each drive's ceiling, sum to `driveReadGbps` on all six steps.
- Card fills sum to `wireGbps` and never exceed the ceiling.
- Between the failure and rebuild steps the bays change and the cards do not.
- OCP, BOSS and iDRAC are named on the map.
- No line joins a drive to a processor.

## Risks
The twin deliberately draws no lane topology because Dell's counts do not close, so the fills must stay inside the parts. An even spread across drives is an assumption and the caption should say so. During the local rebuild, client reads, reconstruction reads and rebuild reads all share `driveReadGbps`; hatch only a part that a named field supports, or ask the backend for the split.
