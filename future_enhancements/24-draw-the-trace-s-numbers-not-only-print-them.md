# 24. Draw the trace's numbers, not only print them

- **Category:** Visual
- **Effort:** small (a day or two)
- **Status:** proposed

## Problem

The narrative twins show telemetry as a list of labelled values that change as you step. Nothing shows how a value got to where it is, or how two values moved together.

## Proposal

Add small multiples under the map: one sparkline per numeric trace field over the whole trace, with the cursor marked, and stacked bars wherever fields are declared to sum to a total.

## Design notes

- Fields and their groupings come from a small declaration in each twin's response (`charts: [{fields, kind, unit}]`), so the frontend stays data-driven.
- The physics apps already have `StripCharts`; generalise that component instead of writing another.
- Clicking a point on a sparkline moves the cursor to that step.

## Acceptance checks

- A stacked group's segments sum to its declared total on every step (the same identity the backend tests assert).
- Fields with a constant value are collapsed into a single line of text.

## Risks and open questions

- Step-indexed x axes hide that steps differ in duration; offer the proportional scale from spec 14.
