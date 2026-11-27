# 36. Negative tests for the shared invariant helpers

- **Category:** Verification
- **Effort:** small (a day or two)
- **Status:** built 2026-11-27 — 144 negative cases and a mutation test (216 mutants, 0 survivors) in the normal suite; five vacuous or skippable checks fixed in `twinkit/testing.py`.

## Problem

`assert_lab_invariants`, `assert_trace_invariants` and `assert_tour_invariants` guard hundreds of tests and have no tests of their own. An inverted check inside one would leave everything green.

## Proposal

Add `twinkit/tests/test_testing_negative.py`: for each rule a helper enforces, a minimal fixture that breaks only that rule and must raise.

## Design notes

- One fixture per rule, built by mutating a known-good fixture.
- Assert on the message as well, so the right rule fired.
- Add mutation testing over `twinkit/testing.py` as a scheduled job.

## Acceptance checks

- Every rule named in each helper's docstring has a failing fixture.
- Deleting any one check from a helper fails at least one test.

## Risks and open questions

- Fixtures drift from real traces; build them from a real twin's data.
