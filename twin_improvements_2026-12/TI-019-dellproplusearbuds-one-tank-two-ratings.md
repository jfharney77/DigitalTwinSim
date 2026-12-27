# TI-019 DellProPlusEarbuds: Dell's 8 hours is music and its 5 hours is talk, and a working day spends both from one battery, so an hour of calls costs 1.6 hours of music
- **Category:** Intelligence
- **Priority:** P2
- **Status:** Proposed
- **Effort:** S
- **Added:** 2026-12-12

## Summary
A buyer reads "up to 8 h playback, 5 h talk" as two separate allowances. It is one battery drained at two rates. A day of h_music and h_talk hours uses h_music/8 + h_talk/5 of a full earbud charge. Three hours of calls and three of music is 0.975 of a charge; a fourth hour of calls does not fit without a spell in the case. The twin should show this and let the reader set the day.

## Current state
- `DellProPlusEarbuds/backend/app/engine.py` models hosts and links only. Its docstring says "The twin models no battery"; the README invariant says "No battery or codec figure is in the trace".
- The figures appear as text in `catalog.py` (the "Battery: Dell's figures" option, marked as not feeding the trace) and in an `anatomy.py` stat.
- The trace holds one 25-minute music stretch and a 10-minute call, so nothing in it comes near a limit.

## Proposed design
- New pure module `backend/app/battery.py`, separate from the engine. `charge_used(media_h, call_h)` returns media_h/8 + call_h/5, assuming linear drain at Dell's two rated rates (the assumption is the twin's).
- `day_plan(blocks)` walks an ordered list of `media`, `call`, `idle` and `case` blocks and returns the charge left after each, and the first block, if any, in which the earbuds stop.
- Case recharge: Dell's quick-charge figure (1 hour of playback from a short charge, minutes to be read from the guide) is the only recharge rate used. Longer case stays are capped at what that sourced rate supports and labelled estimate.
- API: `GET /api/battery?media_h=&call_h=`. The trace endpoint is untouched and stays byte-identical.
- UI: a panel on the trace page with two sliders (music hours, call hours) and one bar of a full charge split into the two drains, with the overflow hatched. A second line states the break-even: "1 h of calls = 1.6 h of music".
- Preset days: the trace's own day, a meeting-heavy day (5 h calls, 2 h music: 1.25 charges), an even split (3 h + 3 h).

## Implementation steps
1. Re-open the product page and User's Guide and record the quick-charge minutes, and whether the 8 h and 5 h figures are with ANC on or off.
2. Write `battery.py` and its tests; add the endpoint and response model with leveled text at 1/3/5.
3. Add the panel; add the route to `smoke.json`.
4. Edit the README invariant to "No battery figure is in the trace" plus a paragraph on the planner.

## Acceptance criteria
- `charge_used(8, 0) == 1`, `charge_used(0, 5) == 1`, `charge_used(3, 3) == 0.975`.
- `charge_used(2, 5) == 1.25` and `day_plan` names the block in which the charge runs out.
- Order of media and call blocks with no case block does not change the final charge.
- The default `GET /api/day` golden digest is unchanged.
- Every surface showing a result says linear drain is the twin's assumption.

## Sources to confirm
- Dell's 8 h / 5 h (earbuds alone) are recorded in the twin from pages read on 2026-12-05; the ANC condition and quick-charge minutes are not recorded and must be read.
- "Up to" figures are best case, so the planner's results are an upper bound.

## Risks
- Real drain is not linear near empty and ages with the cell. Say so.
- If Dell states the ratings under different ANC settings, the two rates are not comparable and the panel must say which is which.
