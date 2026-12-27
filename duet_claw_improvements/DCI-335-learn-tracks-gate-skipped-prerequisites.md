# DCI-335 Check what Learn's tracks skip: 10 of the 11 tracks leave out 26 modules that a later module builds on, and two put a module before its own prerequisite (Power and cooling reads M5 before M4, Platform operations M10 before M7), so test the order and open each skipped prerequisite with its one prediction question, routing a wrong answer to that module

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-15

## Summary

`Learn/course.js` gives every module a `prereqs` list and gathers modules
into 11 tracks. `docs/COURSE_DESIGN.md` says prerequisites are "ideas,
not modules; a track can skip a module whose ideas the reader already
has". That is a fair design, but nothing checks whether the reader has
the idea, and nothing checks track order. Computed from `course.js` on
`add-ai-factory-twins` (`5f368ec`):

| Track | Prerequisites the track skips | Out of order |
|---|---|---|
| The whole course | none | none |
| AI infrastructure | M2, M3 (for M4, M5), M6 (for M7) | none |
| Storage and backup | M2 (for M10), M4, M5, M8 (for M12) | none |
| Power and cooling | M7, M8 (for M12) | M5 before M4 |
| Security and resilience | M6 (for M9), M7 (for M10, M8), M4 (for M8) | none |
| Platform operations | M6 (for M7, M9) | M10 before M7 |
| The short version | M2, M3 (for M4), M6 (for M7, M9), M5, M8 (for M12) | none |
| What goes wrong | M3 (for M4), M7 (for M8, M10) | none |
| The NVIDIA stack | M8 (for N7), M4 (for N8) | none |
| Electives | M8 (for N7), M4 (for N8) | none |
| Labs | M2 (for M3, M4, M10), M1 (for M11) | none |

That is 26 skipped modules across 10 tracks (counted once per track),
plus two orderings that ask for an idea the same track teaches later.

The item adds two things:

1. **An order test** in `Learn/tests/test_links.py`: within a track, no
   module may come before one of its own prerequisites that the track
   also includes. It fails today on the two rows above, so the fix
   (reorder, or drop the prerequisite if it is not needed) comes with it.
2. **A one-question gate:** when a track skips a prerequisite, the later
   module opens with the skipped module's own `predict` question (already
   written, in both registers, with its answer). A right answer notes the
   idea as held and goes on; a wrong one offers the skipped module (or
   just its `only` entry if the track uses one) and records the miss in
   the progress store. The reader decides; nothing is forced.

## Motivation

The tracks are the course's front door for most readers ("Decision
makers, 45 minutes"). A decision maker on "The short version" meets M4
("Eight GPUs, then seventy-two"), which builds on M2 and M3, with no
check that they know what a baseboard controller or a fan law is. The
course already has the right question for each skipped idea; this item
asks it at the moment it matters.

## Current state

- `Learn/course.js`: 26 modules, each with `prereqs`, `predict` (`q`,
  `options`, `answer`, `reveal`, `cite`), `checks`; 11 `tracks`, some
  with `predictOnly`, `failuresOnly` or `labsOnly` and per-step `only`.
- `Learn/learn.js`: renders "Before you start: … It builds on …" with
  links (around line 580); keeps progress in `localStorage` under
  `learn-progress-v1`, with per-module `predicted`, `checks` and
  `failures`.
- `Learn/tests/test_links.py`: checks that each prerequisite names a
  module and that prerequisites have no cycle (around lines 941 to 957);
  no track-order test.
- DCI-059 (In progress) analyses first answers across a class; this item
  is per reader and per track, and reuses the same progress record.

## Proposed design

- **`skippedPrereqs(track)`** in `learn.js` (pure): for each step,
  `module.prereqs` minus the modules the track includes; and
  `latePrereqs(track)`: prerequisites the track includes only later.
  Mirror both in Python in the test so the table above is pinned.
- **Gate rendering:** for a module whose skipped list is non-empty, render
  one `section.gate` per skipped module before the objectives, using the
  existing prediction widget (commit, then reveal) with the skipped
  module's `predict`. State per reader under
  `progress.gates[trackId][moduleId]` = `{ predicted, right }`.
- **Routing:** a wrong answer shows "This idea comes from <title>" with
  a link (`modulePath(p, track)`), and the module still opens.
- **Tracks without predictions** (`labsOnly`, `failuresOnly`) get the
  link line only, not the question, so their format stays as designed.
- **Index read-out:** on the track page, one line per skipped module:
  "Assumes M2 · you answered its question right" or "not yet asked".

## Implementation steps

1. Write the order test; fix the two orderings (move M4 before M5 in
   Power and cooling or drop M4 from M5's prerequisites if the facilities
   reader does not need it; same question for M7 and M10 in Platform
   operations), with the choice explained in the commit.
2. Add `skippedPrereqs` and `latePrereqs` with a Python mirror test that
   pins the table.
3. Add the gate section and the progress fields; keep the store
   backward compatible (missing `gates` means nothing asked).
4. Add the track-page read-out.
5. Run `Learn/tests/test_links.py` and the e2e checks that load Learn.

## Acceptance criteria

- The order test passes after the fix and fails if a later change puts a
  module before its own included prerequisite.
- The skipped-prerequisite table is computed, pinned and matches
  `course.js`.
- On "The short version", M4 opens with M2's and M3's questions; a wrong
  answer offers the module and the reader can still go on.
- Old progress records load without error.

## Effort estimate

M (about 4 to 6 hours): the data and widget exist; the work is two pure
functions, one UI section, one store field, the order test and choosing
the two reorderings.

## Risks

- A question may not test the exact idea the later module needs. The
  gate uses the whole `predict`, which each module's author wrote as its
  one idea, so it is the closest the course has; if John prefers, a
  module can name a specific check to use as its gate.
- Too many gates on short tracks ("The short version" would ask five).
  Cap at two gates a module, choosing the prerequisites closest in the
  dependency graph.

## Status history

- 2026-12-15: Proposed (catalog run, 08:00 ET slot). Table computed from
  `Learn/course.js` on `add-ai-factory-twins` (`5f368ec`) with a scratch
  script.
- 2026-12-15: Approved by John. He wrote "approve all DCI that has not
  been implemented yet" in the channel at 02:27 UTC on 2026-12-16 (21:27 ET
  on 2026-12-15), covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
