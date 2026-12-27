# IMP-142 Dell27Plus4K: draw the request against the cable's bore, so 32.27 Gb/s visibly fails to enter 25.92

- **Category:** Visual
- **Visual:** yes
- **Priority:** P1
- **Effort:** M
- **Scope:** `Dell27Plus4K/frontend`

## Problem
The idea is that the cable decides the picture. In `e2e/artifacts/Dell27Plus4K/phase-refuse.png`, at "It does not fit: 124.5% of the link", the DisplayPort cable is a lit green block joined by the same solid blue lines as when a picture is flowing. `LinkView.tsx` sets `live` from the two ends being lit and nothing else, so a refused mode and a delivered one look alike on the cable. `gbpsNeeded`, `linkGbps` and `shareOfLink` are used only by the telemetry and the charts.

## Proposed change
Turn the space between the laptop and the monitor into a pipe. The bore is drawn at a height proportional to `linkGbps`. The request is a band at the same scale proportional to `gbpsNeeded`, arriving from the laptop.

On "request" and "refuse" the band is taller than the bore: the part that does not fit is crosshatched, the band stops at the cable's mouth with a flat stop bar, and the monitor side of the cable is an empty outline. On "eight_bit" the band fills the bore almost exactly (99.6%), and on "sixty_hz" it fills 62% of it. Before the link trains the bore is a dashed outline.

On the HDMI steps `linkGbps` is 0 because Dell does not give the rate. Draw that bore with open, broken edges and the words "rate not published", never as a zero-width pipe. When `depthEstablished` is false, the panel label says "120 Hz, depth unknown".

## Implementation steps
1. Add a pure helper returning bore height, request height, overflow and one of four states: untrained, fits, refused, unpublished.
2. Draw the pipe in `LinkView.tsx` over the `cable-dp` and `cable-hdmi` regions, extending beyond their 5-unit height where there is free space, with the cable name beside it.
3. Draw the monitor-side connector solid only when `refreshHzDelivered` is above 0.
4. Print delivered refresh and depth in the `panel` region.

## Acceptance criteria
- At the refuse step no solid line reaches the scaler, and the hatched part is 24.5% of the bore's height to within 1%.
- The HDMI steps never show a fill level.
- Refused and fits differ in shape, not only colour.
- Region rectangles are unchanged; `scripts/smoke.sh Dell27Plus4K` passes.

## Risks
The blanking behind 25.82 Gb/s is an estimate, and the page already says other timings do not fit. The pipe must not make a 0.4% margin look like a measured one, so keep "estimate" next to the number.
