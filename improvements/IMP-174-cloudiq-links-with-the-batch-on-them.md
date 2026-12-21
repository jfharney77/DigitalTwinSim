# IMP-174 DellCloudIQ: connect the pipeline and mark where this batch of telemetry is

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** M
- **Scope:** `DellCloudIQ/frontend/src/components/PlatformView.tsx`

## Problem
The twin follows one batch of telemetry from four source systems to an insight. The map never shows the route. `PlatformView.tsx` draws a link between the gateway and the cloud only when that link is broken (`breakAt`, around line 86). On a healthy run (`e2e/artifacts/DellCloudIQ/pipeline.png`, `pipeline-detect.png`) eleven blocks stand apart and one or two glow. The reader cannot see that all four sources go through one gateway, that analytics and security both read the ingested data, or where the batch was a step ago. The failure scenario shows a cut in a line that was never there before.

## Proposed change
Draw the links permanently, as thin wires in the 4-unit gaps between columns: sources to gateway, gateway to ingest, ingest to analytics and to security, analytics to insight, security to insight, insight to assistant, and insight to action.

A link the batch has already crossed is solid. The link it is crossing now is bright with one marker on it. Links still ahead are faint and dashed. The batch marker carries the current `dataPoints` figure. The existing break then appears on a wire the reader has been watching, with the same cross and label.

## Implementation steps
1. Declare the link list beside the region kinds in the view, and a pure `batchPosition(phase)` helper.
2. Route wires between block edges with right angles in the column gaps.
3. Draw the break on the gateway-to-ingest wire, at its present position.
4. Show a second, smaller marker at the notify step, when a later collection is also in flight.
5. Add a test that every link names real regions.

## Acceptance criteria
- Every link joins two existing regions and crosses no third block.
- Exactly one link is marked current at steps 1 to 7, and it touches an active region.
- Passed, current and future links differ by dash and weight.
- In the connected-no-data scenario nothing beyond the break is marked passed for new batches.
- `scripts/smoke.sh DellCloudIQ` and the `reduced_motion` check pass; no golden changes.

## Risks
The link list is a reading of the twin's own descriptions, not a published Dell diagram, and the caption should say so. Check the security-to-insight link against the anatomy prose before drawing it. DCI-350 wants space on the customer's side of the break for its pile; leave the gateway's right edge clear.
