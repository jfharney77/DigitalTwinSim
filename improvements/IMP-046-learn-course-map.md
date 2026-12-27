# IMP-046 Learn: draw the course as a map of which module builds on which

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** L (1-2 days)
- **Scope:** Learn/

## Problem
The course home (`Learn/index.html`) is eleven track cards followed by a flat list of module names, sentences and small tags. The structure is in the data and never drawn: `Learn/course.js` gives each module a `prereqs` list (M5 builds on M3 and M4; M12 on M4, M5, M7 and M8; N7 on M8), and there are 27 modules. A reader choosing a track cannot see what it skips, what depends on what, or how far they are.

## Proposed change
An SVG map above the module list:
- One node per core module, placed left to right by prerequisite depth, with arrows from prerequisite to dependant. Electives and the NVIDIA modules sit in a second band below.
- Node states: hollow (not started), half filled (answer committed), filled with a tick (finished). A small flag marks modules with a failure stop and a small square marks a lab.
- Choosing a track card draws that track's route as a thick blue path with the other nodes faded; the list below follows as today.
- Hovering or focusing a node shows its one-sentence idea and highlights all its ancestors.
- Below 700 px the map becomes a vertical indented tree. No animation; dark mode uses the existing variables.

## Implementation steps
1. Add a layout function (depth by longest prerequisite chain) in `Learn/learn.js`, pure and deterministic.
2. Draw the SVG in `renderHome`, reading state from the existing progress store.
3. Style in `learn.css`; make nodes links with accessible names including state.
4. Add to `Learn/tests` a check that the graph is acyclic and every prerequisite id exists, and extend `e2e/learn_progress.check.mjs` to assert a node fills after a module is finished.

## Acceptance criteria
- All 27 modules appear, each arrow matches a `prereqs` entry.
- Selecting a track highlights exactly its modules.
- No node or label overlaps another at 1440 and 390 px.

## Risks
Arrows from early modules to the capstone may cross others; drop edges implied by a longer path to keep it legible.
