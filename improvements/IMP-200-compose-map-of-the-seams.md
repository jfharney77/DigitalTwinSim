# IMP-200 compose: open "The seams" on one drawing of which engine feeds which, with the loop visible

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** M
- **Scope:** compose/frontend/src/components/CouplingList.tsx, a new SeamMap.tsx

## Problem
The seams page explains how nine couplings join the engines, and shows it as nine text cards (`e2e/artifacts/compose/seams.png`). Each has a paragraph and seven rows of facts; the route is a small grey line such as "PhysicsStorage → PhysicsCompute". The structure is never visible: PhysicsCompute is in four of the nine, C1 and C2 form a loop between the same two engines, C8 gathers four engines into the factory, and C5, C6, C7 and C9 stand apart. To find this a reader must hold all nine routes in mind.

The served coupling list already carries what a drawing needs: `source`, `target`, `sourceFields`, `targetInputs`, `units` and `closedWith` (`compose/catalog.py`).

## Proposed change
A map at the top of the page, above the cards:

- One box per engine, with the twin's own short name, placed left to right from where a quantity starts to where it ends. PhysicsAIFactory sits at the right.
- One arrow per coupling, labelled with the quantity in words and its units ("heat, W to kW") and its id. C1 and C2 are drawn as a closed loop with a loop mark.
- C8 takes its four inputs through one joint, so it reads as one coupling with several sources.
- Pointing at or focusing an arrow highlights its two ends and shows the identity asserted and its tolerance in a line under the map; choosing it scrolls to its card. Choosing a box lights every coupling it takes part in and links to the twin.
- On a chain's page the same map appears small with only that chain's arrows lit.

Nothing flows or pulses: this is a diagram of contracts, not a run. On phones it is a vertical list of the same arrows.

## Implementation steps
1. Split the `source` string of C8 into a list. Prefer a served `sources` field to parsing the "+" and "⇄" signs.
2. Write a fixed, hand-set layout table for the engines, with a test that every engine in the catalog has a place.
3. Draw `SeamMap` with focusable arrows and text alternatives.
4. Add it to the `#seams` smoke route.

## Acceptance criteria
- All nine couplings appear, each with the same ends as its card.
- No arrow crosses an engine box or another arrow's label at 1440 px.
- Adding a coupling with an unplaced engine fails a test.

## Risks
A hand-set layout needs care as couplings are added. A short quantity label does not exist in the data today and must be written for each coupling. IMP-037 fixes the cards' overflowing text and should go first, since it touches the same component.
