# 20. Layouts that work on a phone

- **Category:** Visual
- **Effort:** medium (about a week)
- **Status:** proposed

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
