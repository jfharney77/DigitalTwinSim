# TI-107 DellPowerEdgeR760xs: the recommended fix for a storage server is often to remove all its storage, and it should not be

- **Category:** Correctness
- **Priority:** P1
- **Status:** Proposed
- **Effort:** S
- **Added:** 2026-12-12

## Summary
"Best single change" treats every drive cage as interchangeable, including no cage at all. For the first build in the trace, a box with
twelve 3.5-inch drives plus rear drives, it advises "the no backplane cage, 35 C". A fix that deletes the reason for the server is wrong.

## Current state
`DellPowerEdgeR760xs/backend/app/engine.py` `changes()` adds every other entry of `CONFIGS`, and `nobp` is first, so it also wins ties.
Run today: `big-disks` returns "the no backplane cage", 35 C. Over the processor, DIMM, cage, BOSS and GPU combinations, 148 of the 590
builds that have a recommendation are told to remove the backplane. `RoomCounters.tsx` prints it as "Best single change (the twin's
ranking)".

## Proposed design
Engine: give each `Config` a `bays` count and size (from its label). A cage swap is offered as a fix only if it keeps at least one
drive, and it carries what it costs: `baysBefore`, `baysAfter`, and whether 3.5-inch is lost. Rank by limit, then by least given up:
non-storage changes first (BOSS, DIMM, PSU, processor, GPU), then cages by bays kept. Cage swaps that keep fewer bays stay listed with
the loss written out; the no-backplane row is listed last as "gives up every drive" and is never `bestChange`.
For `big-disks` two parts tie (processor and 96 GB DIMMs), and cage changes alone raise it because the cage drives both cells; show that
honestly as "12 x 3.5-inch to 16 x 2.5-inch: 35 C, changes drive size and capacity".
UI: the sentence gains the cost clause; the changes table gains a "bays" column.

## Implementation steps
1. Add bays to `Config`; filter and reorder in `changes()` / `evaluate()`.
2. Text in `_change_text`, counter line, table column.
3. Update tour or step prose that quotes the old recommendation; accept digests with this reason.

## Acceptance criteria
- No build's `bestChange` removes the last drive bay.
- Every cage-swap recommendation states bays before and after.
- Where a non-storage change reaches the same limit as a cage swap, the non-storage change is recommended.
- Limits, limiting parts and verdicts are unchanged for every build.
- The exhaustive test asserts the first criterion over all combinations.

## Sources to confirm
- Bay counts are in the config labels already sourced from Table 3's columns. Capacity per bay is not claimed.

## Risks
- "Least given up" is the twin's ranking, as the current one is; keep the label.
- Some builds will now show no good single fix. Say so rather than offering a destructive one.
