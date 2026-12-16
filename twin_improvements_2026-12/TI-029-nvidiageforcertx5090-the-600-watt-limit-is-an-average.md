# TI-029 NvidiaGeForceRTX5090: the 600 W sense limit is a sustained figure, and a supply sized to the average can still shut the PC off on a sub-millisecond peak
- **Category:** Scenario
- **Priority:** P1
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
The hero counter `wattsDrawnAboveSensedLimit` stays 0 and the one idea says the connector never carries more than the stated limit. The twin's own catalog cites Igor's Lab peaks of about 900 W lasting under a millisecond. Both are true only if the limit is read as an average. A buyer's real decision is the supply: 575 W of card plus 250 W of processor and 100 W of the rest (estimates) is 925 W on average, and a 900 W peak on the card makes the system ask for about 1,250 W for an instant.

## Current state
- `NvidiaGeForceRTX5090/backend/app/engine.py` plays 575 W steady; README says the trace "does not model excursions".
- `catalog.py` `psu-larger` mentions the 900 W peak in text. `contact.py` (DCI-168) is about pin heating, a slow process.
- No supply capacity or trip exists in the trace.

## Proposed design
- `GET /api/power?scenario=psu-trip` (and `psu-rides-through`): after `full`, a `peak` step with a time scale in microseconds, then `trip` (all watts 0, sense code lost, restart needed) or `ride`.
- Pure `psu.py`: a supply is a rating plus a list of (duration, multiple) excursion allowances and an over-current point. Two supplies: one following the ATX 3.x excursion table, one older unit with a stated 130 percent trip and no excursion allowance.
- A table: supply rating against verdict for both kinds.
- Correct the hero caption to "sustained watts above the sensed limit" at every reading level.
- Default trace numbers unchanged; only caption wording changes, accepted through `golden.py --accept`.

## Implementation steps
1. Read the Intel ATX design guide's excursion table (already a source for sense pins) and record the multiples and durations.
2. Read Igor's Lab's peak figures and durations again.
3. Write `psu.py`, scenarios, tests, leveled prose.

## Acceptance criteria
- `ride` and `trip` differ only in the supply.
- A compliant supply rides through every listed duration inside its allowance and trips outside it.
- The averaged power over any 1 s window of the peak step stays at or under 600 W on the connector.
- The trip step reports all watts 0 and `limit in force` 0.
- The word "sustained" or "average" appears wherever the zero is claimed.

## Sources to confirm
- Excursion multiples: from the ATX guide, not quoted here because I did not re-read it.
- 900 W is Igor's Lab's measurement as recorded in the twin. CPU and platform watts and the older unit's trip point are estimates.

## Risks
- Trip behaviour varies by supply maker; present the older unit as an example, not a rule.
- Do not suggest the excursions harm the connector without a source.
