# IMP-010 Keep the tour's Play and Next on screen on a phone

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** M
- **Scope:** packages/twin-ui/src/components/tour/TourPlayer.tsx, tour.css

## Problem
Under 980 px the tour is one column: map, caption, then `.tour-transport`. In `e2e/artifacts/*/mobile/tour.png` the transport starts roughly 900 to 1,100 CSS px down the page (below the fold of an 844 px phone), and later when the caption is long (DellObjectScale, DellDataLakehouse). The reader presses Next, the caption changes above and the map is off screen, so they scroll up, read, scroll down and press again. `shell.css` already gives `ControlPanel` a bottom bar at this width; the tour has none.

## Proposed change
Under 600 px, Previous / Play / Next and the scrub slider become a fixed bar along the bottom edge (surface ground, soft shadow, safe-area padding), each button 44 px. The map stays sticky at the top of the tour column, and the caption scrolls between the two. So the diagram, the sentence and the controls are on one screen. Speed, narration, captions placement and photo toggles stay in the normal flow below. A thin progress mark on the slider shows the beat, as the ticks do now. Desktop is unchanged; nothing new animates.

## Implementation steps
1. In `tour.css` add the 600 px block: `.tour-buttons` and `.tour-scrub` fixed, `.tour-stage` sticky with `max-height: 40vh`.
2. Wrap buttons and scrub in one element in `TourPlayer.tsx` if needed for a single fixed bar.
3. Add bottom padding to `.tour` equal to the bar.
4. Check the question panel (`TourQuestionPanel.tsx`) is not hidden behind the bar.
5. Extend the mobile smoke block for `#tour` routes: the Next button is inside the viewport without scrolling.

## Acceptance criteria
- At 390 x 844 the map, at least three caption lines and Next are visible together on the signature beat.
- Long captions scroll without being covered.
- Keyboard controls (space, arrows) still work.

## Risks
Tall maps may need the height cap to shrink them, making labels smaller. Fixed bars interact with mobile browser chrome; test on a real phone.
