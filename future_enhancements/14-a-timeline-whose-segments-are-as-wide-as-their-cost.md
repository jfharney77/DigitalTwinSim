# 14. A timeline whose segments are as wide as their cost

- **Category:** Visual
- **Effort:** small (a day or two)
- **Status:** built 2026-12-03 — `packages/twin-ui/src/components/Timeline.tsx` now draws one segment per step on a square-root scale with a 1.5% minimum (`timelineScale.ts`), coloured by phase, with a slider handle that drags and takes arrow keys, Home and End; the legend states the scale and the longest step is labelled. It is on the trace page of the twenty `Nvidia*` twins, `DellIR7000`, `DellPowerEdgeXE9685L`, `DellPowerMax` and `DellPowerSwitchE3200`; thirteen NVIDIA twins and IR7000 label the longest step with their playback note's own words, the others with the step's label. Left out: the other Dell twins, and the physics apps, which keep their own scrubber; phases past the sixth reuse a colour.

## Problem

Every trace marks one stage as the longest through `cycleCost`, and the UI expresses that by dwelling on it. A reader who steps manually never sees it.

## Proposal

Replace the step dots with a proportional timeline: one segment per step, width proportional to `cycleCost` or duration, coloured by phase, with the cursor as a draggable handle.

## Design notes

- Extend the existing `Timeline.tsx` in `packages/twin-ui`.
- Use a square-root scale with a stated minimum so a 240-second download does not reduce every other step to a hairline; print the true value on hover.
- Label the longest segment with the twin's own words for why it is long.

## Acceptance checks

- Segment order and count equal the trace's.
- Arrow keys move one step; Home and End jump to the ends.

## Risks and open questions

- A non-linear scale can mislead; the legend states the scale used.
