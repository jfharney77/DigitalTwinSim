# IMP-078 A review page in the course for the predictions and checks a reader got wrong

- **Category:** Learning
- **Visual:** no
- **Priority:** P2
- **Effort:** M (2-6 h)
- **Scope:** `Learn/`

## Problem
The course records what a reader did not know and never brings it back. `learn.js` stores each prediction's chosen option (`state.predicted`), and each check as `"got"` or `"missed"` (`state.checks[i]`). A grep shows the only other use of "missed" is validation in `progress.js` (line 179). The home page counts finished modules (`isDone` treats a missed check the same as a got one), and the progress page shows "Checks marked" as a single number. A reader with six wrong predictions and four missed checks sees "Done" on every module.

## Proposed change
Add `Learn/review.html`. It lists, in course order, every check marked "Missed it" and every prediction or failure stop whose committed option differs from the answer. Each item shows the question again with the answer hidden, then the same "Got it" and "Missed it" buttons, the cite list, and the link to the module and to the twin step that settles it. The original prediction is never overwritten; a later "Got it" is stored separately as `reviewed` with a date, and the item leaves the list.

The home page shows one line under "Keep your progress": "7 items to look at again", linking to the page. With nothing to review the line is absent. The `what-goes-wrong` and `nvidia` tracks need no special handling; items come from modules, not tracks.

## Implementation steps
1. Add a pure `reviewItems(course, progress)` to `progress.js`.
2. Add `review.html` and `review-page.js`, reusing the `el` and `reg` helpers (move them to a shared file).
3. Carry `reviewed` through export, import and merge in `progress.js` and bump `FORMAT_VERSION`.
4. Test `reviewItems` and the round trip in `Learn/tests/test_progress.py`.

## Acceptance criteria
- A progress record with two missed checks and one wrong prediction yields exactly three items.
- Marking "Got it" removes the item and survives a reload and an export/import.
- A format-2 file imports unchanged.
- Answers follow the reading register, and the page works from `file://`.

## Risks
If a check is reordered in `course.js`, indexes point at a different question; the record already keys checks by index. Storing a short hash of the question beside the mark would catch that.
