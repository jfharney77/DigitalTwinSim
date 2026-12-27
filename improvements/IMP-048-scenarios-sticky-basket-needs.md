# IMP-048 scenarios: show need coverage and the site's power meter inside the sticky basket

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** M (2-6 h)
- **Scope:** scenarios/ (shop.js, shop.css)

## Problem
The buyer's needs are cards at the top of `scenarios/scenario.html`; the product list below is long (the AI pod page rendered 8,333 px tall at 1440 px, 15,933 px at 390). Only the basket is sticky (`shop.css` line 41), and it shows lines, money and a budget bar. So while adding products the reader cannot see which needs are now covered. The site power limit is only text, "0 of 80 kW" (`shop.js` line 191), on a card that has scrolled away, although it is the constraint that brief turns on.

## Proposed change
In the basket panel:
- A "Needs" checklist: one row per need with an empty ring or a tick and its short title; clicking a row scrolls to that need's card.
- A meter for each site limit under the budget bar: "Power in the row, 44 of 80 kW", filled in segments, one segment per product line. Over the limit, the excess is hatched red past a marked limit tick and the word "over" appears. Liquid-only products show a drop mark when the brief forbids a water loop.
- Adding a product that completes a need flashes that row once (no flash under reduced motion).
On phones the panel collapses to a bar fixed at the bottom: money, needs "2 of 6", power, and a button to expand.

## Implementation steps
1. Return the needed per-line power contributions from `evaluate.js` (pure; extend its node tests).
2. Render the checklist and meters in `shop.js`, reusing the result object already computed for the top cards.
3. Style in `shop.css`, including the bottom bar under 700 px.
4. Add a browser check: press "Show one basket that works" and assert every row is ticked.

## Acceptance criteria
- With the basket visible, every need's state and every site limit is visible without scrolling on a 900 px tall window.
- Over-limit is shown by shape and word as well as colour.
- `pytest scenarios` passes.

## Risks
Some briefs have six needs plus limits; the panel needs its own scroll on short windows. All prices and kW stay labelled illustrative.
