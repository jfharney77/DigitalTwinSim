# DCI-375 A time-remaining figure that holds still in DellXPS14: dividing the charge by the draw right now makes a three-minute compile drop the shown runtime from 9.9 to 1.4 hours and twenty minutes of video put it back at 17.8, while a 30-minute average of the draw reads 11.3, 10.1, 7.4 and 10.2 across the same stretch; the twin shows both and says what each is good for (estimates)

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-16

## Summary

The XPS 14 twin's runtime counter is `hoursRemaining = remaining Wh /
system watts right now`, and its README says so. That is the right
answer to "how long at exactly this load", and the wrong one for the
question a person on battery actually asks, "will I make it to the end
of the afternoon". On the twin's own day the figure falls by a factor of
seven in under a minute when a compile starts. This item adds a second estimate, the charge
divided by an exponentially weighted average of the draw, shows both,
and works out which averaging time gives a figure that neither panics on
a burst nor lags far behind a long quiet stretch.

## The twin's day, with three estimators

Step durations and system watts are the twin's (`engine.py`,
`add-ai-factory-twins`, `5f368ec`); the remaining charge is the twin's
ledger from 70 Wh. The averaged estimate uses an exact EWMA of a constant
draw over each step, *P̄ ← P̄ · e^(−d/τ) + P · (1 − e^(−d/τ))*, seeded
with the first step's draw. Hours shown at the end of each step:

| Step | Draw | Duration | Now (τ = 0) | τ = 5 min | τ = 30 min | τ = 60 min |
|---|---|---|---|---|---|---|
| boot | 35 W | 20 s | 2.0 h | 17.7 h | 32.2 h | 35.2 h |
| idle | 3.2 W | 30 min | 21.3 h | 21.3 h | 24.2 h | 27.7 h |
| call | 6.4 W | 45 min | 9.9 h | 9.9 h | 11.3 h | 14.0 h |
| burst (PL2) | 45.5 W | 28 s | **1.4 h** | 6.4 h | 10.1 h | 13.0 h |
| burst (PL1) | 30 W | 170 s | 2.1 h | 3.3 h | **7.4 h** | 10.2 h |
| settle (video) | 3.4 W | 20 min | 17.8 h | 16.4 h | 10.2 h | 11.5 h |

Readings:

- **Now** answers "at this load" and is the twin's current counter; it is
  the right figure for a decision about the next few minutes (finish the
  compile on battery or plug in).
- **Five minutes** still falls to 3.3 h after a three-minute compile; it
  smooths a click, not a task.
- **Thirty minutes** keeps the burst to a dip of about a third (11.3 to
  7.4 h) but,
  twenty minutes into video, still reads 10.2 h when the true draw would
  last 17.8 h: it lags a quiet stretch by about one τ.
- **Sixty minutes** never shows the quiet afternoon at all within the
  day.

So no single τ is right; the twin shows **now** and **typical (30 min)**
side by side and states the rule: "now" is for the next task, "typical"
is for the rest of the day. Standby (0.15 W) is shown separately in days,
since dividing by a sleep draw is a different question.

## Motivation

- Battery estimates that jump are one of the most common laptop
  complaints; the twin already has the honest ingredients (an energy
  ledger that closes) and can show why the number moves.
- It keeps the twin's main claim intact: light phases are cheap because
  the big cores sleep. The averaged figure shows that one burst costs a
  few tenths of an hour of the day, which is the twin's lesson in a
  number a person recognises.
- No catalog item touches the XPS 14's runtime figure; DCI-182 adds the
  XPS 13 as a second machine.

## Current state

Read on `add-ai-factory-twins` (`5f368ec`):

- `DellXPS14/backend/app/engine.py`: eight steps with `package`,
  `platform`, `duration`; ledger `remaining -= system * duration / 3600`;
  `hours_remaining = round(remaining / system, 2)`.
- `README.md`: "Runtime is charge divided by draw" is an invariant; the
  table lists ~21 h idle, ~10 h call, ~1.4 h burst, ~18 h settle.
- `frontend/src/components/DayCounters.tsx` shows the one figure.

## Proposed design

1. Engine: add `hours_remaining_typical` (EWMA, τ = 30 min, exact per
   step as above) and `typical_draw_w` to the step state; keep
   `hours_remaining` and its invariant unchanged.
2. A pure `estimate.py` with `ewma(steps, tau)` and `hours(remaining,
   draw)`, tested against the table.
3. Counters: "At this load" and "Typical, last 30 min" side by side, a
   one-line explanation, and standby shown in days.
4. A small lab: τ slider (0 to 60 min) over the day's steps drawing both
   lines, so the reader sees the lag and the panic trade.

## Implementation steps

1. `estimate.py` and tests pinning the τ = 0, 5, 30 and 60 min columns.
2. Additive state fields; update golden digests with a note.
3. Counters and lab; README paragraph.

## Acceptance criteria

- The table reproduces from the twin's own steps.
- `hours_remaining` and every existing invariant are unchanged.
- At τ = 0 the typical figure equals the current one on every step.
- The UI says which figure answers which question.

## Effort estimate

M (2 to 4 hours): one pure function, two additive fields, a counter and a
small lab.

## Risks

- Windows' own estimate uses its own averaging, which Dell and Microsoft
  do not publish; the twin must not claim to match it.
- The day's draws are illustrative; the lesson (lag against panic) holds
  for any draws, the hours do not.

## Status history

- 2026-12-16: Proposed (catalog run, 16:00 ET slot, started from the
  channel). Figures computed here from the twin's step table on
  `5f368ec`.
- 2026-12-27: Approved by John ("Yes, update the catalog", 11:29 UTC, in answer
  to a question about approving DCI-351 to DCI-406).
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
