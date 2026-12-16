# TI-082 NvidiaVeraRubinNVL72: the part that replaced the cables cannot be replaced alone, and swapping it disturbs all ten joins
- **Category:** Scenario
- **Priority:** P2
- **Status:** Proposed
- **Effort:** S
- **Added:** 2026-12-12

## Summary
The trace shows the cheap repair: a bay module swapped in 40 s with two joins disturbed.
A second scenario shows the dear one: a fault in the manifold-and-midplane assembly. All
five modules come out and go back, all ten internal mates are remade, all five liquid
joins are reopened, and the whole tray is retested. In a cabled tray the same electrical
fault could be one cable.

## Current state
`NvidiaVeraRubinNVL72/backend/app/usecases.py` (line 221) lists "a midplane fault: every
module comes out first" under Not covered. `engine.py` has `tray_ledger`,
`service_seconds(module, design, moves)` and `disturbed`, all per module. `scenarios.py`
holds only `module-not-seated`.

## Proposed design
Add scenario `midplane-fault` to `scenarios.py`: `drain`, `remove` from rack, `strip`
(five modules out), `swap-assembly`, `repopulate`, `retest`, `return`. Every figure
comes from the existing ledger: parts seated falls to 0 and returns to 6,
`mates_made_total` rises by 10, `unverified` holds 10 until the test. A comparison panel
sets the two faults side by side for both designs: hands-on seconds, joins disturbed,
liquid joins opened, spare part needed. The cabled column assumes the fault is one cable
(stated). The honest result is mixed: hands-on time for the assembly swap (12 moves of
20 s, 240 s) is close to a single cable's remove and refit (2 x 140 s), but it disturbs
ten joins against one. Default trace unchanged.

## Implementation steps
1. Add `assembly_service_seconds(design)` in `scenarios.py`, built on
   `assembly_seconds`.
2. Add the steps, leveled copy, `#scenario=midplane-fault`.
3. Update the use-case line to point at the scenario.
4. Tests and smoke route.

## Acceptance criteria
- Internal cables read 0 and no hose appears on any midplane-design step.
- Joins remade equals 10 and `unverified` is 10 before retest, 0 after.
- The tray is never in service with an unverified mate.
- Midplane assembly swap is 240 s of hands-on time under the model's constants.
- The default and `module-not-seated` traces are byte-identical.

## Sources to confirm
NVIDIA publishes no service procedure, time or failure rate for the assembly; MGX 1.2
section 5.5 gives the part list only. Confirm whether that assembly is one
field-replaceable unit before saying so. All seconds are the twin's.

## Risks
If the assembly is really two replaceable parts, the scenario overstates the cost. Label
the single-unit assumption in the first step.
