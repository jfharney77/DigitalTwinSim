# IMP-019 DellThinClient: move "keystrokes" and "pixels" off the network-link block

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** S
- **Scope:** `DellThinClient/frontend`

## Problem
`e2e/artifacts/DellThinClient/step-6.png` shows the two crossing arrows drawn straight across the tall "Network link" block. The word "keystrokes" is wider than the block, so its letters lie over the block's gold left and right borders, in gold on gold, and read as struck through. The arrows also pass in front of the block's fill, so it is not clear whether traffic goes through the link or over it.

The code is in `DellThinClient/frontend/src/components/StackView.tsx` (around lines 250-274): the arrows run from 4.6 units left of the link to 4.6 units right of it, and both labels are centred on the link itself. `DellProPrecision7R1` uses the same construction and reads acceptably only because "input" is short.

## Proposed change
The arrows stop at the link and restart on its far side, so each direction is two segments that meet the block's edges: a thin dashed pair going right for input, a thick solid pair going left for pixels, keeping today's weight contrast, which carries the lesson. Inside the block, between each pair, a short notch of the same stroke shows that the traffic passes through.

The labels move to the desk side of the link, in the clear gutter between the "On the desk" group and the block: "keystrokes" above its arrow, "pixels" below its arrow, right-aligned to the block's left edge. The current figures from the trace are appended to each (`inputUpKbps` and `pixelsDownMbps` are already on every step), so the thin arrow reads "keystrokes 4 kbit/s" and the thick one "pixels 1.5 Mbit/s". When the link is down both arrows disappear as they do today. Nothing animates, so reduced motion is unaffected.

## Implementation steps
1. In `StackView.tsx`, split each `<line>` at the link's edges and re-anchor the two `<text>` elements.
2. Pass the two rates from `App.tsx` into the view.
3. Apply the same split to `DellProPrecision7R1/frontend/src/components/StackView.tsx` so the pair stays consistent.

## Acceptance criteria
- Neither label's estimated box intersects any region rectangle, at any step with the link up.
- The displayed rates equal the step's `inputUpKbps` and `pixelsDownMbps`.
- `scripts/smoke.sh DellThinClient` and `scripts/smoke.sh DellProPrecision7R1` pass.

## Risks
The gutter is narrow. If the rate does not fit beside the word, put it on a second line. The video-call scenario draws an extra media path (`mediaPath` in the types); check the labels do not collide with it.
