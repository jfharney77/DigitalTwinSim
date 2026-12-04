# 24. Draw the trace's numbers, not only print them

- **Category:** Visual
- **Effort:** small (a day or two)
- **Status:** built 2026-12-03 for five pilots — `TraceCharts` (`packages/twin-ui/src/components/charts/`) draws a sparkline per declared field and a stacked bar per step for a declared group, from `viz.charts` in the twin's response (`twinkit.viz.ChartSpec`); constant fields become one line of text, clicking moves the cursor, and a toggle offers spec 14's proportional x axis. Pilots: `NvidiaKyber800VDC`, `NvidiaDLSS`, `DellIR7000`, `DellPowerEdgeXE9685L`, and `PhysicsCDU`, whose `StripCharts.tsx` is deleted in favour of it. Left out: the other fifteen physics apps still carry their own `StripCharts.tsx`; the declaration sits at `viz.charts`, not top-level `charts`; PhysicsCDU lost its fixed y ranges and the "off" reading of the IRC cap.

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
