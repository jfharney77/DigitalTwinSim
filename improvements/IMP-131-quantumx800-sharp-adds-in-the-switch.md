# IMP-131 DellQuantumX800: show SHARP adding in the switches, with last step's link width left as a ghost

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** M
- **Scope:** `DellQuantumX800/frontend`, `DellQuantumX800/backend/app/{models,engine}.py`

## Problem
At the SHARP step two counters move in opposite directions: `fabricTbps` falls from 36 to 22 while `allreduceGbps` rises from 1,600 to 2,900. That is the surprising thing in this trace, and the map gives no reason for it. `FabricView.tsx` draws load as line width and tone, so the spine links get thinner (64% to 39% load) and nothing else changes. A reader who steps past sees slightly thinner green lines and the same lit switches. I read the code and the trace for this step; the saved screenshot `fabric-burst-credit-ledger.png` shows the later steady step, where the six switch boxes are likewise empty.

## Proposed change
On steps where the switches do the reduction, each leaf and spine shows a small adder mark in its empty lower half: several short strokes entering a plus sign and one stroke leaving. It is drawn the same size in each switch and implies no port count.

On the `sharp` step only, every leaf-to-spine link also shows its previous width as a pale outline around the present line. The gap between the two is the traffic that no longer crosses. One line of text under the spine row reads "36 to 22 Tb/s on the links, 1,600 to 2,900 Gb/s of reduction done".

The text of the burst and steady steps says SHARP stays on, so the adders stay; the ghost width does not.

## Implementation steps
1. Add a boolean `sharpActive` to `FabricState`, true from the `sharp` step on, so the frontend does not infer it from the phase name. Accept the new golden.
2. Pass it and the previous step's `linkStates` to `FabricView`.
3. Draw the ghost under the link and the adder inside the switch, clear of the credit meters.
4. Decide explicitly what the manager-failure scenario sends for the field.

## Acceptance criteria
- Adder marks appear on every step with `sharpActive` true and on no other.
- The ghost width equals the width drawn one step earlier for the same link, and appears only at `sharp`.
- The figures printed are read from the trace, not typed.
- Credit meters, pause glyphs and the dead-link marks are unchanged; `scripts/smoke.sh DellQuantumX800` passes.

## Risks
The previous step's loads belong to the same trace, so the view stays a pure function of state and index, but `FabricView` gains one more input. Per-link loads are illustrative and the existing caption already says that.
