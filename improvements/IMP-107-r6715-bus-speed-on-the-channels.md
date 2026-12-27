# IMP-107 DellPowerEdgeR6715: draw each memory channel to the processor at its running speed, so one doubled channel is seen to slow all twelve

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** M
- **Scope:** `DellPowerEdgeR6715/frontend`

## Problem
At step 8 a thirteenth DIMM goes into one channel and the speed of all twelve falls from 5,200 to 4,000 MT/s. In `e2e/artifacts/DellPowerEdgeR6715/phase-odd.png` the only change on the map is that one more slot, A13, is lit. Capacity is visible as lit slots. The cost, `busMts` and `bandwidthGbps`, is a pair of numbers and two small strips. A footnote has to tell the reader that "each pair of slots is one memory channel", because nothing groups them.

The slot names are also uneven. A1 to A9 are written across the block and sit against the white tab, while A10 to A24 are rotated and centred, because `ServerView.tsx` draws a horizontal label at 2.6 units while the tab ends at 1.7.

## Proposed change
Each pair of slots gets a bracket above it, and one line runs from the bracket to the processor in the space between the slots and the fan modules. An unpopulated channel has no line. A populated one has a solid line at 5,200 MT/s and a visibly shorter-dashed line at 4,000 MT/s. All the lines change together at step 8, because `busMts` is one value for the socket.

The processor block prints two figures from the trace, the bus speed and the ceiling in GB/s. At 24 DIMMs every slot is full and every line is dashed. The last step reaches the same 1,536 GB with half the slots empty and every line solid.

Turn all slot labels the same way, rotated and centred.

## Implementation steps
1. Derive the twelve channel pairs from `channelDimms` and the slot ids, in the order the backend uses, with a test that pins the pairing.
2. Draw brackets and lines from a pure helper that takes `channelDimms` and `busMts`.
3. Choose the dash by comparing `busMts` with the trace's highest value, not a literal.
4. Force the vertical label for the `dimm` and `mem` kinds.

## Acceptance criteria
- The number of lines equals `channelsPopulated` on all 13 steps.
- At steps 7 and 8 the same channels are connected and only the line style differs.
- No slot label touches its tab.
- The upgrade page, which reuses the map with `slotLook`, still reads correctly.

## Risks
Bus speed for the 13-DIMM step is the twin's reading, as the telemetry note says; keep that note. The gap under the slots is 3 units, so twelve separate lines may be too dense, and one comb-shaped bus per side is an acceptable form. Dashes must not animate.
