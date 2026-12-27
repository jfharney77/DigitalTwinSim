# IMP-047 Learn and CustomerSetup: stop the level control colliding with the intro, fix double tags

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** S (<2 h)
- **Scope:** CustomerSetup/shared/setup.css, Learn/learn.css

## Problem
Two layout defects, both visible in headless renders at 1440 px.
1. `.level-control` (`CustomerSetup/shared/setup.css` line 106) floats right with `max-width: 480px`. On the Learn pages the five buttons do not fit: "Expert" drops to a second row on its own, and the control plus its two-line note hang down beside the title and intro, whose lines wrap raggedly around it (course home, a module page such as `m5`, the progress page). On CustomerSetup pages the buttons fit on one row but the note still squeezes the intro.
2. `Learn/learn.css` line 172, `.twins span { border ... padding ... }`, also matches the inner reading-level span that `reg()` creates, so tags whose titles differ by level get a box inside a box: "PowerEdge XE9712 (GB200 NVL72 rack)" and all three tags under "Inference at the edge". Its markup is `<span><span class="lvl-standard">...`.

## Proposed change
- The control becomes its own row above the title, right aligned, on one line: label and five compact buttons. The note ("These pages are written in two registers...") moves into a short "why two?" disclosure beside it. Nothing floats.
- Below 600 px the label sits above a five-equal-column button row.
- Tags: style only direct children (`.twins > span`), so every tag has one border.

## Implementation steps
1. Change the rules in `setup.css` and, if `setup.js` builds the note, wrap it in `details`.
2. Change the selector in `learn.css`.
3. Add to `e2e/learn_clickthrough.check.mjs`: the five buttons share one `offsetTop`, and no `.twins span span` has a border width above zero.

## Acceptance criteria
- On the course home, a module page, the progress page and a setup page, the buttons are on one row and no body text sits beside the control.
- Every module tag shows a single outline in all five reading levels.

## Risks
The shared CSS serves CustomerSetup and Learn (and scenarios shows the same control), so check all three after the change.
