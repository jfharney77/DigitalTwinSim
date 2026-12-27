# TI-087 DellPowerProtectOne: extending retention from 30 to 60 days does not give 60 days of history until 60 days have passed
- **Category:** Visual
- **Priority:** P2
- **Status:** Proposed
- **Effort:** S
- **Added:** 2026-12-12

## Summary
The auditor in the `change` step asks for copies to be kept 60 days. The edit is made
once, but it applies to new copies, so the history on the shelf stays 30 days until day
30 after the edit and reaches 60 only on day 60. Capacity follows the same curve. A
strip under the trace draws one tile per daily copy, shaded by the rule it was written
under.

## Current state
`DellPowerProtectOne/backend/app/engine.py`, step `change`: retention goes from 30 to 60
days, `policyRevision` becomes 2, the prose says the storage unit applies it to new
copies and copies already locked keep at least their written period. `PolicyState` has
no dates or copy ages, and nothing draws history depth. `window.py` (DCI-179) is about
update windows.

## Proposed design
Add pure `history.py`: daily copies, retention `old` before day 0 and `new` after;
`copies_on(day)` and `oldest_age(day) = max(old, min(day, new))` once the system has run
at least `old` days. A `RetentionStrip` component on the trace's `change` step with a
day slider: tiles by age, two hatchings for the two rules, a marker at the auditor's 60
days, and the count of copies (30 rising to 60). Include the reverse edit (60 to 30):
locked copies still keep 60, so capacity falls only as they age out. Trace and digests
unchanged; the panel is a separate `GET /api/history`.

## Implementation steps
1. Confirm whether the product can extend the lock on copies already written (Retention
   Lock allows extending a lock on Data Domain; check whether the policy edit does it).
   If it can, add it as a second button and say which is the default.
2. Write `history.py`, tests, route, component and leveled captions.
3. Add one sentence to the step's prose giving the date the requirement is first met.

## Acceptance criteria
- Days 0 to 30: oldest age 30, 30 copies.
- Day 45: oldest age 45, 45 copies.
- Day 60 onward: 60 and 60.
- Every tile's age is at most the retention of the rule it was written under.
- `GET /api/policy` (the trace) is byte-identical; the strip is readable without colour.

## Sources to confirm
To confirm: Dell's behaviour for existing copies when a policy's retention changes, in
Data Manager's documentation. Daily cadence and the periods are illustrative.

## Risks
If Data Manager offers to apply the new retention to existing backups, the headline is
conditional. Step 1 decides the wording.
