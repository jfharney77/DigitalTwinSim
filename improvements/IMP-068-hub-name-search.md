# IMP-068 Find a twin by name on the front page, and keep the filtered view in the address

- **Category:** Product
- **Visual:** no
- **Priority:** P2
- **Effort:** S (<2 h)
- **Scope:** `index.html`

## Problem
`index.html` lists every component with a frontend port (142 in `components.json` today) and offers only two chip rows, family and status (lines 89-92 and 197-229). There is no text field. A reader who wants "R6715" or "PowerProtect" scans the grid or uses the browser's find, which also matches other twins' descriptions and does not narrow the grid. Former product names are recorded as `aliases` in `components.json` but the page ignores them. The chosen chips live only in the `chosen` variable (line 181), so a filtered view cannot be linked, bookmarked or restored with the back button. `glossary.html` searches passages inside the twins; it is not a way to pick a twin from the list.

## Proposed change
Add a labelled search field above the chip rows. It filters the cards as the reader types, matching the component name, `aliases`, `description` and family. Words are matched independently and all must be present. Spaces are optional in names, so "poweredge r670" finds `DellPowerEdgeR670`. When the match came from an alias, the card shows "formerly <alias>" under its name.

The field combines with the two chip rows. The existing `#shown` line reports the count, and its empty state names what to clear.

The query and both chips are written to the hash with `history.replaceState` (`#q=r670&family=server&status=built`) and read on load and on `hashchange`. `/` focuses the field and `Esc` clears it, matching the keys `glossary.html` already uses. When nothing matches, offer one link: "Search inside the twins for <query>", pointing at `glossary.html#q=<query>`.

## Implementation steps
1. In `index.html`, add the input and a `data-search` string on each card built by `card()`.
2. Extend `apply()` to test the query; extract the match function between `search-core` style markers so node can test it.
3. Add hash read and write.
4. Add a small test beside `twinkit/tests/test_glossary.py` that runs the match function under node against `components.json`.

## Acceptance criteria
- Typing "r670" leaves exactly the cards whose name, alias or description contains it.
- Each recorded alias finds its component.
- Loading `index.html#q=power&family=storage` shows the same set as typing and clicking it.
- The count line is announced once per change (it is already `aria-live`).
- The page still works on the hosted build, where `twin-hosted.js` rewrites card links.

## Risks
Descriptions are long and contain many model names, so a short query can match more cards than expected. Sorting name matches first would help; it changes card order while typing, so test whether that reads as a jump.
