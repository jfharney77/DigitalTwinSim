# DCI-059 Which tour questions mislead a class: keep the first answer, carry it in the progress file, and give each question a difficulty, a discrimination and its winning wrong answer

- **Category:** Other
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** L
- **Added:** 2026-12-05

## Summary

John's `dd881af` put one multiple-choice question inside each of the 90
narrative tours (spec 29) and gave the course a progress file and a class
table (spec 30). The answers are thrown away: `TourPlayer` keeps them in
React state for the session only. This item keeps each reader's **first**
answer to each tour question, carries those answers in the progress file
the reader already exports, and adds a Questions view to the teacher page
that computes, per question, the share answering correctly, how well the
question separates readers who do well elsewhere from those who do not, and
which wrong answer drew the most readers. The output is a short list of
questions to rewrite, which is the only way 90 freshly written questions
get better.

## Motivation

- Ninety questions written in one pass will include some whose "wrong"
  answer is defensible, whose right answer is guessable from wording, or
  whose explanation does not land. Nothing in the repo can find them.
- The class table already exists, so the data path is mostly built: the
  teacher loads several progress files and sees a table. Questions are one
  more section of the same file.
- Classical item analysis is cheap, well understood and needs no server:
  difficulty, point-biserial discrimination and distractor counts.

## Current state

Checked on `add-ai-factory-twins` at `dd881af`.

- `packages/twin-ui/src/components/tour/TourPlayer.tsx`: `answers` is
  `useState<Record<string, number>>({})`, and nothing in the tour
  components writes it to storage (no `localStorage` use there), so the
  answers end with the page. `answerQuestion` commits one choice per step.
- `packages/twin-ui/src/components/tour/question.ts`: pure helpers
  (`correctIndex`, `holdsForQuestion`, `verdict`); `types.ts` defines
  `TourQuestion` as prompt, choices (text, correct) and explanation.
- `Learn/progress.js`: `STORAGE_KEY = "learn-progress-v1"`, export and
  import with a course hash, merge rules (`mergeAnswer` for module
  predictions); `Learn/teacher.html` and `progress-page.js` render the
  class table (module, status, answer committed, finished, checks, failure
  stops, lab). No tour answers anywhere.
- `scripts/build_site.sh` assembles every static-ready component and
  `Learn/` under one `site/` directory, so on the hosted site the twins and
  the course share one origin and one `localStorage`. In development each
  twin runs on its own port (`ports.json`), a different origin.
- Not covered: future_enhancements 29 and 30 stop at asking and at module
  progress; no DCI item touches the course.

## Proposed design

### Recording (twin-ui)

- `tourAnswers.ts` (pure, tested under the existing Vitest setup):
  `recordFirstAnswer(store, entry)` writes only if no entry exists for the
  same key; `key = twin + "/" + tourId + "/" + stepId + "@" + qhash`, where
  `qhash` is a short hash of the prompt and the choice texts in order, so
  an edited question starts a new record instead of mixing with the old.
- Entry: `{ twin, tourId, stepId, qhash, choice, correct, at }`, with
  `at` an ISO date (day precision; no time of day is needed).
- `TourPlayer` calls it from `answerQuestion` through an optional prop
  `answerStore` (default: `localStorage` under `twinsim-tour-answers-v1`,
  wrapped in try/catch so a blocked store changes nothing). Skips are not
  recorded: a skip is not an answer.

### Carrying (Learn)

- `progress.js` export gains an optional `tourAnswers` array read from the
  same key; `FORMAT_VERSION` bumps, and import of older files stays exact
  (the existing acceptance check). Merge keeps the earlier `at` for a key,
  since the first answer is the one measured.
- In development, where origins differ, a twin's tour page offers "Save my
  answers" that downloads the same array; `progress.html` imports it. On
  the hosted site this is not needed and is not shown.

### Analysis (teacher page)

For each question key with `n` answers across the loaded files:

- **Difficulty** `p = correct / n`, with its standard error
  `sqrt(p(1-p)/n)`. With `n = 20` and `p = 0.30` the error is 0.10, so the
  page prints p to two decimals and the error beside it.
- **Discrimination** (point-biserial against the rest score): for each
  reader, the rest score is the share correct over the *other* questions
  they answered (excluding this one, so the item does not correlate with
  itself). Then
  `r = (M1 - M0) / s · sqrt(p (1 - p))`, where `M1` and `M0` are the mean
  rest scores of readers who got this question right and wrong and `s` is
  the standard deviation of rest scores. Example: `M1 = 0.75`, `M0 = 0.52`,
  `s = 0.18`, `p = 0.30` gives `r = 0.59`, a question that separates well.
  Readers who answered fewer than five other questions are left out of
  `r`, and the count left out is shown.
- **Distractors:** the count per choice, with the key marked.
- **Flags,** only when `n ≥ 10` (otherwise "too few answers yet"):
  - a wrong choice drew more readers than the right one: "a wrong answer
    wins; read it as a reader would";
  - `r < 0`: "readers who do well elsewhere miss this one";
  - `p < 0.30`: "hard; check the narration before the question";
  - `p > 0.95`: "almost everyone gets it; is it asking anything?".
- Sorted by flag, then by `p`. Each row names the twin, the tour step and
  the prompt, and links to that step (`#tour/<stepId>`, which the player
  already supports).
- A CSV download of the table for the author.

Nothing leaves the browser; the page states that the analysis runs locally
on the files loaded, as the class table already does.

## Implementation steps

1. Write `tourAnswers.ts` with `qhash`, `recordFirstAnswer` and a
   storage wrapper; Vitest cases for first-answer-wins, a changed question
   giving a new key, and a throwing storage.
2. Wire it into `TourPlayer`'s `answerQuestion` behind the optional prop;
   check the existing TourPlayer tests still pass.
3. Extend `progress.js` export, import and merge; extend
   `Learn/tests/test_progress.py` and `e2e/learn_progress.check.mjs` with a
   file carrying answers and an old file without.
4. Write the analysis as pure functions in `Learn/itemstats.js` (difficulty,
   standard error, rest score, point-biserial, distractor counts, flags)
   with tests against a hand-computed fixture of eight readers and four
   questions.
5. Add the Questions view and CSV to `teacher.html` / `progress-page.js`.
6. Add the development-only "Save my answers" export.

## Acceptance criteria

- Answering a tour question twice in one browser keeps the first choice.
- Exporting, clearing and importing restores the same answers; an older
  progress file imports unchanged.
- On the fixture, every statistic matches the hand computation to three
  decimals, and the four flag rules fire exactly where the fixture says.
- With fewer than ten answers a question shows no flag.
- The TourPlayer, progress and Learn suites pass; the teacher page passes
  the axe smoke.

## Effort estimate with reasoning

L, about a day and a half: three small pieces in three places (twin-ui
recording, Learn's file format, the teacher view), each with its own test
harness already in place. The statistics are a page of code; the time goes
to the file-format migration and to the tests across Vitest, pytest and the
e2e check.

## Risks

- Self-selected readers: a class that only answers the tours it finds easy
  biases `p` upward. Show `n` per question so this is visible.
- Small classes give noisy `r`; the `n ≥ 10` floor and the printed error
  keep the page from overclaiming.
- A teacher could read the table as grading students. The view shows
  questions, not names, and says so.

## Status history

- 2026-12-05: Proposed after John's `dd881af` added the tour questions,
  the progress file and the class table.
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing tourAnswers.ts and Learn/itemstats.js. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
