# 29. Questions inside the tours

- **Category:** Teaching
- **Effort:** medium (about a week)
- **Status:** built 2026-12-05 — optional `question` on `twinkit.tour.TourStep`, rules in `assert_tour_invariants`, the hold-and-ask behaviour in `TourPlayer`, and one question on the beat before the signature step in all 90 narrative tours at levels 1, 3 and 5. `e2e/tour_question.check.mjs` checks the hold, keyboard, narration and contrast. An answer is not remembered across a reload.

## Problem

The course asks the reader to predict before playing; the tours only narrate. Improvement spec item 17 proposed a question inside each tour and it was not built.

## Proposal

Let a tour step carry an optional question that pauses playback: a short prompt, two to four choices, and the explanation shown after the reader commits.

## Design notes

- Add `question` to `twinkit.tour.TourStep`; `assert_tour_invariants` requires exactly one correct choice and forbids a question on the last step.
- The player holds the camera on the step until the reader answers or skips.
- Put the question on the beat before the signature step, so the signature step is the answer.

## Acceptance checks

- A tour with a question still reports a duration that excludes thinking time.
- Skipping is always possible by keyboard.

## Risks and open questions

- Ninety questions need authoring at three reading levels; start with the reference twins.
