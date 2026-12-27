# IMP-128 DellPowerSwitchS5212F: draw the number of uplinks the switch really has, and take the pair link's port out of them

- **Category:** Visual
- **Visual:** yes
- **Priority:** P1
- **Effort:** M
- **Scope:** `DellPowerSwitchS5212F/frontend`

## Problem
The lesson is that a lone switch is non-blocking, 300 Gb/s down and 300 up over three uplinks, and that pairing spends one of the three. `FabricView.tsx` draws one line from each switch to each of the two upstream boxes, always two, whatever the trace says. At step 3 (`upGbps` 300, `vltLinkPorts` 0) there should be three. If the reader picks a two-port pair link in the Playback panel there should be one. Only the default pair happens to be right.

The "Pair link" box has no line to either switch, so the cage that changes colour on the faceplate leads nowhere. In `e2e/artifacts/DellPowerSwitchS5212F/step-7.png` the failed unit on switch B is outlined in the same yellow as everything that is working, because `active_regions` includes `power-b`.

## Proposed change
Start each uplink at a QSFP28 cage instead of the switch's centre. Cages not on the pair link each get one line, split between the two upstream boxes. Cages on the pair link get a line that runs sideways to the "Pair link" box. The three cages are then three cables in every state, and the reader sees one turn from up to sideways when the pair forms.

Beside each switch's uplinks print "300 down / 200 up" from `downGbps` and `upGbps`.

At the fan fault, the unit on B takes the failed style the legend already names: dashed outline and the word "failed".

## Implementation steps
1. Export the cage positions from the existing `cages()` function as a pure helper and reuse them for line ends.
2. Draw uplinks and pair-link lines from it using `linkPorts`.
3. Derive the failed unit from `phase` being `fail` and the lit power region.
4. Unit-test line counts for 0, 1 and 2 pair ports.

## Acceptance criteria
- Uplinks per forwarding switch equal `upGbps / 100` on every step and for every pair-link setting.
- Uplinks plus pair-link lines equal three per switch.
- No accent outline on `power-b` at the fault step.
- `scripts/smoke.sh DellPowerSwitchS5212F` passes; regions do not move.

## Risks
Which upstream box takes the odd third uplink is not in the trace; label the split illustrative. Lines now start inside the switch box, so they must be drawn above its fill without crossing its name.
