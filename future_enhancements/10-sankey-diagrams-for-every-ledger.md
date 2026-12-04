# 10. Sankey diagrams for every ledger

- **Category:** Visual
- **Effort:** medium (about a week)
- **Status:** built 2026-12-03 for the five named twins — `LedgerFlow` (`packages/twin-ui/src/components/ledgerflow/`, hand-written SVG, pure layout in `layout.ts`) draws `{from, to, value}` rows with the counterfactual beneath on one scale, eases between steps, and draws a band under 2 px at 2 px with a diamond marker and a note. `DellIR7000`, `NvidiaKyber800VDC`, `NvidiaDLSS`, `DellPowerEdgeXE9685L` and `PhysicsCDU` declare their ledgers in `backend/app/viz.py`; each node's total is its own trace field and `tests/test_viz.py` holds it to the sum of its bands. Left out: every other twin with a ledger; only Kyber has a counterfactual in its trace to draw; PhysicsCDU's ledger is a single band, because its trace books heat in and heat removed as one figure.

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
