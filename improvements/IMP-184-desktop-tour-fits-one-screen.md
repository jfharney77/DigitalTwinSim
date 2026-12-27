# IMP-184 Guided tour (twin-ui): fit the diagram, the narration and Play in one laptop window

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** M
- **Scope:** packages/twin-ui/src/components/tour/TourPlayer.tsx, tour.css

## Problem
On a 1440 px wide page the tour stage takes the full column width and whatever height its aspect ratio gives. In `e2e/artifacts/DellVxRail/tour-signature.png` the stage runs from y = 81 to 820, the caption from 834, the question from 956, and the Previous / Play / Next row starts at about 1,250. In a 900 px tall window the reader sees the picture and the first line or two of the sentence about it, and never the Play button. `DellPowerEdgeT160/tour-signature.png` is similar: controls at about 1,130.

`tour.css` sets no maximum height on `.tour-stage`; it uses `aspect-ratio: var(--tour-aspect, 2)` at 100% width. IMP-010 fixes the same trouble on phones and says desktop stays unchanged.

## Proposed change
On windows at least 980 px wide:

- The stage's height is capped at the window height minus the header, the caption and the transport, with a floor of 360 px. The SVG keeps its aspect ratio and centres on the dark ground.
- The transport becomes one compact row directly under the stage: Previous, Play, Next, then the scrub slider with its ticks filling the rest. Speed, narration and caption placement move into the right-hand column under the beat list.
- The caption sits under that row. Its box keeps a fixed minimum height, so the controls no longer shift when the script is longer or shorter.
- When a question is asked it replaces the caption's box and scrolls inside it if needed, so the diagram it refers to stays in view.

The page still scrolls for sources. Camera motion and reduced-motion behaviour do not change.

## Implementation steps
1. Add the height cap with `min()` and `100dvh` in `tour.css`.
2. Split `.tour-transport` into a row under the stage and an options group in the aside.
3. Reserve the caption's height from the longest script at the current level.
4. Extend the tour smoke route at 1440 x 900: stage, caption start and Play button all inside the viewport.

## Acceptance criteria
- The check passes on VxRail, T160, XE9680 and one portrait map, at every beat.
- The Play button does not move vertically between beats.
- The 390 px layout is unchanged.

## Risks
Tall maps shrink, and their labels with them; the floor and the camera close-ups limit that. Tests or the keyboard check may look for the options inside `.tour-transport`. IMP-009 and IMP-010 edit the same files.
