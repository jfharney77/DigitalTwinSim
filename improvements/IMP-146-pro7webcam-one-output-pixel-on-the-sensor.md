# IMP-146 DellPro7Webcam: draw one output pixel on the sensor, with its shutter time and the light it caught

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** M
- **Scope:** `DellPro7Webcam/frontend`

## Problem
The twin compares 4K at 60 fps with 1080p at 30. The second one gets twice the time and four sensor pixels for each output pixel. Neither fact is drawn. In `e2e/artifacts/DellPro7Webcam/phase-dusk.png` the sensor block carries one line, "179 e- · SNR 13.2", and the processor block "16.7 ms · +15.0 dB". These are text badges built in `App.tsx`. The trace holds `frameTimeMs`, `exposureMs`, `sensorPixelsPerOutput` and `electrons`. A noise patch already exists in `ShiftCounters.tsx`, so the result can be seen, but not its cause.

## Proposed change
Use the empty lower half of the sensor block for one output pixel. It is a single square when `sensorPixelsPerOutput` is 1 and a two-by-two group with one shared outline when it is 4. Dots inside stand for electrons, ten to a dot: 56 dots at the start of the default call, 2 at the end.

Above it, a shutter bar on a fixed 0 to 33.3 ms scale. The outlined length is the frame time and the filled length is the exposure. When `frameTimeLimited` is true the fill meets the outline's end and a stop mark is drawn there, so the reader sees that a darker room cannot buy more time.

In the scenario that switches to 1080p at 30, the bar doubles, the square becomes four, and the dots jump.

## Implementation steps
1. Add a pure helper: dot count from `electrons`, positions from a fixed low-discrepancy sequence so a given step always looks the same.
2. Draw both marks in `PowerMapView.tsx` through an optional overlay for region `sensor`; move the badge above them.
3. Use the same scale on every step and scenario.
4. Add "one dot is 10 electrons; positions are illustrative" to the caption.

## Acceptance criteria
- Dot count equals `electrons / 10`, rounded, with at least one hollow dot when it rounds to zero.
- The group has as many cells as `sensorPixelsPerOutput`.
- The stop mark appears exactly when `frameTimeLimited` is true.
- No animation is needed, so reduced motion draws the same picture; smoke passes.

## Risks
The sensor block is 14 by 30 units; a two-by-two group in good light needs several hundred dots, so the dot's value may have to be larger than 10 and stated. Larger `sensorPixelsPerOutput` values, as in 720p, need a grid of their own. Electron counts are the twin's estimates, as the page already states. I did not open the switch scenario's screenshot.
