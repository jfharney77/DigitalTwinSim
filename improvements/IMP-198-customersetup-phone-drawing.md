# IMP-198 CustomerSetup on a phone: a readable drawing and a table that fits

- **Category:** Visual
- **Visual:** yes
- **Priority:** P1
- **Effort:** M
- **Scope:** CustomerSetup/shared/setup.css, setup.js, the setup.html pages

## Problem
On a 390 px screen the drawing, which is the point of each page, cannot be read. I rendered six setups at that width (xAI Colossus, TACC Horizon, RHB Bank, NERSC Doudna, Isambard 3, McLaren). Each has a 1,060-unit wide SVG scaled to 306 px, which makes its text between 2.6 and 4.3 px tall. There is no zoom: the twins have pan and zoom controls, these pages do not.

The pages also scroll sideways. The document is 665 to 766 px wide on all six because the "Blocks in this drawing" table does not shrink: it has four columns, with a start command in the last that does not break. Text then runs at the width of the phone while the page behind it is twice as wide.

## Proposed change
Drawing, under 700 px:

- The diagram sits in a frame of fixed height (about 60% of the window) that scrolls sideways and opens at a scale where the smallest label is 10 px. A small overview in the corner shows which part is in view. Page scrolling still works when the finger moves vertically.
- In the walkthrough each step brings its focused blocks to the middle of the frame, and the step's text and Back / Next sit directly under it. Under reduced motion the frame jumps.
- A "Whole drawing" button toggles to the present fit-to-width view.

Table, under 700 px: each row becomes a block: the name and basis tag on one line, the twin's description under it, then the link. The start command wraps. The page itself never scrolls sideways.

## Implementation steps
1. Add the frame and overview in `setup.js` around `.diagram svg`, at narrow widths only, computing the scale from the smallest text size.
2. In `render()`, scroll the frame to the union box of the focused `data-wt` groups.
3. Turn table rows into blocks with CSS and `data-label` attributes added by the script.
4. Add a 390 px check to the static page tests for all setups.

## Acceptance criteria
- At 390 px every page's scroll width equals the window width.
- At the opening scale no diagram text is under 10 px.
- Each walkthrough step leaves all of its focused blocks in view, or the first one if they cannot all fit.
- Desktop rendering is unchanged.

## Risks
At a readable scale the drawing is about three phone screens wide, so the overview matters. Some steps focus blocks at opposite ends. IMP-035 (labels that leave their boxes) and IMP-075 (keyboard use) change the same drawings.
