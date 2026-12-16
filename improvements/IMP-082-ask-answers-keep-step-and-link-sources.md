# IMP-082 "Ask about this step" shows old answers under a new step and unclickable sources

- **Category:** Correctness
- **Visual:** no
- **Priority:** P2
- **Effort:** S (<2 h)
- **Scope:** `packages/twin-ui/src/components/ask`, `twinkit/ask.py`

## Problem
`AskPanel.tsx` is mounted on four twins (`DellIR7000`, `DellPowerEdgeR760`, `DellPowerEdgeR760xa`, `DellPowerStore`).

The `answer` state holds only the response. Nothing records the step or question it was for. When the reader presses Step, the label above the box changes to `Your question about "<new step>"` while the previous answer stays underneath, so it reads as an answer about the step on screen. An answer written at level 1 also stays after the level changes.

Cited steps are buttons, but cited sources are plain spans containing the internal id, such as `src-2` (`tw-ask-source`). `check_answer` returns ids only, although the server built the context from sources that have a label and a URL. The reader is told what the answer rests on and cannot open it.

The `figures` list, with a status and character offsets per number, is returned by `answer_question` and ignored by the panel, so a flag such as "figure is in another step" does not show which figure.

## Proposed change
Store `{question, step, stepLabel, level}` with each answer and print them above it: "You asked at <step label>: <question>". When the current step differs, add a "Go back to that step" button.

Return `sourceRefs: [{id, label, url}]` from `answer_question` for cited sources and render links; `anatomy`, `catalog` and `readme` link to the matching page or read as plain words ("this twin's README").

Quote the flagged figure inside each flag line, using its `text` field. Do not highlight it in the answer.

## Implementation steps
1. Keep the source list on `AskContext` and add `sourceRefs` in `answer_question`.
2. Update `askApi.ts` types and `AskPanel.tsx`.
3. Extend the tests in `twinkit/tests` with a fake client that cites `src-1`.

## Acceptance criteria
- After stepping, the answer block still names the step it was asked on.
- A cited web source renders as a link with its label.
- Each figure flag contains the number it is about.
- With no API key the panel still renders nothing.

## Risks
Source ids come from `sources.json`; confirm each entry has a URL, and fall back to the label alone where one does not.
