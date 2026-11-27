# 37. Give every scenario app a real trace profile

- **Category:** Verification
- **Effort:** small (a day or two)
- **Status:** built 2026-11-27 — bare profiles 21 → 0; every product map of the multi-map apps is checked. `PhysicsME5` already had a contract test (the spec's claim was stale); a stronger one was added.

## Problem

Seventeen scenario apps declare a bare `TraceProfile()`, which reduces `assert_trace_invariants` from six checks to two, and `PhysicsME5` has no engine-to-map contract test.

## Proposal

Fill in each profile and add the missing contract test.

## Design notes

- Declare phases, the anatomy and the clock field for each app.
- Make a bare profile an error unless the call passes `allow_bare=True` with a reason.
- Add `test_region_keys_match_map` to `PhysicsME5`.

## Acceptance checks

- No call site uses a bare profile without a stated reason.
- Each app's test count for trace invariants rises to six.

## Risks and open questions

- Some physics traces have no phases; the profile needs an explicit "no phases" option.
