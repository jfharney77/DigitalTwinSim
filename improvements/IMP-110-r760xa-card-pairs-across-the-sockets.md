# IMP-110 DellPowerEdgeR760xa: draw the six card pairs, four of them crossing between the processors

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** M
- **Scope:** `DellPowerEdgeR760xa/frontend`

## Problem
The twin makes two claims. The first, that the cards heat the processors' air, has arrows on the map. The second, that four of the six card pairs cross between sockets with or without a bridge, is a telemetry row reading "4 of 6". In `e2e/artifacts/DellPowerEdgeR760xa/poweron-exchange.png` the build is "Four double-width, bridged pairs" and no bridge is drawn; the ownership is in small words on each card. `ChassisView.tsx` receives `riseC` and no pair data. `ExchangePanel.tsx` draws the hops of one exchange algorithm, which is a different question.

The arrow label is also adrift: "+17.0 K" sits beside the drive bay, left of the arrows it describes.

## Proposed change
Draw the pairs as curves in the gap right of the drive bay, joining the cards' right edges. A pair on the same riser is a short solid curve. A pair on different processors is dashed and passes through a marked line halfway down the chassis labelled "between processors". With four cards the reader can count two solid and four dashed.

A bridged build adds a solid block joining the two cards of each bridged pair on their facing edges. The four dashed curves do not change, which is the point.

Curves appear from the step where `peerPairsTotal` is above zero. Move the temperature label onto the middle arrow's shaft.

## Implementation steps
1. Derive the pairs from `build.cards` (slot and `cpu`) in a pure helper and compare the totals with `peerPairsCrossSocket` and `peerPairsBridged`.
2. Draw curves and bridges in `ChassisView.tsx` from an optional prop; the anatomy and isometric views stay plain.
3. For the twelve-card build draw one dashed band between the two groups with "36 of 66" from the trace, not 66 curves.
4. Place the rise label in `Airflow` so it clears the fan names.

## Acceptance criteria
- Dashed curves equal `peerPairsCrossSocket` and bridge marks equal `peerPairsBridged` on every step of the double-width builds.
- Switching between the bridged and unbridged builds changes only the bridge marks.
- The rise label overlaps no region name.
- `scripts/smoke.sh DellPowerEdgeR760xa` passes.

## Risks
The curves show which pairs cross, not the copper route, and the hint must say so. The gap is six units wide beside the drive bay and three beside the fans, so curves may need to nest. The two-card build has one card on each processor, so its only pair is dashed. Twelve A2 cards make 66 pairs with 36 crossing, and two of those cards sit in the rear risers.
