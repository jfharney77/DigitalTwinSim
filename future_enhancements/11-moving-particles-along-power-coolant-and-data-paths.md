# 11. Moving particles along power, coolant and data paths

- **Category:** Visual
- **Effort:** medium (about a week)
- **Status:** built 2026-12-03 — `FlowLayer` and `FlowLegend` in `packages/twin-ui/src/components/flowpath/` draw CSS `stroke-dashoffset` markers along an anatomy's optional `flowPaths` (`twinkit/flow.py`), with speed and spacing read from a trace field. Adopted on three twins: `DellIR7000` (coolant, power), `DellPowerSwitchSN6000` (data) and `NvidiaKyber800VDC` (power); `e2e/run_check.sh flowpath <Twin>` runs both acceptance checks. No other twin has flow paths yet, and the tour stage does not draw them.

## Problem

Active regions light up, but nothing shows direction or rate. Whether coolant is flowing, which way a packet goes and how much faster one path is than another are all left to the caption.

## Proposal

Add a `FlowPath` layer to the map components: small markers travel along an SVG path at a speed and density derived from a trace field (litres per minute, gigabits per second, amps).

## Design notes

- Use `stroke-dashoffset` animation on a dashed path where possible; it costs nothing per frame and needs no JavaScript loop.
- Honour `prefers-reduced-motion` by showing static arrowheads and a rate label instead.
- Paths come from the anatomy as data (several twins already carry `links` or `paths`), never from frontend constants.

## Acceptance checks

- With reduced motion set, no element animates (Playwright check).
- Zero flow draws no markers; the test steps to a no-flow state and counts them.

## Risks and open questions

- Speed is illustrative; add one line in the legend saying faster means more, not a measured velocity.
