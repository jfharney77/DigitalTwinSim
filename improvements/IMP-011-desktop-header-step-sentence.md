# IMP-011 Stop the desktop header wrapping into three lines around the step's sentence

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** M
- **Scope:** packages/twin-ui/src/shell.css and skin.css, frontends' App.tsx headers

## Problem
Trace pages put the current step's label in the header, between the tabs and the reading-level control. The labels are full sentences, so at 1440 px the header collapses: in `e2e/artifacts/DellDataLakehouse/viz-page.png` the product name breaks over two lines, "Guided tour" drops to a second tab row, and "Ledger closed: 4,910 GB at rest, 138 GB moved, 0 copied" is squeezed into a narrow column. `DellAlienwareOLED39/viz-page.png` shows the reading-level buttons wrapping as well, and `DellDesksideAgenticAI` and `DellExascale` are crowded the same way. The sentence is already printed, larger, under the map, and the header's height changes from step to step as the text changes length, which moves the page while a trace plays.

## Proposed change
The header holds the name, tabs, reading level and theme, on one line of fixed height at 1440 px. The step readout leaves the header: the clock value ("t+70.5 s", "step 10 of 10") moves to the playback panel beside Run and Step, where the eye already is, and the sentence stays only under the map. Where a page has a short status badge (GPU's "Memory-bound") it moves to the playback panel too. The name never breaks mid-title; if space runs short, the tabs wrap before the name does.

## Implementation steps
1. List what each `App.tsx` header renders besides tabs and controls (grep the header blocks).
2. Move the status element into the playback panel in one pilot, then apply a codemod; keep any class names that `smoke.json` watches so `play` checks still work, or update the manifests.
3. In `shell.css` add `header h1 { white-space: nowrap }` above 880 px.
4. Add a smoke assertion on desktop: header height at most 72 px, and unchanged after the route's play action.

## Acceptance criteria
- At 1440 px the header is one row on every component.
- Its height does not change while a trace plays.
- Every `smoke.json` `play.watch` selector still resolves and changes.

## Risks
Headers are hand-written per frontend, so the codemod may miss variants. Twins with five or six long tab names may still wrap at 1280 px; the assertion is set at 1440.
