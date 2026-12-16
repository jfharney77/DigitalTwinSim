# IMP-075 Customer setup walkthroughs and diagram links work only by sight and mouse

- **Category:** Accessibility
- **Visual:** no
- **Priority:** P2
- **Effort:** M (2-6 h)
- **Scope:** `CustomerSetup/shared/setup.js`, `CustomerSetup/*/setup.html`, `CustomerSetup/tests`

## Problem
`CustomerSetup/shared/setup.js` drives the deployment diagrams.

- The walkthrough writes each step into `.wt-text` with no `aria-live`, so pressing Next is silent to a screen reader.
- Blocks are linked to table rows by hover (`mouseenter` on rows) and click (on SVG groups). Neither rows nor groups are focusable, so a keyboard user gets neither direction.
- Each diagram is `<svg role="img" aria-label="... setup diagram">` (for example `RHB-Bank/setup.html`), which hides all the text drawn inside it. The label names the diagram and describes nothing.
- The arrow-key handler is attached to `document` and calls `preventDefault` for every Left and Right outside form fields, which blocks horizontal scrolling of a wide diagram or table.

## Proposed change
Give the walkthrough text `role="status"`, prefixed with "Step 2 of 6". Make each linked row focusable and spotlight on focus as well as hover. Make each SVG group with rows a button (`role="button"`, `tabindex="0"`, a `<title>` taken from the row's first cell) that acts on Enter and Space, and move focus to the first matching row. Change the diagram to `role="group"` and add `aria-describedby` pointing at a visually hidden list built from the rows: block, twin, basis. Limit the arrow keys to events inside `.diagram` or `#walkthrough`.

## Implementation steps
1. Edit `initWalkthrough` and `initCrossLinks` in `setup.js`.
2. Add the focus styles to `setup.css`.
3. Change `role="img"` in each `setup.html`; add a check to `CustomerSetup/tests/test_links.py` so new pages follow.
4. Check the pages from `CustomerSetup/scripts/serve.sh` and as copied by `scripts/build_site.sh`.

## Acceptance criteria
- Every `data-wt` group that has a table row is reachable by Tab and activates with Enter.
- Each walkthrough step is present in a live region.
- Right arrow with focus on a table cell scrolls and does not advance the walkthrough.
- `test_walkthrough_focus_names_exist` and `test_row_refs_name_real_groups` still pass.

## Risks
`setup.js` also runs on the `Learn/` and `scenarios/` pages; the new behaviour must stay inside its existing guards. Groups drawn as connectors have no useful name and should stay unfocusable.
