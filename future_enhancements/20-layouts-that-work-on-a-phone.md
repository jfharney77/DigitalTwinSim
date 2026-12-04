# 20. Layouts that work on a phone

- **Category:** Visual
- **Effort:** medium (about a week)
- **Status:** partly built 2026-12-03 — the phone rules are in the shared CSS every frontend loads (`packages/twin-ui/src/shell.css`, `skin.css`): 44 px touch targets, header controls on their own rows, build tables as stacked cards, other tables scrolling inside their own box; the shared `ControlPanel` (16 twins) pins Run, Step and Reset as a bottom bar and the shared `MetricReadout` (3 twins) is a sheet the reader can fold down to its hero rows. `scripts/smoke.sh <Twin> --mobile` runs the routes on a 390x844 touch project that fails on sideways scroll and on a tapped playback control under 44 px. Left out: the 93 twins with their own controls component have no bottom bar, the 106 with their own counters no sheet, and only the build table is restacked as cards.

## Problem

The pages assume a wide window: a map beside a sidebar of controls and counters. On a phone the sidebar wraps under the map, tables overflow, and several agents reported cramped telemetry panels even on a desktop.

## Proposal

Define two breakpoints in `TwinLayout`: below the first, controls become a bottom bar and counters a collapsible sheet; tables become stacked cards.

## Design notes

- Fix in the shared layout component so every adopting twin gets it.
- Touch targets are at least 44 px; the step button is reachable by thumb.
- Add a 390×844 viewport project to the Playwright config and run the smoke routes on it.

## Acceptance checks

- No route scrolls horizontally at 390 px width.
- The play, step and reset controls are operable by touch in the mobile smoke run.

## Risks and open questions

- Twins not yet on `TwinLayout` are untouched; this depends on the twin-ui migration.
