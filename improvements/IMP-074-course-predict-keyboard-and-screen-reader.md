# IMP-074 The course's predict-and-reveal loses keyboard focus and says nothing to a screen reader

- **Category:** Accessibility
- **Visual:** no
- **Priority:** P1
- **Effort:** S (<2 h)
- **Scope:** `Learn/learn.js`, `e2e/`

## Problem
Predicting before playing is the course's central interaction, and `Learn/learn.js` breaks it for assistive technology.

- The options sit in `el("div", { role: "radiogroup" })` with no `aria-labelledby` (lines 227 and 605). The question is a separate paragraph, so the group is announced without it.
- "Commit my answer" disables itself once pressed (lines 273 and 665). "Show the answer" hides itself once pressed (lines 277 and 668). In both cases the focused button stops being focusable, and focus falls back to the document.
- The answer and verdict are written into a `div` with no live region, so nothing announces them.
- Unlocking the entry links is announced nowhere; the hint is simply hidden.
- "Got it" and "Missed it" show their state by an `active` class only, with no `aria-pressed` (`syncMarks`, around line 703).

The same code is repeated for each "When it goes wrong" stop (`renderFailure`).

## Proposed change
Render each prediction as a `fieldset` whose `legend` is the question. After commit, move focus to "Show the answer". After reveal, give the answer block `tabIndex="-1"` and focus it. Add one polite status line per prediction that says "Answer committed. The links below are now open." Set `aria-pressed` on the two mark buttons and on the lab's "I passed this lab". Do not move focus when the page is drawn from saved progress.

## Implementation steps
1. In `learn.js`, factor the shared part of `renderModule` and `renderFailure` into one `predictBlock()`.
2. Add the focus moves, status line and `aria-pressed`.
3. Keep `learn.css` looking the same: style `fieldset` and `legend` with no border.
4. Extend `e2e/learn_clickthrough.check.mjs` to do one module by keyboard only and to assert `document.activeElement` after each press.

## Acceptance criteria
- Tab, Space and Enter alone take a reader from the question to an opened entry link.
- After each button press, `document.activeElement` is not `body`.
- Each radio group has an accessible name equal to its question.
- Reloading a finished module does not steal focus.
- `pytest Learn` stays green.

## Risks
Both registers (standard and novice) render as two elements; the legend must hold both so the hidden one is not read. Verify with the level set to 1.
