# TI-099 DellPowerEdgeR660xs: at your room temperature and altitude, show which of the 88 builds are still orderable

- **Category:** Visual
- **Priority:** P2
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
The twin follows one build up the mountain. A buyer starts from the other end: a room that reaches N degrees at a site at H metres.
A grid of 11 drive configurations by 8 processor wattages, lit or dark, shows the choice shrinking.

## Current state
`DellPowerEdgeR660xs/backend/app/rules.py` has `build_ceiling_c(config, tdp, altitude)` for all 88 combinations; 86 are allowed.
The API (`/api/climb`) answers one build. Computed today, builds whose ceiling reaches the room, at 0 / 900 / 1,600 / 2,400 / 3,048 m:
25 C room: 86 / 86 / 86 / 86 / 77. 30 C: 86 / 86 / 77 / 77 / 0. 32 C: 77 / 77 / 77 / 2 / 0. 35 C: 77 / 77 / 20 / 0 / 0.
So above 2,400 m no R660xs build may run in a 35 C room, and at the top no build may run in a 30 C room.

## Proposed design
Engine: a pure `orderable(room_c, altitude_m)` returning the 88 cells with ceiling, margin and limiting class.
API: `GET /api/orderable?room=&altitude=`, additive; `/api/climb` unchanged.
UI: a new section (or `#room` page): two sliders and the grid. A cell is lit if ceiling >= room, labelled with the margin in degrees;
a dark cell says the altitude at which it dropped out. Above the grid: "N of 88". Clicking a cell opens `#build=config/tdp/altitude`.
Status is carried by hatching and text, not colour alone; cells are keyboard operable through the shared accessible-map helpers.

## Implementation steps
1. `orderable` in `rules.py` with tests against `build_ceiling_c`.
2. Route, models, static-build path (POST or enumerated inputs, per `docs/STATIC_HOSTING.md`).
3. Grid component, smoke entry, prose at three levels.

## Acceptance criteria
- The counts above reproduce exactly.
- The count is non-increasing in both room temperature and altitude.
- Every cell's ceiling equals `build_ceiling_c` for that build and altitude.
- The two starred cells are dark at every input, labelled "not supported".
- `/api/climb` digest unchanged.

## Sources to confirm
- The thermal restriction cells were read only through a summarising reader (README); the grid multiplies their visibility, so read the
  page by eye first or keep the "summarised" mark on the grid.
- Derating slopes are from the manual as already recorded.

## Risks
- "Orderable" means within Dell's ambient limit, not available to buy; word the heading that way.
- The twin takes the best line over allowed classes, which the shared `build_ceiling` does not; keep the grid on the twin's rule and say so.
