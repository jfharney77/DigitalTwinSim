# IMP-160 NvidiaDRIVEHyperion: draw the two command lines to the wheel, with the one in charge touching it

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** M
- **Scope:** `NvidiaDRIVEHyperion/frontend`

## Problem
Both computers work the whole time; what changes hands is which one's commands reach the steering and brakes. The map draws no line between any two blocks. In `e2e/artifacts/NvidiaDRIVEHyperion/phase-fault.png`, captured at the handover, the reader sees four sensor columns, two lanes and a vehicle block side by side. The link that matters is a difference between a green and a lit green "Command path" block. `VehicleView.tsx` has no connectors. During the 120 ms hold neither computer is obeyed, and on the map that step and the next differ by two lit blocks and a tag. The ribbon below (DCI-171) shows who had authority over time, not how the path opens and closes.

## Proposed change
Add the wiring that carries the idea and no more. The four sensor columns share one rail that branches into both lanes, always drawn, so the spare computer visibly receives the same input. Inside each lane a line runs from the computer through its software to its command path.

At the vehicle block each command path ends in a contact. The channel with authority has its contact closed and a heavy line into the block. The shadowing channel's line stops at an open contact a little short of it. In the hold both contacts are open and the vehicle block reads "holding last command, 120 ms". After the handover B's contact is closed. A's line is broken at its computer.

When both channels have failed, both are open and the hold text is not shown.

## Implementation steps
1. Derive contact states from `authority`, `channelStates` and `failedRegions` in a pure helper.
2. Derive line ends from region rectangles and the `-a` and `-b` suffixes, as the lanes already are.
3. Route lines through the gaps between blocks, under the labels, and clear of the cross-check row and the unused-compute text.
4. Add open and closed contacts to the key.

## Acceptance criteria
- At most one contact is closed on any step, and it matches `authority`.
- The hold step has none closed.
- The sensor rail reaches both lanes on every powered step, including after the fault.
- Open and closed contacts differ in shape; smoke and keyboard runs pass.

## Risks
This is a logical map: how arbitration is wired is not published in what the twin cites, so the contact must be labelled as the twin's own picture. The gaps between blocks are 2 to 3 units, which is tight for lines and contacts. Check the two silent-wrong-answer scenarios, where a channel can be set aside while running.
