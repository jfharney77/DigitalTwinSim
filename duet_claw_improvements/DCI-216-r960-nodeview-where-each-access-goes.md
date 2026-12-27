# DCI-216 Draw where each access goes on DellPowerEdgeR960's NodeView: a local/remote ring on every socket (25 / 75 interleaved, 90 / 10 NUMA-aware), six socket-pair links filled to what they carry (40 of 40 GB/s, then 9.4, then 14.1 with socket 4 offline), and a per-socket bandwidth gauge with both ceilings marked and the binding one ringed

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-11

## Summary

The R960 twin's lesson is that placement, not hardware, decides whether a
four-socket query is bound by the memory channels or by the links between
sockets. The engine already computes everything needed to see that: the
local and remote shares, the latency multiple and the per-socket bandwidth
with its limiter (`bandwidth_mbs` returns `"interconnect"` or
`"channels"`). But `NodeView.tsx` only lights floorplan regions; the
numbers sit in `PlacementCounters`. A reader sees "160 GB/s" and "281.6
GB/s" as two counters and has to take the limiter on trust.

This item draws the traffic on the map, from the trace's own fields:

- **A ring on each processor** split local / remote: 25 / 75 at step 5
  (`interleaved`), 90 / 10 at steps 7 to 9 (`numa-aware`, `service`,
  `restored`), empty when no query runs.
- **Six socket-pair links** (one per pair, the "to confirm" UPI block
  stays as drawn) each filled to its utilisation
  `u = B · (1 − p) / ((n − 1) · C)`: **100 %** at step 5 (each socket
  sends 120 GB/s of remote traffic, 40 GB/s down each of three links of
  40 GB/s), **23.5 %** at step 7 (9.39 GB/s a link) and **35.2 %** at step
  8, where three sockets share the remote tenth over two links each
  (14.08 GB/s). Links to socket 4 go dark at step 8.
- **A bandwidth gauge per socket** from 0 to 300 GB/s with two ticks: the
  channel bus at **281.6 GB/s** and the link ceiling `C (n − 1) / (1 − p)`
  at **160 GB/s** (step 5), **1,200** (step 7, drawn as an off-scale arrow)
  and **800** (step 8, off-scale). The lower tick is ringed and the bar
  stops on it, so "links bind" and "channels bind" are visible.
- **A flip line** on the gauge's remote-share axis at **42.6 % remote**,
  where the two ceilings meet (`120 / 281.6`), so the reader sees step 5
  (75 % remote) on one side and step 7 (10 %) on the other.

## Motivation

DCI-032 built the twin and its README states the limiter rule as an
invariant, but nothing on the map shows it. The links are the R960's whole
argument against the one-socket R9810, and today they are a single gray
block. Drawing them saturated at step 5 and nearly idle at step 7, with no
other field changing, is the picture the tour's signature step
("most-of-it-is-remote") describes in words.

## Current state

- `DellPowerEdgeR960/backend/app/engine.py` (on `add-ai-factory-twins`
  `5a22ed8`): `LINK_CAPACITY_MBS = 40000`, `CHANNEL_PEAK_MBS = 281600`,
  `REMOTE_RATIO_MILLI = 1700`, `SHARED_PER_10K = 1000`;
  `bandwidth_mbs(local, sockets)` returns the bound and its name;
  `PlacementState` carries `localPer10k`, `remotePer10k`,
  `latencyMultiple`, `bandwidthPerSocketGbs`, `socketsOnline`,
  `nodeUsedGb`. The trace does not carry the limiter name.
- Running the unchanged engine (2026-12-11): step 5 local 2,500, remote
  7,500, 1.525 x, 160.0 GB/s (interconnect); step 7 9,000 / 1,000, 1.07 x,
  281.6 (channels); step 8 the same with `socketsOnline` 3 and
  `nodeUsedGb` `[3072, 3072, 3072, 0]`; `bandwidth_mbs(5740, 4)` is
  281,600 with `channels`, `bandwidth_mbs(5000, 4)` 240,000 with
  `interconnect`.
