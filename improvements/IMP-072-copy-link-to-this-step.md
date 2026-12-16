# IMP-072 "Copy link to this step" on narrative twins, carrying scenario and reading level

- **Category:** Product
- **Visual:** no
- **Priority:** P2
- **Effort:** M (2-6 h)
- **Scope:** `packages/twin-ui`, narrative twin `App.tsx` and `level.ts`

## Problem
The scenario apps can share a moment: `ShareButton` in `packages/twin-ui/src/components/runtools/RunTools.tsx` copies a `#run=` link. The narrative twins cannot. They read `#step=`, `#phase=` and `#scenario=` (`DellPowerStore/frontend/src/App.tsx`, `hashParams()`), but never write the step as the reader moves, so the address bar does not describe the screen. To send a colleague "look at this step" you have to count steps and type the hash. The reading level lives only in `localStorage` (`level.ts`), so a teacher who reads at level 1 sends a link that opens at the recipient's level.

## Proposed change
Add a "Copy link to this step" button to the playback card of every narrative trace page. It builds `#step=N`, adds `&scenario=<id>` for a failure trace, and copies it. A status line confirms, and falls back to a read-only field when the clipboard is refused, as `ShareButton` already does. The address bar is not rewritten during playback.

A link may also carry `&level=1..5`. It is included only when the reader ticks "open at my reading level". A level from a link applies to that visit and does not overwrite the stored preference.

## Implementation steps
1. Add `StepLinkButton` to `packages/twin-ui/src/components/runtools/`.
2. Extend the `hashParams()` pattern in each `App.tsx` to accept `level`.
3. Add a non-persisting `setLevelForVisit()` to `level.ts`. That file is shared byte for byte across the twins, so change all copies together.
4. Place the button in `PowerOnControls.tsx` (or the twin's equivalent), including in the twins `scripts/new_twin.py` copies from.

## Acceptance criteria
- Opening a copied link in a fresh browser shows the same step label and, for a failure, the same scenario.
- With the level box ticked the page reads at that level and `localStorage["twin-reading-level"]` is unchanged.
- A link with `level=9` is ignored.
- On the hosted build the link uses the hosted path.

## Risks
`#step=N` is positional. If a trace gains a step, old links land one off. Adding `&phase=<name>` as a second key and preferring it when they disagree would soften that.
