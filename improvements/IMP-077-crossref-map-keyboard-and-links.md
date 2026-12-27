# IMP-077 The cross-reference map is 148 tab stops with no name search and no link to a selection

- **Category:** Accessibility
- **Visual:** no
- **Priority:** P3
- **Effort:** M (2-6 h)
- **Scope:** `crossrefs.html`

## Problem
`crossrefs.json` holds 148 nodes and 557 edges. In `draw()`, `crossrefs.html` gives every node `tabindex: 0`, so a keyboard user presses Tab up to 148 times to cross the map before reaching the side panel. There is no way to jump to a component by name; the only filters are family and relation. The page reads `#<id>` on load and selects that node, but `select()` never writes the hash and there is no `hashchange` listener, so a selection cannot be copied from the address bar and the back button does nothing. Edge hit paths have click handlers only (they are reachable through the side panel once a node is chosen).

## Proposed change
Make the map one tab stop with a roving tabindex. Up and Down move within a family column; Left and Right move to the nearest node in the next column; Home and End go to the column's ends; Enter selects. This is the pattern the twins' maps already follow in `useAccessibleMap.ts`.

Add a "Find a component" input with a `datalist` of node names. Choosing one selects it, scrolls it into view and moves focus to the side panel's heading.

Write `#<id>` (or `#<from>~<to>` for an edge) on selection with `history.pushState`, and handle `popstate` and `hashchange`.

## Implementation steps
1. In `crossrefs.html`, set `tabindex="-1"` on all nodes but the current one and add the key handler using the `column` and `row` fields already in the data.
2. Add the find input beside the filters.
3. Add hash writing and reading for nodes and edges.
4. Extend `e2e/crossrefs.check.mjs` with the tab count, a find, and back.

## Acceptance criteria
- From the relation chips, one Tab enters the map and the next leaves it.
- Arrow keys reach every node in a column.
- Selecting a node or edge updates the address; loading that address restores the selection.
- Back returns to the previous selection.
- A filtered-out family does not receive focus.

## Risks
The map scrolls sideways, so focus moves must call `scrollIntoView` with `inline: "nearest"`. The stage element itself is `tabindex="0"` for scrolling; merge the two stops so there is one.
