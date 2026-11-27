# 17. Diagrams a screen reader and a keyboard can use

- **Category:** Visual
- **Effort:** medium (about a week)
- **Status:** proposed

## Problem

The improvement spec of 2026-09-22 measured this: of 44 diagram components, two carried `role="img"` and one was keyboard-operable. The geometry is the lesson, and it is invisible to assistive technology. The sixty twins built since then inherited the gap.

## Proposal

Make the map a navigable structure: the SVG gets a role and a generated description, each region is focusable with a name and state, arrow keys move between neighbours, and a text alternative lists what is lit on the current step.

## Design notes

- Implement once as a hook in `packages/twin-ui` (`useAccessibleMap(regions, activeIds)`), then adopt per twin.
- Generate the description from data: region labels, kinds, and which are active.
- Announce step changes through a polite live region.

## Acceptance checks

- An axe scan in `e2e/smoke.spec.ts` reports no critical violations on any route.
- A keyboard-only Playwright test reaches a region, reads its name and advances the trace.

## Risks and open questions

- Spatial arrow-key navigation over arbitrary rectangles needs a nearest-neighbour rule; document it.
