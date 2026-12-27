# IMP-194 Hub on a phone: a compact list in place of 142 stacked picture cards

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** S
- **Scope:** index.html

## Problem
Served locally and rendered at 390 x 844, `index.html` is 54,220 px tall, about 64 phone screens. Each twin is a full-width card: a 16:10 picture, name, chip, a description that can run to six lines, and a line with the port and start command. The introduction alone fills the first screen.

At that width a card grid is no longer a grid. The pictures are also weak here: of the 148 components 110 have a generated map icon and 32 a photo, and the map icons are small coloured rectangles without labels, so most of each screen goes to a picture that does not tell the reader which machine it is. At 1440 px the page is 14,788 px tall with four cards per row, which is workable.

## Proposed change
Under 600 px each twin becomes a row:

- The picture at 88 x 55 px on the left, cropped to one shape.
- Name on one line, then the description clamped to two lines. Tapping a chevron on the right shows the full text in place; tapping the row opens the twin.
- The port and `scripts/dev.sh` line move into the opened part.
- Family headings ("Servers, 36") separate the rows and stick to the top while their family scrolls, so the reader knows where they are without going back to the filters.
- The two filter rows become one line each that scrolls sideways.

Above 600 px nothing changes except that the family headings appear between groups, since cards are already sorted by family in the page's script.

## Implementation steps
1. In the card script, wrap the cards of each family in a section with a heading and count; hide empty sections in `apply()`.
2. Add the 600 px CSS block with `-webkit-line-clamp`.
3. Add a disclosure button with `aria-expanded`, shown only in that block.
4. Extend `e2e/static_pages.check.mjs` with a height limit at 390 px.

## Acceptance criteria
- At 390 px the page is under 18,000 px with all rows closed.
- Every row's tap target is at least 44 px and nothing scrolls sideways except the filters.
- The photo credit is still reachable, in the opened part.

## Risks
Photo credits currently show over the picture on touch devices; a licence condition may need them visible, so confirm before moving them. IMP-049 changes the introduction and card frame in the same file, and IMP-068 adds a name search that would sit above these rows.
