# TI-095 DellPowerEdgeMX7000: move a healthy sled to another slot to test it and it becomes that slot's server

- **Category:** Scenario
- **Priority:** P2
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
"Identity stays with the slot" is shown only in its helpful direction. The same rule bites in the most natural troubleshooting move:
swap sleds to see whether the fault follows the sled or stays with the bay. The moved sled takes the new slot's addresses and boots
the new slot's volume, and its own workload is now nowhere.

## Current state
`DellPowerEdgeMX7000/backend/app/engine.py` varies only slot 3. `presented_identities(slot, state, tag, deployed)` already depends on
the slot and not the tag, and `count_identities_changed` compares each slot with step 0, so a moved sled scores 0 while server 4 is gone.
There is no `?scenario=` and no count of workloads (slot volumes) being served.

## Proposed design
Engine: `simulate(scenario=None)`, None byte-identical. Scenario `test-by-swapping`: sled in slot 3 faults; the operator pulls it, then
moves healthy sled 4 (tag MXA1004) into bay 3; slot 3's profile deploys to it; it logs in with slot 3's WWPNs and boots volume 3; bay 4
is now empty, so volume 4 has no server; the operator moves it back and slot 4's profile applies again.
New computed counters: `workloadsRunning` (distinct slot volumes with a booted sled) and `sledsWearingAnotherIdentity`.
Running count goes 4, 3, then stays 3 after the move (one server down became a different server down), and reaches 4 only when a
replacement is seated. The closing line states the test that costs nothing: put the replacement, or a spare sled, in bay 3 instead.
UI: the existing four lanes; draw the sled's tag travelling and keep the profile strip still.

## Implementation steps
1. Confirm from the OME-Modular guide what happens when a sled that already carries slot 4's profile is inserted into an attached slot 3.
2. Add a `volume` per slot and the two counters (pure functions over slot states and tags).
3. Scenario rows, routes, picker, digest, smoke entry.
4. Prose at five levels, naming the illustrative tags and timings.

## Acceptance criteria
- Default digest unchanged.
- After deployment, sled MXA1004 in bay 3 presents exactly `pool_identities(3)`.
- `identitiesChanged == 0` on every step while `workloadsRunning == 3` after the move, so the test shows the old counter cannot see it.
- With bay 4 empty no identity of slot 4 is on the wire and all 16 stay reserved.
- `neighboursDisturbed` counts slot 4 on the step it is pulled.

## Sources to confirm
- Dell OME-Modular user's guide, slot-based deployment (the README cites it through search excerpts; this behaviour needs the text itself),
  including whether the chassis forces a power cycle or asks first. Not read for this spec.
- All timings are estimates.

## Risks
- If Dell blocks deployment to a sled that moved, the lesson changes to "the move is refused"; write whichever the guide says.
- Do not call it data loss: the volume is intact, only unserved.
