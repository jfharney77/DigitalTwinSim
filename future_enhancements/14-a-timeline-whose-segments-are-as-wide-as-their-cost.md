# 14. A timeline whose segments are as wide as their cost

- **Category:** Visual
- **Effort:** small (a day or two)
- **Status:** proposed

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
