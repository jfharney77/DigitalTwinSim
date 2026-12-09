# DCI-003 Lane afterglow on the GPU die view

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented
- **Effort:** M
- **Added:** 2026-12-04

## Summary

Let each lane on the GPU die keep a fading glow after it finishes work, so the
die shows where work has just been as well as where it is now. Tiles sweeping
across SMs, round-robin placement and idle SMs become visible at a glance.

## Motivation

`DieView` paints each lane from the current `SimState` only. At playback speed
the die flickers and the eye cannot follow which SMs a tile used or whether
work spread evenly. A short afterglow turns the flicker into a trail, which is
how people read motion. It also makes the tile-aware mapping invariant (a tile
never straddles two SMs) visible rather than asserted.

## Current state

- `GPU/frontend/src/components/DieView.tsx` (370 lines): `fillFor(flatIndex)`
  maps `state.coreState[i]` straight to a `CORE_FILL` colour. No history, no
  transition except a dimming opacity on the whole view.
- `GPU/frontend/src/App.tsx` owns the playback clock and the cursor into the
  trace.
- On `main` the file is `frontend/src/components/DieView.tsx`.
- `future_enhancements/11` (moving particles) animates flow along paths; it does
  not touch lane history. No overlap.

## Proposed design

- Derive a per-lane **heat** value from the trace, not from timers: for cursor
  `c`, `heat[i] = max over the last W states s ≤ c of decay^(c − s)` where lane
  `i` was active in state `s`. Pure function of the trace and cursor, so it
  scrubs backwards and forwards correctly and survives Step.
- Render heat as fill opacity over the idle colour (or a blend toward the last
  active colour). Current-state colour still wins for active lanes.
- Window `W` about 6 to 10 states; decay about 0.6. Compute incrementally when
  the cursor advances by one, and recompute from scratch on jumps.
- Toggle in the Legend ("Trail") defaulting on, and honour
  `prefers-reduced-motion` by defaulting it off there.
- Works at the SM aggregate level too: the SM activity bar keeps a faint
  maximum of recent fill.

## Implementation steps

1. Add `useLaneHeat(trace, cursor, W, decay)` hook in `GPU/frontend/src/`.
2. Pass `heat` into `DieView`; blend in `fillFor`.
3. Add the toggle to the legend and persist it like other view settings.
4. Check dark theme tokens and the clean-design skin.
5. Verify performance at the largest profile (B300) at top speed.

## Acceptance criteria

- With the trail off, rendering is pixel-identical to today.
- Scrubbing back to cursor `c` shows the same glow as playing forward to `c`.
- A single tiled matmul visibly shows each tile's glow confined to one SM.
- No frame drops below 50 fps at max speed on the largest profile.
- Reduced-motion users get no trail by default.

## Effort estimate with reasoning

M (2 to 6 hours). One hook, one blend in an existing render function, one
toggle, plus a performance check. No backend change.

## Risks

- `GPU/frontend/src/` is in the in-flight Visual set's no-touch zone
  (CLAUDE.md, "In flight right now"). Implement after that work lands.
- Colour contrast in dark mode: test with the token set from spec 09.

## Status history

- 2026-12-04: Proposed.
- 2026-12-04 20:00 ET check: still Proposed. The Visual set landed on `add-ai-factory-twins` (`aef1dbd`, merged at `41255e5`) without building this item, so any wait on it is lifted. It also wrapped `GPU/frontend/src/components/DieView.tsx` in twin-ui's `MapFrame` / `useAccessibleMap` (each SM is a named region, "lit" when any lane is busy); the afterglow must keep those region props and can reuse the busy-SM set.
- 2026-12-06 00:00 ET check: **Implemented** in John's `8a5be8a` on `add-ai-factory-twins` ("Implement the DCI catalog (DCI-001 to DCI-055)"). Code confirmed at `GPU/frontend/src/laneHeat.ts`. The commit's record (`duet_claw_improvements/IMPLEMENTATION_2026-12-05.md`) says: Built.
