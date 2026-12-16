# IMP-007 Fill the anatomy page's empty left half: pin the map while the overview scrolls

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** M
- **Scope:** Frontend anatomy pages (AnatomyPage.tsx), packages/twin-ui shell.css

## Problem
Anatomy pages use a `1fr 320px` grid (140 frontend stylesheets carry that rule). The map and its caption end about 1,000 px down, while the 320 px column holds the whole overview, specs, sources and legend. `e2e/artifacts/*/dark/anatomy.png` show pages 2,300 to 3,900 px tall at 1440 wide where most of the left column below the map is blank and the overview is a very tall thin ribbon of small text (DellDeskside, DellExascale, DellAlienwareOLED39, DellAlienwareArea51). Scrolling to read about the parts loses sight of the map.

## Proposed change
Above 1100 px: the overview prose moves under the map, at a readable measure (about 70 characters, body size), and the right column keeps only short things: the selected region's description, specs and the legend. The map stays `position: sticky` at the top of the scrolling stage while the prose under the side column scrolls, so clicking a block and reading its description never loses the drawing. Stickiness applies only when the map is shorter than the viewport. Below 1100 px the present single column stands. No new motion.

## Implementation steps
1. Add shared classes in `shell.css` (`.an-split`, `.an-map-sticky`, `.an-overview`).
2. Pilot by editing `AnatomyPage.tsx` in DellExascale, DellDataLakehouse and DellAlienwareArea51.
3. Write a small codemod for the rest (the pages share the same structure; verify per file) and list any that differ.
4. Keep photos and line art where they are in reading order.

## Acceptance criteria
- At 1440 x 900, the pilot anatomy pages are at least 25% shorter.
- With the last legend row in view, the map is still visible.
- Keyboard focus order is map, then details, then overview.
- Mobile screenshots unchanged.

## Risks
The anatomy pages are per-twin copies, so the codemod may only cover most of them. Sticky content inside the app's own scroller needs checking in Chrome. I did not measure exact heights of the left column; they are read from screenshots.

IMP-042 pins the drawing on simulator and lab pages; this item is the anatomy page. Share one sticky class between them.
