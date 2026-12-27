# IMP-017 Draw the legend's Failed and Absent keys so they can be told apart

- **Category:** Visual
- **Visual:** yes
- **Priority:** P3
- **Effort:** S
- **Scope:** packages/twin-ui/src/components/legend

## Problem
`Legend.tsx` shows the state key as 12 px squares. `.tw-legend-dashed` and `.tw-legend-dotted` only change `border-style` on a 1.5 px grey border around a dark fill, which at this size looks like one solid dark square: in `e2e/artifacts/DellDataLakehouse/compare.png` "Failed: dashed outline" and "Absent or not built: dotted outline" have identical swatches. `Legend` is used by 124 frontends. It also lists "Failed" on maps and traces where nothing can fail, against its own comment that nothing is listed that the anatomy does not contain.

## Proposed change
State swatches become 28 x 18 px inline SVG samples drawn the way the map draws them: a lit sample with the heavy amber edge; a failed sample with a long-dash edge in the failed colour and a diagonal stroke; an absent sample with no fill and round dots spaced widely. Kind swatches are unchanged. The "Failed" row appears only when the twin says its current trace has failures. Text stays as is. Same in both themes, since the samples carry their own dark ground.

## Implementation steps
1. Replace the three `<i>` state swatches in `Legend.tsx` with small SVGs and update `legend.css`.
2. Confirm how the maps actually draw failed and ghost regions and match those strokes.
3. Add a `hasFailures` prop (default true, so nothing changes until a twin passes it) and pass `trace.some(s => s.failedRegions?.length)` in pilots that lack failure scenarios.
4. Add the states to `npm run gallery` and a unit test.

## Acceptance criteria
- At 100% zoom the three state samples are visibly different in greyscale.
- A twin passing `hasFailures={false}` shows no Failed row.
- Legend keyboard and screen-reader text is unchanged.

## Risks
Passing the prop everywhere means touching many `App.tsx` files; the default avoids that at the cost of keeping the extra row on most twins for now.
