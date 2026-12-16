# IMP-037 compose: keep seam identities and injected config inside their cards

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** S (<2 h)
- **Scope:** compose/frontend

## Problem
In `e2e/artifacts/compose/seams.png` the identity, tolerance and test rows overflow their cards: C1's identity runs into C2's card, C3's test path overprints C4's labels, and the right-hand column runs off past the panel edge. In `chain-factory-fed.png` the "What the adapter injected" panel prints raw JSON (`segments = [{"startH":0,"endH":721,...`, `facts = {"fedGpuPeakW":1400,...`) that spills past the right edge of the column.

## Proposed change
- Seam cards: the label/value grid gets a value column that can shrink, and long identifiers wrap. Test paths break after `::` onto a second line in the monospace face. Cards become one column below about 1100 px.
- Injected panel: scalar config values stay as `name = value` rows. A list or object value renders as a compact table: for `segments`, one row per segment with start hour, end hour, token scale and the flags; for `facts`, one row per key. A "Show raw" toggle keeps the exact JSON in a scrolling box no wider than the column.

## Implementation steps
1. In `compose/frontend/src/styles.css`, set `min-width: 0` and `overflow-wrap: anywhere` on the seam grid's value cells, and use `grid-template-columns: repeat(auto-fit, minmax(420px, 1fr))` for the cards.
2. In `compose/frontend/src/components/InjectedPanel.tsx`, branch on value type and add the small table and the toggle.
3. Extend `compose/frontend/smoke.json` routes for the seams page and the factory-fed chain.
4. Add a layout assertion to a browser check: no element on those routes has `scrollWidth` greater than its card's width.

## Acceptance criteria
- At 1440 px and 390 px no text on the seams page crosses a card border.
- The injected panel never widens the page.
- The raw JSON is still reachable.

## Risks
The segment table's columns depend on the adapter's shape; unknown keys must fall back to the raw view, not be dropped.
