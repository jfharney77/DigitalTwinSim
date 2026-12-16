# IMP-073 Deep links should work in an open tab and say when they name something that is gone

- **Category:** Correctness
- **Visual:** no
- **Priority:** P2
- **Effort:** M (2-6 h)
- **Scope:** `packages/twin-ui`, narrative twin `App.tsx` files

## Problem
123 `App.tsx` files mount `TourPlayer`. 116 of them carry the comment "Deep-link into the guided tour: /#tour/<stepId>. Read once, at load." and keep the value in a ref. `TourPlayer` reads `initialStepId` once, on mount, so a `#tour/<id>` link followed or pasted in a tab already on that twin does not move the player. `DellPowerStore` fixed this by remounting on a `tourKey` (`App.tsx`, the `onHash` handler); only a few others did.

A link that names nothing also fails silently. `scenarioFromHash()` returns the default scenario for an unknown id, so a reader following an old failure link sees the happy path with no notice. An unknown tour step opens beat one. 11 `App.tsx` files additionally hard-code the accepted ids in a `SCENARIO_IDS` array (`DellPowerEdgeR760`, `DellPowerStore`, `NvidiaTriton` and others), so a scenario added in the backend is refused by its own frontend until someone edits the list.

## Proposed change
One hook, `useTwinHash()`, in `packages/twin-ui`: it parses the hash into page, tour step, step, phase and scenario, updates on `hashchange`, and returns a `missing` value when the id is not in the data that loaded (scenario ids from `GET /api/scenarios`, step ids from the tour). The page shows one line in the existing notice style: "This link names a scenario this twin does not have. Showing the normal run." The address bar is left as it was.

## Implementation steps
1. Write the hook, with the parsing as a pure function and a unit test under `scripts/test_frontends.sh`.
2. Replace the copied helpers in the twins with a codemod; pilot on `NvidiaMIG`, which has tour, scenarios and labs.
3. Delete the `SCENARIO_IDS` arrays.
4. Add a browser check in `e2e/` that loads a twin, then changes only the hash.

## Acceptance criteria
- Setting `location.hash = "tour/<second id>"` on an open twin moves the player.
- `#scenario=nope` and `#tour/nope` show the notice.
- No `App.tsx` contains a `SCENARIO_IDS` literal.
- Every existing `smoke.json` route still passes.

## Risks
The `App.tsx` files differ (labs, planners, extra routes such as `#plan`), so the codemod needs a manual pass. The hook must leave `#run=` and `#lab=` to their current owners.
