# 38. Property-based tests for the physics engines

- **Category:** Verification
- **Effort:** medium (about a week)
- **Status:** built 2026-12-05 — Hypothesis properties on every tick for the sixteen `Physics*` apps and `DellPowerEdgeR760Thermal` (`twinkit/proptest.py`, `tests/test_properties.py`, fixtures in `tests/regressions/`), 200 scenarios per property, derandomised. Thirteen engine findings are open as strict xfails: six crashes on input the model accepts and seven wrong values in range. No engine was changed.

## Problem

The conservation identities are asserted on a handful of authored scenarios. A scenario nobody wrote, such as zero load with a failed pump or an event at the last tick, is untested.

## Proposal

Use Hypothesis to generate valid scenarios and assert the identities on every tick of every one.

## Design notes

- Derive strategies from the pydantic `Scenario` models' own bounds.
- Properties: the power or heat balance, monotone counters, no negative quantities, determinism, and that validation errors never crash the engine.
- Save failing examples as regression fixtures.

## Acceptance checks

- Each physics app runs at least 200 generated scenarios in CI in under a minute.
- A seeded bug in a balance term is found within the budget.

## Risks and open questions

- Generation is random by nature; it lives in tests only and engines stay free of `random`.
