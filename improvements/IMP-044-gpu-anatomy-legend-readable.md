# IMP-044 GPU die anatomy: a legend whose swatches can be told apart

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** S (<2 h)
- **Scope:** GPU/frontend (AnatomyPage.tsx, AnatomyView.tsx, styles.css)

## Problem
The "Blocks" legend uses each kind's fill colour (`AnatomyPage.tsx` lines 33-42: `#141d2c`, `#15282a`, `#1d1a2b` and so on). In `e2e/artifacts/GPU/anatomy-compare.png` all five swatches are the same near-black square on a white card. What separates the kinds on the map is their stroke and text colour (`KIND_STYLE` in `AnatomyView.tsx`), which the legend does not show. The two tables are also kept in step by a comment.

## Proposed change
- Swatches become miniature blocks: the kind's fill with a 2 px border in its stroke colour, 16 px wide, on a small dark ground so they look like the map.
- Raise the fills' hue enough that neighbouring kinds differ on the map as well (keeping label contrast at 4.5:1).
- Hovering or focusing a legend row lights every region of that kind with a 2 px accent outline and dims the rest to 40 %; clicking pins it. A count follows each name ("HBM · 6").
- Highlight changes are instant, with no transition.

## Implementation steps
1. Move `KIND_STYLE` into one module imported by both components.
2. Draw the new swatches and counts in `AnatomyPage.tsx`; make rows buttons with `aria-pressed`.
3. Pass `highlightKind` into `AnatomyView`.
4. Check contrast with `e2e/svg_contrast.ts` and add GPU's anatomy route to `e2e/svg_contrast.json` if it is not already listed.

## Acceptance criteria
- Each pair of swatch borders differs visibly (a test computes a minimum colour distance).
- Hovering "memory controller" lights all memory blocks and no others.
- Legend rows work from the keyboard.

## Risks
Lighter fills change the look of the simulator if the CSS variables `--mem` and `--sm-idle` are shared; change the anatomy-only values or check the sim page too.
