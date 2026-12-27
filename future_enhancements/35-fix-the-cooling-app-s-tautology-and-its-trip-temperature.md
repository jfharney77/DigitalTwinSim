# 35. Fix the cooling app's tautology and its trip temperature

- **Category:** Verification
- **Effort:** medium (about a week)
- **Status:** built 2026-11-27 — the balance test rebuilds each side independently and fails on a 1% error; cold-plate resistance 0.18 → 0.5 K/kW and trip 65 → 87 °C (estimates inside published ranges). The flagship lesson survived only on hotter water (30 °C); two other lessons reversed. The heat exchanger's UA is still unrealistic (about a 30 K approach) and was left alone.

## Problem

`PhysicsCDU`'s headline heat-balance test compares a value with itself, and the app trips silicon at 65 °C because its cold-plate thermal resistance is about four times too low. The flagship lesson (coordinated capping against a trip cascade) pivots on that number.

## Proposal

Rewrite the test to compare independently computed sides, and re-derive the two constants from published cold-plate figures.

## Design notes

- Compute secondary heat from flow, specific heat and measured temperature rise, and primary heat likewise, each from the trace's own fields.
- Source a thermal resistance and a junction limit; if none can be sourced, keep them as estimates but choose values in the published range and say what range.
- Re-run the guided scenarios and re-pin their acceptance numbers.

## Acceptance checks

- Perturbing the engine's heat exchanger term by 1% fails the balance test.
- The uncoordinated cascade still over-sheds with the corrected constants, or the lesson is rewritten to what the physics shows.

## Risks and open questions

- The lesson may weaken with honest constants; that is a finding, not a failure.
