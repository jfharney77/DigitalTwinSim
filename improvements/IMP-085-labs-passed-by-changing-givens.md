# IMP-085 Close two lab shortcuts: an empty start battery, and an array that never fills

- **Category:** Correctness
- **Visual:** no
- **Priority:** P2
- **Effort:** M (2-6 h)
- **Scope:** `DellAlienware/backend/app/labs.py`, `PhysicsStorage/backend/app/labs.py`, `twinkit/testing.py`

## Problem
`twinkit/labs.py` states the rule: every constraint is a measured criterion, because "the grader never trusts the client about what the learner did". Two labs give a starting condition that no criterion measures. In each, I posted the lab's own `start` body to `POST /api/labs/{id}/grade` with one value changed.

- `DellAlienware` `charge-play-quiet`: the start fails at 30 % charge with score 51, on pack gain alone (47.8 points against 49.5). With only `startBatteryPct: 0` it passes with score 100 on the 280 W adapter it started with. The goal says "You arrive with a low pack" and the hints teach finding more headroom with a bigger adapter; a hint also says to start below 45 %, but nothing sets a lower end.
- `PhysicsStorage` `same-load-fuller-array`: changing only `workload.ingestTbDay` from 60 to 0 passes with score 70. The goal is a constant load "for two weeks while ingest fills it ... End the run as full as you can". Ingest is the intended dial (the reference uses 50), but no criterion requires any filling, so a run that avoids the problem passes.

Both values are reachable with the ordinary sliders (`PowerControls.tsx` allows 0 to 100 % charge; `PhysicsStorage/frontend/src/App.tsx` allows 0 to 100 TB/day). The `GAMING_ATTEMPTS` lists cover "start nearly full" and "zero load", not these opposites.

## Proposed change
Add `startBatteryPct >= 30` to the Alienware lab, and `finalUsedPct >= 60` (the value its objective already treats as worth nothing) to the Storage lab, each with its constraint sentence at reading levels 1, 3 and 5.

Add a shared check that hunts for the same hole: for every lab, take the failing start, move one environment or workload number at a time to its slider's ends and midpoint, and fail if that alone passes. A lab whose intended lever is such a number lists it as an allowed lever.

## Implementation steps
1. Both metrics look already measured (`startBatteryPct`, `finalUsedPct`); confirm in each `measure()`.
2. Add the criteria, the constraint prose and the two gaming attempts.
3. Add the one-change sweep to `assert_lab_invariants` in `twinkit/testing.py`, with its negative case so the mutation test stays clean.
4. Run it over all lab apps and settle each hit.

## Acceptance criteria
- The two changed bodies score below 70.
- Both reference solutions still score as before.
- The sweep passes on every lab app.
- `pytest twinkit Learn DellAlienware PhysicsStorage` passes.

## Risks
The sweep may show that a lab intends the number as a lever (retention days in `PhysicsDataDomain` passes this way and looks deliberate). I did not trace why the Alienware pack gains more from an empty start, or what fill a zero-ingest run ends at.
