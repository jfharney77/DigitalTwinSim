# IMP-151 DellProPlusEarbuds: draw the multipoint block as a selector with two sockets and one lever

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** M
- **Scope:** `DellProPlusEarbuds/frontend`

## Problem
Dell allows two connections at once and the twin allows one to be heard. The block where that happens is a tall blue rectangle with "One host heard" in the smallest text on the map. In `e2e/artifacts/DellProPlusEarbuds/phase-switch.png`, captured just after the switch, the laptop's link is yellow and heavy and the phone's is thin and teal, and both end at the edge of the same block. `EarbudView.tsx` draws links from `heardRegions`, so the choice is visible only as a difference in line weight before the block. What happens inside it, and why a third host has nowhere to connect, is not drawn.

## Proposed change
Inside the `multipoint` block draw two round sockets, one at the height of each incoming link, and one lever pivoted at the right side, next to the speakers. A connected host's link ends in its socket: filled when connected, hollow when not. The lever touches the socket of the host that is heard, from `hosts[].heard`, and rests between them when nothing plays.

When the Teams call rings, the lever swings from the Bluetooth socket to the receiver socket, and the phone's socket stays filled. It swings back when the call ends. The speakers' link leaves from the lever's pivot, so there is one line out on every step. The microphone link appears only in a call, as today.

With both sockets filled, a host that is only paired shows a dashed link ending short of the block, with no socket to meet.

## Implementation steps
1. Add a pure helper: two socket states and a lever position from `hosts`, using `path` to choose the socket.
2. Draw sockets and lever in `EarbudView.tsx`, with the label moved to two lines at a readable size above them.
3. Move the inner ends of the two links to the socket centres; leave `anatomy.links` unchanged.
4. Ease the lever over 250 ms and place it directly under reduced motion.

## Acceptance criteria
- Filled sockets equal the number of hosts with `connected` true, never more than two.
- The lever touches a socket exactly when one host is heard, and it is that host's.
- The steps before and after the switch differ in greyscale.
- Region rectangles are unchanged; smoke and keyboard runs pass.

## Risks
Which host wins is the twin's own rule, as `arbitrationNote` says, so the lever's caption must repeat that. Two hosts could both arrive over Bluetooth in real use; the drawing assigns one socket to each path because that is what this day contains, and the helper must fall back to connection order if that changes.
