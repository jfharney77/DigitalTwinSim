# IMP-081 Six guided tours ask no question; write them and make the test require one

- **Category:** Learning
- **Visual:** no
- **Priority:** P3
- **Effort:** M (2-6 h)
- **Scope:** `DellProMaxMicro`, `DellPowerEdgeR360`, `DellPowerEdgeR7625`, `DellPro7Webcam`, `DellProRugged12Tablet`, `DellPowerEdgeR660xs`, `twinkit/testing.py`

## Problem
The tour player stops to ask the reader a question, records the first answer, and the course reports on those answers (`tourAnswers.ts`, `Learn/itemstats.js`). Of the 123 `tour.py` files other than `GPU`'s (which is a different, older lesson tour), six define no `TourQuestion`: the twins listed above. Their readers only watch, and a teacher's table has no row for them. `assert_tour_invariants` in `twinkit/testing.py` validates a question when a step has one (around line 590) but never requires one, so new twins can ship without.

## Proposed change
Add two questions to each of the six tours, at reading levels 1, 3 and 5, following the existing shape (prompt, two to four choices, one correct, an explanation). Put one on the beat before the signature step, so the reader predicts the twin's main claim before it is told. For `DellPowerEdgeR660xs` that is what happens to the A3 rating as altitude rises; for `DellPro7Webcam`, what 60 fps does to exposure time. Each explanation states only what that twin's trace already shows.

Then require at least one question in `assert_tour_invariants`, with a negative case so the mutation test stays clean.

## Implementation steps
1. Write the questions in each `backend/app/tour.py`.
2. For each twin, add a test that the correct choice agrees with a value or label in its own trace.
3. Add the rule and its negative case in `twinkit/testing.py` and `twinkit/tests`.
4. Accept the changed golden digests with `python3 scripts/golden.py --accept <Component>`.

## Acceptance criteria
- Every `tour.py` covered by `assert_tour_invariants` has at least one question.
- No question sits on the last step (the helper already enforces this).
- Level 1 text of each prompt is longer than level 5, as the leveling checks require.
- Tour total duration stays unchanged; a question adds none.

## Risks
A question written from the narration alone can test memory of a sentence, not the idea. Prefer a choice that needs the reader to apply the rule. Later wording changes should follow the answer data once DCI-059's discrimination figures have answers to work on.
