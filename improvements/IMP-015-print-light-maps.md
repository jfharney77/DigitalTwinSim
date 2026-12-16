# IMP-015 Print the diagrams on white, with the current step's caption

- **Category:** Visual
- **Visual:** yes
- **Priority:** P3
- **Effort:** M
- **Scope:** packages/twin-ui/src/tokens.css, shell.css, map and chart CSS

## Problem
The print rules in `tokens.css` and `shell.css` restore the light page tokens and hide controls, but the diagram palette (`--die`, `--sm-idle`, `--txt` in `:root`) is untouched and each map draws its own dark ground rect. Printing a twin therefore puts a near-black slab of ink on the page, and caption text under maps is coloured for dark ground. `.tour-transport` and `input[type=range]` are hidden, so a printed tour or trace also loses any sign of which step it shows. No screenshot or check covers print (`e2e/artifacts` has none).

## Proposed change
In print the maps become line drawings: white ground, region fills very pale tints of their family colour, 1 pt dark outlines, black labels; lit regions get a heavy outline and a mid tint so they survive greyscale; failed ones stay dashed. Under the map one line prints "Step 9 of 14: <label>" followed by the caption. The legend prints beside it. The page is otherwise as today.

## Implementation steps
1. Add an `@media print` block overriding the diagram tokens in `tokens.css`.
2. Many fills are literals in twin stylesheets and TSX; add print rules keyed on the shared `.tw-map` class (`rect { fill: #fff; stroke: #333 }`, lit and failed variants) after listing how maps mark state.
3. Give `Timeline` and the tour a print-only "Step n of m" line.
4. Add an e2e print check with Playwright's `emulateMedia({media: "print"})` for five components, saving a screenshot.

## Acceptance criteria
- In print emulation the average luminance of each pilot map is above 0.85.
- Lit, idle and failed regions are distinguishable in a greyscale copy.
- The step line appears once.

## Risks
I have not printed a page; the problem is read from the CSS. Browsers omit CSS backgrounds by default but do print SVG fills. Twin-specific drawings may need their own rules.
