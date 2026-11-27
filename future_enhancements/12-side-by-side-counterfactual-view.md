# 12. Side-by-side counterfactual view

- **Category:** Visual
- **Effort:** medium (about a week)
- **Status:** proposed

## Problem

Most of the newer twins compute a counterfactual (the cabled tray, the 54 V busbar, time-slicing, the socket path) and show it as a second column of numbers. The reader never sees the other machine.

## Proposal

Add a split view: the twin's map on the left and the counterfactual's map on the right, stepped by one cursor, with the regions that differ outlined.

## Design notes

- Twins that already draw ghost regions (`DellPowerSwitchZ9964F`, `NvidiaKyber800VDC`, `NvidiaSpectrumXPhotonics`) can derive the right-hand map by promoting ghosts to solid.
- Add an optional `counterfactual_anatomy` to the response for twins that want a distinct drawing.
- A `#compare` route and a toggle on the trace page; the playback clock stays in `App.tsx`.

## Acceptance checks

- Both panes show the same step index at all times.
- The smoke manifest for each participating twin gains a `#compare` route.

## Risks and open questions

- On narrow screens two maps do not fit; fall back to a swipe between them.
