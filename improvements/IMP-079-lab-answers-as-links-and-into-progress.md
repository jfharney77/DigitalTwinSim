# IMP-079 Share a lab answer as a link, and let the course read the score the app gave

- **Category:** Learning
- **Visual:** no
- **Priority:** P2
- **Effort:** L (1-2 days)
- **Scope:** `packages/twin-ui`, lab apps (25 with `backend/app/labs.py`), `Learn/`

## Problem
The course cannot see lab results. `Learn/learn.js` `renderLab` asks the reader to press "I passed this lab" and to type the score by hand (lines 369-389). Each app already keeps the real score in `localStorage` under its own key, for example `physicsme5-lab-best` in `PhysicsME5/frontend/src/labs.ts`. A teacher receives typed numbers.

A learner also cannot show what they built. `#run=` links carry a scenario, `#lab=<id>` opens a lab, and they cannot be combined: `decodeRunDetailed` in `shareLink.ts` rejects any key other than `t` and `sel` as malformed.

## Proposed change
Add an optional `lab=<id>` key to run links. Opening such a link loads the scenario into the lab page and leaves "Run and grade" to the viewer. Since grading is a pure function of the scenario, the viewer gets the same score, and nobody has to trust a number. The lab panel gets "Copy link to my answer".

In the course, on the hosted site, where apps and course share one origin, `renderLab` reads the app's best score and shows "Best score in the app: 84", marking the stop passed at 70 or more (`PASS_FLOOR` in `twinkit/labs.py`). In development the origins differ, so keep the manual field and accept a small file from a "Save my lab result" button, as tour answers already do ("Save my answers").

## Implementation steps
1. Extend `shareLink.ts` and `useSharedRun` with the `lab` key; old links are unaffected.
2. Add the button to the `LabPanel.tsx` copies.
3. Move the best-score read and write into `packages/twin-ui` and keep the existing key names.
4. In `Learn/`, map lab ids to keys in `course.js` and merge scores in `progress.js`.

## Acceptance criteria
- A copied answer opens the same lab with the same controls and grades to the same score.
- On the hosted build, passing a lab marks its course stop without typing.
- A `lab=` id the app does not have is refused with the existing notice.
- `pytest Learn` and the shareLink tests pass.

## Risks
`localStorage` scores are editable, so the record stays a record, not a credential, as `progress.js` already says.
