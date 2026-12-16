# IMP-049 Replace the root index's link paragraph with picture tiles and even out the twin cards

- **Category:** Visual
- **Visual:** yes
- **Priority:** P3
- **Effort:** M (2-6 h)
- **Scope:** index.html

## Problem
`index.html` (lines 69-86) introduces seven destinations (customer setups, course, labs, compose, buying scenarios, cross-reference map, glossary) as links inside one thirteen-line paragraph that also explains `scripts/dev.sh` and static hosting. In the card grid below, photo thumbnails keep their own aspect ratio (the MX7000 photo card is much taller than its map neighbours, stretching the whole row). The footnote (lines 96-99) says "Eight more twins exist as specs only", while the component table lists two scaffold and four archived specs.

## Proposed change
- Two sentences of introduction, then a row of seven equal tiles, each a small line drawing drawn in inline SVG (a box diagram for customer setups, a branching path for the course, a dial for labs, two linked boxes for compose, a basket, a node graph, an A-Z card) with a name and one line.
- Running and hosting instructions move into a closed "How to run these" disclosure.
- Every card thumbnail has one fixed 3:2 frame; photos are cropped with `object-fit: cover`, maps keep `contain`.
- The footnote's count comes from `components.json`, which the page already reads.
Tiles stack two across on phones. Theme follows the existing variables; nothing animates.

## Implementation steps
1. Edit the header markup and CSS in `index.html`.
2. Add the fixed frame to the thumbnail rule.
3. Compute the spec-only count in the card script.
4. Check that `scripts/build_site.sh` still rewrites any localhost link it relies on.

## Acceptance criteria
- All seven destinations are visible without reading prose, above the twin filters at 1440 x 900.
- Cards in a row have thumbnails of equal height.
- The footnote's number equals the scaffold plus archived count.

## Risks
The compose tile links to `http://localhost:5221/` today; how the hosted build treats it is unverified. Cropping a photo may cut the product, so set `object-position` per image where needed.