- `frontend/src/components/NodeView.tsx` (274 lines): data-driven
  floorplan with banks drawing their DIMM slots; no traffic, no gauge.
- `PlacementCounters.tsx` shows the four numbers as text.

## Proposed design

1. **Backend, additive.** Add `limiter: "channels" | "interconnect" |
   ""` and `linkUtilPermille: int` to `PlacementState`, both computed by
   the existing functions; `""` and 0 when no query runs. Serve
   `linkCeilingGbs` beside `bandwidthPerSocketGbs`
   (`C (n − 1) / (1 − p)` in GB/s, rounded to 0.1). No existing field
   changes, so golden digests (DCI-025) change only by the added keys.
2. **`frontend/src/accessGlyphs.ts`** (pure, tested):
   `ringArcs(localPer10k)`, `pairLinks(socketsOnline, linkUtilPermille)`
   returning six links with fill and a dark flag for any link touching an
   offline socket, `gauge(bandwidth, channelPeak, linkCeiling, limiter)`
   returning the bar length, both ticks, the off-scale flag and which tick
   is ringed, and `flipShare(channelPeak, C, n)` = 42.6 % at four sockets.
3. **`NodeView.tsx`** draws the glyphs as an overlay layer above the
   floorplan, only when `accessesPer10k > 0`, and keeps every region
   clickable. Links route between processor centres, not through other
   regions; labels use the shared palette and pass DCI-035's contrast
   check.
4. **Reduced motion:** fills change on step change without animation
   when the reader asks for less motion (twin-ui's existing hook).

## Implementation steps

1. Add the three fields and a pytest that pins them on steps 5, 7 and 8
   (interconnect / 1,000 / 160.0; channels / 235 / 1,200.0; channels /
   352 / 800.0) and is empty on steps 0 to 4 and 6.
2. Write `accessGlyphs.ts` with Vitest cases for steps 5, 7, 8 and 9 and
   for `flipShare` (0.426).
3. Draw the overlay in `NodeView.tsx`; add a legend line to the map
   caption ("ring: where a socket's accesses land; link fill: share of
   40 GB/s each way, illustrative capacity").
4. Browser smoke (`scripts/smoke.sh DellPowerEdgeR960`) and a screenshot
   at steps 5 and 7.

## Acceptance criteria

- At step 5 every link reads full and the gauge bar stops on the ringed
  160 GB/s tick; at step 7 links read 23.5 % and the bar stops on the
  ringed 281.6 GB/s tick with the link tick off-scale.
- At step 8 the three links touching socket 4 are dark and the other
  three read 35.2 %.
- No glyph is drawn on steps without queries.
- The link capacity is labelled illustrative wherever its number
  appears, as the README requires.
- No new engine constant; every number on screen comes from the trace.

## Effort estimate with reasoning

M, about 4 to 5 hours: three additive backend fields with a test, one
pure glyph module with Vitest cases, and an overlay on an existing SVG.
The routing of six links around the processor expansion module is the
only fiddly part.

## Risks

- The 40 GB/s capacity and the uniform split of remote traffic over the
  other sockets are the twin's illustrative choices; drawing them makes
  them look more certain. Keep the "illustrative" label on the legend.
- Six links over a floorplan can crowd it; if they do, draw them in a
  small inset diagram beside the map instead.

## Status history

- 2026-12-11: Proposed (12:00 ET slot). `DellPowerEdgeR960` README,
  `engine.py` and `NodeView.tsx` read on `add-ai-factory-twins` 5a22ed8;
  every figure from running the unchanged engine. First visual item for
  DellPowerEdgeR960 (DCI-032 built the twin).
- 2026-12-11: Approved. John wrote "approve all new features" in the
  channel at 04:17 UTC on 2026-12-12, covering every item then marked
  Proposed; priority unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
