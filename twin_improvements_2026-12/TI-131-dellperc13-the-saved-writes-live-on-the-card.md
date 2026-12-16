# TI-131 DellPERC13: the saved writes are on the controller, not on the drives, so swapping a dead card before replay loses 20,480 writes the host was told were safe
- **Category:** Scenario
- **Priority:** P1
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
The happy path shows the cache surviving three days in flash. The flash is
part of the controller. A technician who meets a server that will not start
and fits a new card, or moves the drives to another server, leaves those
writes behind. This gives the hero counter a realistic way to leave zero.

## Current state
- `DellPERC13/backend/app/engine.py` steps 9 to 12: 20,480 writes sit in
  flash through `dark`, return at `restore` and drain at `flush`.
- `acknowledgedWritesLost` is 0 on every step. It can be non-zero only in
  `_CASES`, the policy contrast (no pack, or a pack one joule short).
- `main.py` has no `?scenario=` parameter.

## Proposed design
- `GET /api/write?scenario=card-replaced` and `GET /api/scenarios`, with a 404
  for unknown ids and `#scenario=card-replaced` in the UI, matching the other
  failure twins. The default response stays byte-identical.
- The script follows the trace through `dark`, then: the card does not start;
  a new card is fitted; the drives are imported as a foreign configuration;
  the array comes online. Flash on the new card is empty.
- The ledger moves the 20,480 writes to `acknowledgedWritesLost`. 14,336 stay
  on the drives, so the identity `acknowledged = drives + cache + flash + lost`
  still closes.
- The stripes interrupted mid-flush are marked: data and parity may disagree
  until a consistency check, which the last step runs and which can make
  parity consistent but cannot bring the writes back.
- A contrast step shows the recovery that works: refit the original card (if
  it is only a slot or riser fault) and the flush proceeds with 0 lost.
- Prose says what to do: find out whether the old card holds preserved cache
  before replacing it.

## Implementation steps
1. Add a `replace-card` operation to `engine._run` that empties flash.
2. Write the scenario script and its levels 1, 3 and 5.
3. Add the scenario endpoints and the UI toggle.
4. Add the module to `Learn` as a "When it goes wrong" stop if wanted.

## Acceptance criteria
- Default trace digest unchanged.
- In the scenario the final state has `writesOnDrives = 14336`,
  `acknowledgedWritesLost = 20480`, cache and flash 0, ledger closed on every
  step.
- The refit-original-card branch ends with 34,816 on drives and 0 lost.
- A consistency-check step never raises `writesOnDrives`.

## Sources to confirm
- The PERC 13 user's guide on preserved cache, foreign import, and controller
  replacement: what the firmware refuses, warns about or offers to discard.
  The scenario's wording must follow it.
- Whether the H975i's flash can be moved to a replacement card (assumed not).
- All counts are the twin's illustrative values.

## Risks
- If Dell's procedure blocks an import while preserved cache is missing, show
  that block as a step and let the operator override it; the loss is the same
  but the warning is part of the lesson.
- Do not imply that drive data outside the unflushed writes is damaged.
