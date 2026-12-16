# IMP-092 Refuse or report scenario events that name a part or a time that does not exist

- **Category:** Correctness
- **Visual:** no
- **Priority:** P2
- **Effort:** M (2-6 h)
- **Scope:** `PhysicsMX7000`, `PhysicsCDU`, `PhysicsRackPower` backends, then the other event-driven apps

## Problem
The engines skip an event they cannot apply, and the API answers 200 with no note. Comparing each run with the same body without events:

| App | Event | Result |
|---|---|---|
| `PhysicsMX7000` | `kill-fan` index 99 | identical trace, empty log |
| `PhysicsMX7000` | `pull-sled` index -1 | identical trace, empty log |
| `PhysicsMX7000` | `lose-feed` at `atS: 99999` | identical trace, empty log |
| `PhysicsCDU` | `fail-pump` index 7, or no index | identical trace |
| `PhysicsRackPower` | `set-load` index 50 | identical trace, empty log |
| `PhysicsRackPower` | `move-load` with no phase | identical trace, empty log |

One case does the wrong thing instead of nothing. `PhysicsMX7000/backend/app/engine.py` picks the feed with `"A" if ev.index == 0 else "B"`, so `lose-feed` index 5 logs "AC feed B lost — 3 of 6 PSUs dark".

Such events arrive from `#run=` links, hand-written POSTs and lab submissions. A run that reads as "survived the pump failure" may never have had one.

## Proposed change
Validate events against the configuration before simulating. An index outside the parts present, a missing field the action needs, or `atS` beyond the run answers 422 naming the event's position, action and reason. Events that are valid but have no effect at that moment (restoring a healthy pump) stay accepted.

## Implementation steps
1. Add a pure `check_events(scenario)` beside each app's `validation.py`, with a table of the fields and index range per action.
2. Call it from the simulate and grade routes, so the Pyodide path gets it through the same functions.
3. Restrict feed index to 0 or 1.
4. Check every preset, guided scenario, lab solution and shared-link test passes it.
5. Repeat for the other apps with `events`, starting with `PhysicsFleet`, `PhysicsME5` and `PhysicsCompute`, which I did not probe.

## Acceptance criteria
- Each row above answers 422 with the reason.
- A test per action covers an out-of-range index.
- Golden digests are unchanged.

## Risks
An old saved link with a late event, for example after its duration was shortened in the UI, would start to be refused. If that happens in normal use, drop such events in the frontend before posting and say so there.
