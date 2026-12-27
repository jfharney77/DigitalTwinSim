# IMP-154 DellUltraSharp52: draw each computer's region once, instead of printing its full size in every quarter

- **Category:** Visual
- **Visual:** yes
- **Priority:** P1
- **Effort:** S
- **Scope:** `DellUltraSharp52/frontend`

## Problem
The panel is stored as four quarter regions, and each prints its owner's whole region. In `e2e/artifacts/DellUltraSharp52/desk.png`, with one laptop connected, all four quarters read "Laptop A · 6144 × 2560". Read literally, that is four full panels. In `phase-split.png` two quarters read "Laptop A · 3072 × 2560" and two "Desktop B · 3072 × 2560", so the map adds up to twice the panel. The twin's identity is that the regions always sum to 15,728,640 pixels. The label comes from `ownerText` in `App.tsx`, and `DeskView.tsx` prints it once per quarter. Only the 2 x 2 step is right. The frames between quarters of one owner also suggest divisions that are not there.

## Proposed change
Draw one shape per computer. Quarters with the same owner are merged into a single filled outline with no inner border, and the name and size are printed once in its centre. A whole-panel layout is one rectangle, side by side is two, and 2 x 2 is four.

Under the panel, between it and the backlight, print the sum in words: "2 regions, 15,728,640 pixels", from `sourcesShown` and `pixelsAssigned`.

The quarter regions stay in the DOM as transparent hit areas, so selection, keyboard movement and the tour still work. Selecting a quarter outlines that quarter only.

## Implementation steps
1. Add a pure helper that groups `regionOwners` into bounding rectangles, and returns separate pieces if a group is not a full rectangle.
2. In `DeskView.tsx`, when `owners` is present, draw the merged shapes and suppress each owned quarter's own fill, border and label.
3. Print the label once per merged shape, with room for a larger size.
4. Keep the plain four quarters when there are no owners.
5. Unit-test the helper with all layouts in the trace.

## Acceptance criteria
- Each owner's name appears once on the panel at every step.
- Widths times heights printed on the panel sum to `pixelsAssigned`.
- Quarter ids, rectangles and keyboard order are unchanged.
- `scripts/smoke.sh DellUltraSharp52` and `--keyboard` pass, for both monitors.

## Risks
The table lists a four-column layout, which quarters cannot represent; if a scenario ever uses it, the helper must not merge wrongly. A tour step may light single quarters by id, which the hit areas preserve but the merged fill must also follow. The second monitor uses this component and was not checked by eye.
