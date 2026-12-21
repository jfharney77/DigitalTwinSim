# IMP-187 Components & options (all narrative twins): compact option rows and a category bar that works on a phone

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** M
- **Scope:** the CatalogPage.tsx in 122 frontends, packages/twin-ui

## Problem
The catalog is the longest page in most twins and gives every option the same full card. `e2e/artifacts/DellVxRail/components.png` is 7,969 px tall at 1440 px wide; the phone capture, `DellVxRail/mobile/components.png`, is 28,506 device pixels at double density, about 14,250 CSS px.

Two causes are in the layout. `.cat-grid` uses `auto-fill` with a 240 px minimum, so a category with one or two options fills one narrow column of text and leaves two thirds of the card blank. And the category list and the "Where it lives" map sit in an `aside` after the content: on a phone both land at the very bottom, after everything they help to find. The map also depends on hovering a category, which a touch screen cannot do.

## Proposed change
- An option is a row: name and summary on one line, with the detail paragraph opened on demand by a button. Rows stack at full width, so options in a category can be read down and compared.
- The first option of each category starts closed like the rest, and the category's blurb and limits stay visible. "Open all" at the top serves readers who search or print.
- The category list becomes a sticky bar of chips at the top of the content under 980 px, scrolling sideways, with the current category marked as the reader scrolls. On desktop the side list keeps its place and the same scroll tracking.
- The map follows the category in view, not the pointer. On a phone it is a 120 px strip under the chip bar that can be folded away.

A deep link or search hit opens its option (IMP-071 covers where the link goes).

## Implementation steps
1. Extract `CatalogList` into `packages/twin-ui`.
2. Replace hover with an `IntersectionObserver` that sets the active category.
3. Pilot on VxRail and R760, then convert the other pages.
4. Extend the `#components` smoke route to open one option, at both widths.

## Acceptance criteria
- VxRail's catalog at 390 px is under 5,000 px with all options closed, and the category bar is in view at any scroll position.
- All option text is in the DOM, and print opens every row.
- Scrolling alone changes the lit regions.

## Risks
Closed details hide text that some readers skim; keep the summary line informative. `scrollIntoView` currently asks for smooth scrolling without checking reduced motion; fix it in the same change. Page lengths were measured on VxRail only.
