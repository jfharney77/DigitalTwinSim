# IMP-080 Send or print a buying basket, and stop one button from silently replacing it

- **Category:** Product
- **Visual:** no
- **Priority:** P2
- **Effort:** M (2-6 h)
- **Scope:** `scenarios/`

## Problem
A basket in `scenarios/` exists only in one browser: `loadCart` and `saveCart` in `shop.js` use `localStorage["scenario-cart-<id>"]`. A student cannot hand in an answer and two people cannot compare two. There is no export or print view, so the outcome of the exercise (lines, total, needs met, limits broken) cannot leave the page.

"Show one basket that works" sets `cart = {}` and copies in the reference solution (`.basket-actions` handler), then saves it. A reader who has spent ten minutes on their own basket loses it with one press, and "Empty the basket" does the same. Neither can be undone.

## Proposed change
- "Copy link to this basket": `scenario.html?id=law-firm#basket=DellXPS14:6,DellThinClient:10`. Opening it shows that basket. If the viewer had their own basket for the brief, a line says so and offers to switch back. Unknown twins and quantities outside 1-999 are dropped, with a count.
- "Print this proposal": a print stylesheet that keeps the brief, the basket table, the total against budget, each need and limit with its status, the notes on poor fits, and the statement that all prices and kW figures are illustrative. It omits the catalog.
- Before either destructive action, keep the previous basket and show "Put my basket back" until the next change.

## Implementation steps
1. Add pure `encodeBasket` and `decodeBasket` beside `evaluate.js`.
2. Wire the link, the restore line and undo in `shop.js`.
3. Add `@media print` rules to `shop.css`.
4. Test the round trip and hostile input under node in `scenarios/tests`.

## Acceptance criteria
- A basket link round-trips to the same total and verdict in a fresh profile.
- Opening a link does not overwrite a stored basket until the reader changes it.
- After the reference button, "Put my basket back" restores the previous lines exactly.
- Print preview fits the law-firm brief's basket on two pages or fewer and contains the word "illustrative".

## Risks
Links break when a twin is renamed; `components.json` aliases could be consulted by `gen_catalog.py` to map old names.
