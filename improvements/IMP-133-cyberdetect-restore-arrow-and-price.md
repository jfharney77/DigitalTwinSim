# IMP-133 DellCyberDetect: draw the restore from the named copy to production, with the hours of work it gives up

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** M
- **Scope:** `DellCyberDetect/frontend`

## Problem
The verdict step is drawn well: a "last clean" marker over snapshot 3 and four red copies after it (`e2e/artifacts/DellCyberDetect/deeplink-verdict.png`). What follows is not drawn. At `recover` the trace sets `recoverySource` to `array-snapshot` and `recoveryPointAgeHours` to 134. Both go to the telemetry list. On the map, snapshots 1 to 3, the report, the recovery block and the production volume light up, and nothing connects any of them.

There is a side effect too. `snapshotsCorrupted` returns to 0 at `recover`, and `TimelineView.tsx` colours copies from that count, so by the code the four red copies turn ordinary again on the very step where the reader is told not to restore the newest. I did not render that step.

## Proposed change
At `recover` draw one heavy arrow from the top of the named snapshot up to the production volume's lower edge, labelled "restored from 3".

Along the axis under the snapshot row draw a bracket from the named snapshot to the right end, labelled "134 h of changes given up". It is the price of the answer, and it shows why the named copy beats the older clean ones: from copies 1 and 2 the bracket would be longer.

Copies the analysis has condemned stay marked through `recover`, in the same red with the word "corrupt" struck through once they are no longer held. The bracket and arrow are hidden before a verdict, so the rule that corruption is invisible until something reads the bytes still holds.

## Implementation steps
1. Pass `recoverySource`, `recoveryPointAgeHours` and the last non-zero corrupted count to `TimelineView`.
2. Draw the arrow only for `array-snapshot`; for a vault source, draw it from the recovery block instead.
3. Draw the bracket from `recoveryPointAgeHours`.
4. Check all scenarios, including the one with no clean copy.

## Acceptance criteria
- No arrow or bracket on any step before `recover`.
- The arrow starts at snapshot `lastCleanSnapshot`; the bracket's figure equals `recoveryPointAgeHours`.
- With the no-clean-copy verdict, no arrow leaves any snapshot.
- `scripts/smoke.sh DellCyberDetect` passes; the tour's `blind-then-read` stop is unchanged.

## Risks
The axis is ordered, not to scale, so the bracket must carry its number and claim no length. The "last clean" marker sits where the arrow would start; offset one of them.
