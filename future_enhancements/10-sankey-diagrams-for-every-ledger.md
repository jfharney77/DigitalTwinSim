# 10. Sankey diagrams for every ledger

- **Category:** Visual
- **Effort:** medium (about a week)
- **Status:** proposed

## Problem

The repo's strongest idea is the exact ledger: heat in equals heat out, grid watts equal delivered plus loss, pixels rendered plus inferred equal pixels shown. These appear as tables of numbers, which state the identity without showing it.

## Proposal

Add a `LedgerFlow` component that draws a ledger as a Sankey diagram: sources on the left, sinks on the right, band width proportional to quantity, with the counterfactual drawn beneath on the same scale.

## Design notes

- Input is plain data (`{from, to, value, unit}` rows), so any twin with a ledger can feed it; start with `DellIR7000`, `NvidiaKyber800VDC`, `NvidiaDLSS`, `DellPowerEdgeXE9685L` and `PhysicsCDU`.
- Draw with hand-written SVG paths; no charting dependency is needed for a two-column flow.
- Animate band widths between trace steps so a reader sees the load ramp.

## Acceptance checks

- A unit test asserts the sum of band widths on each side is equal for every step (the identity, drawn).
- Bands under 2 px get a minimum width and a marker so a small loss is still visible.

## Risks and open questions

- A minimum band width distorts proportion; label any band drawn larger than scale.
