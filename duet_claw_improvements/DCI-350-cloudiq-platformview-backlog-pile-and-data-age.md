# DCI-350 Show DellCloudIQ's "connected, but no data" outage on PlatformView itself: a pile of waiting batches on the customer's side of the break, one notch per five-minute batch (1 at the refusal, 3 when ingest starves, 24 when the score goes stale, 30 at the repair), an age tag on each cloud block ("newest data 120 min old"), and the 31 batches crossing the link at backfill, all read from fields the trace already carries but only the counters show

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-15

## Summary

DellCloudIQ's failure scenario (`connected-no-data`) is the onboarding
failure users report most: the system says connected and nothing
arrives. `PlatformView.tsx` draws the break well (a dashed red link
between the gateway and cloud ingest with a cross and the words "upload
refused at the company proxy"), and failing blocks are dashed in the
error colour. What the map does not show is the two quantities the
scenario is about. `minutesWithoutData` and `backlogPoints` are on every
step of the trace and appear only as numbers in `PipelineCounters.tsx`.
On the map, two hours of silence look the same as five minutes.

Three additions inside the existing map, read from the trace:

1. **A pile of batches behind the break.** On the customer's side of the
   break marker, a column of small stacked notches, one per
   five-minute batch waiting to leave (`backlogPoints /
   POINTS_PER_INTERVAL`): 1 at `blocked` (5,200 points), 3 at `starved`
   (15,600), 24 at `stale` (124,800), 30 at `repair` (156,000). Above
   about 12 notches the column folds into groups of six with a count, so
   it never outgrows the gap between the two blocks. The label under it:
   "156,000 measurements waiting on this side".
2. **Data age on the cloud blocks.** Ingest, analytics and insight each
   get a small tag "newest data N min old" while `minutesWithoutData > 0`
   (from 1 minute at `handshake` to 15, 120 and 150 at `starved`, `stale`
   and `repair`), drawn in the
   failed tint after the score is withheld (`scoreState`), so the map
   says why the Health Score is not shown.
3. **The backfill crossing.** At `backfill`, the pile empties across the
   link: the notches are drawn on the cloud side of the link, faded in
   order, with "31 batches delivered" (161,200 points, `_collected(9300)`)
   and the break marker gone. Under reduced motion the step simply shows
   the end state.

## Motivation

- The scenario's lesson is time and quantity: nothing is lost on the
  customer's side, the cloud just goes stale. The counters say it in
  numbers; the map, which is what a reader is looking at, does not.
- The break marker already argues "the picture does not blame the two
  blocks the prose clears" (comment in `PlatformView.tsx`). A pile on the
  customer's side of that marker carries the same honesty: the data is
  waiting where it was made.
- No catalog item has touched `DellCloudIQ/frontend` visually. DCI-183
  (time to full with honest uncertainty) is the only other CloudIQ item,
  and it is about capacity forecasts, not this scenario.

## Current state

- `DellCloudIQ/frontend/src/components/PlatformView.tsx`: draws regions,
  failed regions (dashed, `FAILED_FILL`, `FAILED_TEXT`), and `breakAt`
  (between the `gateway` and `ingest` kinds) with the "upload refused at
  the company proxy" label. Props: `anatomy`, `active`, `failed`,
  `selected`, camera and look; it receives no trace state.
- `DellCloudIQ/frontend/src/components/PipelineCounters.tsx`: shows
  `minutesWithoutData` and `backlogPoints` (and labels `backfill` as
  "backlog delivered").
- `DellCloudIQ/backend/app/models.py`: `PipelineState.minutes_without_data`,
  `backlog_points` ("Telemetry collected on the system but not yet
  delivered (illustrative)"), `failed_regions`, `score_state`,
  `elapsed_seconds`.
- `DellCloudIQ/backend/app/scenarios.py`: `INTERVAL_SECONDS = 300`,
  `POINTS_PER_INTERVAL = 5200`, `_collected(elapsed) = 5200 ×
  (elapsed // 300)`; step times 300, 310, 900, 7200, 9000, 9300 s;
  `backlog_points` 5,200 at `collect` and `blocked`, 15,600 at `starved`,
  124,800 at `stale`, 156,000 at `repair`, 0 at `backfill`, with 161,200
  delivered. The backfill copy already warns that "how much a real system
  keeps while it cannot send varies by product".

## Proposed design

- `src/backlogGlyphs.ts` (pure): `batches(state) = backlogPoints /
  POINTS_PER_INTERVAL` with `POINTS_PER_INTERVAL` served by the backend
  (add `pointsPerInterval` to `PipelineResponse` rather than copying
  5,200 into the frontend), `pileLayout(n, gapWidth)` returning notch
  rectangles and an optional fold count, and `ageTags(state, anatomy)`
  returning one tag per cloud-side block (kinds `ingest`, `analytics`,
  `insight`) while `minutesWithoutData > 0`.
- `PlatformView` gains optional `state` and `pointsPerInterval` props.
  Without them it renders exactly as today (the healthy path and the
  tour's camera mode rely on that).
- The pile sits between the gateway block's right edge and the break
  cross, bottom-aligned to the link. Notch fill: the gateway kind's
  active fill; outline in the failed tint while the break is shown.
- Age tags sit under each block's label at the map's existing small size;
  their text is leveled ("newest data 2 hours old" at novice,
  "staleness 120 min" at expert).
- Backfill: the delivered count comes from the step's own
  `dataPoints` delta, not from a typed 31.
- Accessibility: the pile and tags are added to the map's accessible
  description for the step ("30 batches waiting on the customer's side;
  the cloud's newest data is 150 minutes old").

## Implementation steps

1. Add `points_per_interval` to `PipelineResponse` (served from
   `scenarios.POINTS_PER_INTERVAL`) and to `types.ts`; check the
   camelCase key by hand as CLAUDE.md asks. Prove both traces' golden
   digests unchanged.
2. Write `backlogGlyphs.ts` with Vitest cases pinned to the trace:
   batches 1, 1, 3, 24, 30, 0 on `collect`, `blocked`, `starved`,
   `stale`, `repair`, `backfill`; age tags absent on the healthy path and
   reading 1, 5, 5, 15, 120 and 150 minutes on `handshake`, `collect`,
   `blocked`, `starved`, `stale` and `repair`; fold count present at 24
   and 30.
3. Draw the pile, tags and backfill state in `PlatformView.tsx`; pass the
   props from `App.tsx` on the Pipeline page.
4. Smoke the scenario route in light, dark and mobile; run DCI-035's
   contrast check on the new tints.

## Acceptance criteria

- On every step the pile's batch count times `pointsPerInterval` equals
  the trace's `backlogPoints`.
- Age tags appear only while `minutesWithoutData > 0` and show that
  value.
- With no `state` prop, `PlatformView` renders byte-identical SVG to
  today's (snapshot).
- The pile never overlaps the break label or either block at the
  mobile size.

## Effort estimate

M, about 4 hours. The data is already in the trace; the work is layout
(a pile that fits a narrow gap and folds cleanly), the default-unchanged
snapshot, and leveled tag text.

## Risks

- The backlog is illustrative and the twin says real systems may keep
  less; the pile's caption must keep the backfill caveat visible at
  every level, or the picture will promise more than the product does.
- If the anatomy's gap between gateway and ingest is too narrow at small
  sizes, fold earlier (the fold count is a parameter).

## Status history

- 2026-12-15: Proposed (catalog run, 20:00 ET slot). All figures are the
  scenario's own constants and step times on `add-ai-factory-twins` head
  `5f368ec`.
- 2026-12-15: Approved by John. He wrote "approve all DCI that has not
  been implemented yet" in the channel at 02:27 UTC on 2026-12-16 (21:27 ET
  on 2026-12-15), covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
