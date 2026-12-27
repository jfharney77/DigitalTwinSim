# IMP-196 Learn module pages: show the map of each twin beside its links, lit where the module looks

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** M
- **Scope:** Learn/learn.js, learn.css, a generator in Learn/scripts

## Problem
A module page is all text. I rendered `Learn/modules/m4.html` in full at 1440 px: about 4,000 px of headings, sentences, radio buttons and links, about one picture-less screen after another, in a course whose subject is diagrams. "Play it" lists three twins by name with links such as "Power-on trace, at the domain", and nothing tells a reader what an XE9680 looks like or which of the three they opened last time.

The pictures exist. Every component with a frontend has a generated `frontend/public/thumb.svg`, used by the hub, and `Learn/` refers to none of them (a search for "thumb" in its scripts finds nothing).

## Proposed change
Each twin under "Play it" gets its map at 280 x 175 px to the left of its links. The picture is the same icon with one addition: the regions lit on the step the entry links to are outlined and full colour, and the rest are dimmed. So M4 shows eight GPU blocks lit in the XE9680 and the trays lit in the XE9712 rack, and the difference the module is about is visible before anything is opened.

Until the reader commits a prediction the picture is shown evenly, with nothing lit, because the lit part can give the answer away. It changes when the links unlock. Failure stops get the same picture with the failed regions dashed, also only after the commit.

Under it: "Map from the twin, not to scale". On phones the picture sits above the links at full width. The change is instant.

## Implementation steps
1. Add a generator that reads each entry's target step from `course.js`, takes the lit and failed region ids from the trace in-process (as `gen_thumbnails.py` does) and writes one small SVG with classes per entry.
2. Render it in `renderEntry`, with lit classes added in `unlock()`.
3. Add a `--check` to `pytest Learn` so a changed trace step fails.
4. Extend `e2e/learn_clickthrough.check.mjs`.

## Acceptance criteria
- Every Play-it entry with a port has a picture and alt text naming the twin.
- No page shows a lit region before the commit.
- The lit set equals the linked step's regions.

## Risks
Links that open a tour beat need that beat's regions, not the trace's. Physics apps have no fixed trace; they get the plain icon. The generated files add to the hosted site's size; the existing icons are under 4 kB each.
