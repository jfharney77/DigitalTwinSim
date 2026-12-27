# IMP-156 NvidiaGSync: place this step's frames on a refresh-range ruler under the signal chain

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** M
- **Scope:** `NvidiaGSync/frontend`

## Problem
Everything the twin says depends on where frames fall: inside the panel's range, under the 48 Hz floor or over the 360 Hz ceiling. The signal chain looks the same in each case. In `e2e/artifacts/NvidiaGSync/step-3.png`, "Below the floor", every block and arrow from the GPU to the panel is lit and nothing marks this as the step where the display runs out of range. The range appears only in the description, and the step's 25.0 to 43.6 fps only in a telemetry row (`FrameCounters.tsx`). The lanes lower down show tears and waits, which are the outcomes, without the limits that cause them.

## Proposed change
Use the free space under the left half of the chain for a ruler from 10 to 700 fps, on a log scale, with the panel's range drawn as a solid band between `minRefreshHz` and `maxRefreshHz`. Every frame in the step is a tick at its own rate, from `renderMs`.

Ticks inside the band are plain upright strokes. Ticks under the floor have a second, shorter stroke beside them for each repeat scan in `variableRepeats`, at the rate the display then scans. Ticks above the ceiling have a flat cap that stops at the band's edge. A faint line joins the ruler to the "Display output starts the scan" block.

A caption gives the count: "8 frames below the floor, repeated", from the band on each frame record.

## Implementation steps
1. Add a pure helper from the step's frame records and the two limits to tick positions and kinds.
2. Draw the ruler in `ChainView.tsx` below the `output` block, behind an optional prop, with the limits taken from the response so lab scenarios move the band.
3. On the Pulsar step add a mark at `pulsarMinHz`.
4. Add a written summary to the map's accessible description.

## Acceptance criteria
- Tick count equals `stepFrames`, and each tick's kind equals its record's band.
- Ticks at exactly 48 and 360 Hz are counted as the engine counts them.
- Changing the lab's limits moves the band.
- The low and ceiling steps can be told apart in greyscale; smoke passes.

## Risks
Sixteen ticks near 180 fps will coincide on the matched step; stack them upward rather than spread them sideways. The twin notes that the 48 Hz floor is illustrative and that real G-SYNC Pulsar monitors are listed from 1 Hz, so the ruler needs that note. I confirmed the per-frame fields in `models.py`, not how the client receives them in each scenario.
