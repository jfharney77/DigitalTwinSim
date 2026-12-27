# TI-053 DellSmartFabricManager: a fix typed into a switch at night survives only until the next push
- **Category:** Scenario
- **Priority:** P2
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
The trace ends at a first faithful build. The declared-fabric idea is tested afterwards, when
someone changes a switch by hand and the declaration does not know.

## Current state
- `DellSmartFabricManager/backend/app/engine.py`: `pushed` and `typed` lines per switch;
  `switchesConfiguredByHand` is 0 on every step and the state model refuses another value. Phases end
  at `operate`.
- README: drift belongs to the unbuilt `DellAutomationStudio` spec and is not taken here.
- DCI-159 plans recabling; it does not touch configuration drift.

## Proposed design
`GET /api/intent?scenario=hand-fix-at-night&policy=overwrite|adopt|flag`.
Steps: operating; a leaf port is flapping and an engineer types a line disabling it; the manager's
next read sees a running config that differs (if it reads it, to be confirmed); a later intent
change triggers a push.
- `overwrite`: the port comes back and flaps again.
- `adopt`: the line joins the intent with an owner and a reason.
- `flag`: push to that switch is held, others proceed, leaving two versions of intent live.
Two views as the twin already does for cabling: `linesDrifted` (truth) and `linesDriftKnown` (the
manager's last reading), with the gap between them while nobody has looked.
The scenario state is a separate model so the default's zero rule stays strict.

## Implementation steps
1. Read Dell's SFM material on configuration compliance or drift and record what it says.
2. Write the scenario on top of `derive_config`, plus list route and 404.
3. Diff table in `FabricTables.tsx`, leaf highlighted, five-level prose.
4. Note in the README how this differs from the AutomationStudio spec.

## Acceptance criteria
- Lines on each switch equal pushed plus typed at every step.
- `linesDriftKnown` lags `linesDrifted` until a read step.
- `overwrite` removes exactly the typed lines; `adopt` makes a later derive reproduce them.
- `flag` leaves other switches at the new intent and lists the held one.
- Default `/api/intent` is byte-identical.

## Sources to confirm
- Whether SFM detects or remediates drift, and how, is unverified. Label each policy as a design
  choice unless Dell states it.
- Port flap and read interval are illustrative.

## Risks
- If SFM does not read running configuration after deployment, say the drift is invisible to it,
  which is itself the lesson.
- Keep to one switch and one line so the map stays readable.
