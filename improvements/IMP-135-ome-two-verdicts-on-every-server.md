# IMP-135 DellOpenManageEnterprise: give every server two marks, what is installed and what the console last read, so the gap shows until the next inventory

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** M
- **Scope:** `DellOpenManageEnterprise/frontend`

## Problem
The trace's best moment is that the servers are fixed at step 8 and the console still counts four out of baseline until it reads them again at step 9. The map cannot show either fact. In `e2e/artifacts/DellOpenManageEnterprise/step-9.png` all six servers look the same and say "serving", as they do at step 0 and at step 5, when the report has just found four of them drifted. `FleetView.tsx` takes only `rebooting` and `staged`. The trace has `components[].installed` and `inventoried` for every server, plus `drift`, and they appear only in the table under the map.

## Proposed change
Each server box gets two rows of four small cells in its empty middle, one cell per firmware component in the baseline's order. The lower row is "installed", the upper row "console's reading".

- **Solid cell:** matches the baseline.
- **Hollow cell with a slash:** differs from it.
- **Dotted outline:** never read. Upper row only.

Before the baseline is declared, all known cells are plain grey.

At `check` both rows agree on four drifted servers. During the window the lower row turns solid server by server and the upper row does not move: the gap. At `reinventory` the upper rows catch up together. The existing green dot for a queued update stays on the iDRAC.

## Implementation steps
1. Add a pure helper from a `DeviceState`, the `BaselineInfo` targets and `baselineDefined` to eight cell states.
2. Draw the rows between the server's name and its "serving" tag, with row names once at the left margin.
3. Extend each server's accessible name: "2 of 4 differ, console last read 2 of 4".
4. Unit-test the helper's totals on every step.

## Acceptance criteria
- Servers with a slashed upper cell equal `devicesOutOfBaseline`, and with a slashed lower cell equal `devicesActuallyDrifted`, wherever those are not null.
- At step 8 the lower rows are all solid and four upper rows are not.
- Cells and the "REBOOTING" tag do not overlap.
- `scripts/smoke.sh DellOpenManageEnterprise` passes; regions do not move.

## Risks
The console cannot see the lower row, and the row name should say so ("on the server"). Cells will be about 1.5 units wide in a 13-unit box; check them at the phone width.
