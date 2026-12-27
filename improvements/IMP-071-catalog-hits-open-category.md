# IMP-071 A catalog search result should open the category it quoted, not the top of the page

- **Category:** Interaction
- **Visual:** no
- **Priority:** P2
- **Effort:** M (2-6 h)
- **Scope:** `scripts/gen_glossary.py`, `*/frontend/src/components/CatalogPage.tsx`

## Problem
`glossary-index.json` holds 1093 catalog passages, one per category with its options. All of them that carry a link point at the bare page: 1071 at `#components` and 20 at `#capabilities`. A reader who searches for a part, gets a hit titled with a category, and clicks it lands at the top of a long catalog and has to find the category again. Step and tour hits already land on the exact passage (`#step=N`, `#tour/<id>`), and use cases accept `#usecases/<id>` (`DellPowerEdgeR760/frontend/src/components/UseCasePage.tsx`, the `caseId` initial state). Catalog categories have DOM ids (`cat-<id>` in `CatalogPage.tsx`) and a `jump()` function, but no hash route reaches them.

## Proposed change
Accept `#components/<categoryId>` and `#capabilities/<categoryId>`. On load and on `hashchange`, once the catalog has arrived, scroll to the section, set it active (which lights its regions on the floorplan) and move focus to its heading. Choosing a category from the side index rewrites the hash with `history.replaceState`, so the address names what is on screen and can be shared. An unknown id leaves the page at the top.

`gen_glossary.py` then writes the category id into each catalog passage's link, and only for twins whose `CatalogPage.tsx` reads it, the same way `_routes()` already checks `App.tsx` before emitting a hash.

## Implementation steps
1. Put a `useHashSection(prefix, ready, onFound)` hook in `packages/twin-ui`.
2. Call it from each `CatalogPage.tsx`; give the section heading `tabIndex={-1}`.
3. Teach `_routes()` to detect the hook and `gen_glossary.py` to append `/<id>`.
4. Regenerate `glossary.json` and `glossary-index.json`.
5. Add one `#components/<id>` route to the `smoke.json` of a few pilot twins.

## Acceptance criteria
- Every catalog passage link from a twin with the hook ends in a category id that exists in that twin's `GET /api/catalog`.
- Opening such a link shows the category heading within the viewport.
- Reloading keeps the position.
- `gen_glossary.py --check` passes.

## Risks
The catalog pages are copies with local differences, so a codemod will miss some; the generator's detection step keeps those on the old link rather than breaking them.
