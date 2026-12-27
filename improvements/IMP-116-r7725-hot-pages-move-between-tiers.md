# IMP-116 DellPowerEdgeR7725: draw the hot pages landing in the CXL cards and then changing places with cold ones

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** M
- **Scope:** `DellPowerEdgeR7725/frontend`

## Problem
The important step is "The kernel sorts pages: cold ones out, hot ones back". Before and after it, exactly the same 1,200 GB sits in the CXL cards; only the kind of page changes, and mean latency drops from 133 to 105 ns. On the map nothing changes but which support parts are lit. `ServerView.tsx` gets one boolean, `cxlBusy`, set when `residentCxlGb` is above zero, and draws the same two dashed lines on the spill, tier and steady steps.

In `e2e/artifacts/DellPowerEdgeR7725/phase-enumerate.png` 14 of the 16 blocks are outlined in yellow, so the highlight does not point at anything. The memory blocks show their capacity in words and never their contents.

## Proposed change
Memory blocks become tanks. Each DIMM bank fills to its half of `residentDimmGb`, and the CXL block fills to `residentCxlGb` of 2,048 GB, all on one scale in which equal areas are equal gigabytes.

Inside the CXL tank the hot part, `hotInCxlGb`, is a solid band marked "hot 400 GB" and the rest is a light hatch. At the spill step the solid band is on the slow side of the link. At the sorting step it is gone, the level has not moved, and two arrows cross the link in opposite directions, 400 GB of hot pages one way and 400 GB of cold ones the other.

The line across the link is drawn thick while hot pages sit behind it and thin when they do not. `cxlAccessPercent` is printed on it: 16.7%, then 2.5%.

## Implementation steps
1. Replace `cxlBusy` with an optional `pages` prop built from the six memory fields of the step.
2. Write a pure helper for tank levels and bands; check that area for each gigabyte is the same in all three tanks.
3. Show the exchange arrows only on the step where `migratedGb` rises.
4. Keep the thermal scenarios, which use the same view, free of tanks.

## Acceptance criteria
- The three tank levels sum to `residentDimmGb + residentCxlGb`.
- The CXL level is identical on the spill, tier and steady steps.
- The solid band is present on the spill step alone.
- Hot and cold differ in pattern as well as colour.
- `e2e/run_check.sh reduced_motion DellPowerEdgeR7725` passes.

## Risks
The trace does not say how many hot pages are in the DIMMs, so those tanks must not be split. `migratedGb` counts both directions together (`engine.py` sets it to twice the spilled hot pages), so each arrow is half of it. The equal-area rule may need the CXL tank to use only part of its block.
