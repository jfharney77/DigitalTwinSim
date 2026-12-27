# DCI-366 Draw the twelve memory channels as lanes on DellPowerEdgeR6715's ServerView: each lane as wide as its share of the bus (41.6 GB/s at 5,200 MT/s, 32.0 at 4,000, none when empty), the one doubled channel that narrows all twelve outlined as the cause, and a sweep-time bar for how long it takes to read every byte once (1.54 s at twelve DIMMs, 4.0 s at sixteen, twenty and twenty-four, 3.08 s from twelve 128 GB modules)

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-16

## Summary

The R6715 twin's one idea is that a second DIMM on any channel slows the
whole socket's memory bus. The map today lights the slots that hold a
DIMM, and the counters give capacity, MT/s and the bandwidth ceiling as
numbers. The reader never sees the mechanism: twelve channels sharing one
bus speed, so one doubled channel narrows the eleven that did nothing.

This item draws a lane from the processor to each channel's slot pair on
`ServerView`, as wide as that channel's bandwidth ceiling, and a sweep-time
bar under the map: capacity divided by bandwidth, the time the processor
would need to read all of its memory once. That one bar shows the trade
the twin is about, capacity bought with time.

## Figures from the trace (engine.py on `add-ai-factory-twins`, `simulate()`)

Run here with the twin's own engine at `5f368ec` (64 GB modules unless
noted). Per-channel lane = MT/s × 8 bytes; sweep = capacity ÷ ceiling.

| Step | DIMMs | Channels (two DIMMs) | Bus MT/s | Ceiling GB/s | Lane GB/s | Capacity GB | Sweep s |
|---|---|---|---|---|---|---|---|
| 7 onedpc | 12 | 12 (0) | 5,200 | 499.2 | 41.6 | 768 | 1.54 |
| 8 odd | 13 | 12 (1) | 4,000 | 384.0 | 32.0 | 832 | 2.17 |
| 9 doubling | 16 | 8 (8) | 4,000 | 256.0 | 32.0 | 1,024 | 4.00 |
| 10 doubling | 20 | 10 (10) | 4,000 | 320.0 | 32.0 | 1,280 | 4.00 |
| 11 twodpc | 24 | 12 (12) | 4,000 | 384.0 | 32.0 | 1,536 | 4.00 |
| 12 denser | 12 × 128 GB | 12 (0) | 5,200 | 499.2 | 41.6 | 1,536 | 3.08 |

Step 8 is the picture the twin needs most: the thirteenth DIMM adds 64 GB
(8 %) and takes 115.2 GB/s (23 %) from all twelve lanes, and only one
lane holds the cause. Steps 9 to 11 show that every two-per-channel build
has the same 4.0 s sweep, whatever its size, because capacity and
bandwidth grow together once the bus speed is set.

## Motivation

"One doubled channel sets the speed for all twelve" is stated in the
engine's docstring and in narration; on the map it is invisible. Lanes of
different widths make the shared bus a thing the eye can compare, and
the sweep bar turns two numbers (GB and GB/s) into the one a buyer weighs:
how long a full pass over memory takes.

## Current state

Read on `add-ai-factory-twins` (`5f368ec`):

- `DellPowerEdgeR6715/backend/app/engine.py`: `evaluate()` returns
  `channel_dimms` (per channel A to L), `bus_mts`, `bandwidth_gbps`,
  `capacity_gb`, `channels_with_two`; `bandwidth_gbps(channels, mts)` is
  channels × MT/s × 8 / 1000; `CHANNEL_SLOTS` maps each channel to its two
  slots; `ODD_COUNT = 13` is the trace's disallowed build.
- `frontend/src/components/ServerView.tsx` (193 lines): data-driven block
  map, lights the `active` slots, white-tab and black-tab marks per pair.
  No channel geometry, no lanes.
- `PopulateCounters.tsx`: the numbers as text.

## Proposed design

1. **Lane geometry, frontend only.** `frontend/src/channelLanes.ts`
   (pure): given the anatomy's processor region, each channel's two slot
   regions (from the existing slot ids via `CHANNEL_SLOTS`, which the API
   should expose as `anatomy.channels` if it does not already) and the
   state's `channel_dimms` and `bus_mts`, return twelve lanes:
   `{channel, from, to, gbps, doubled, empty}` with
   `gbps = channel_dimms > 0 ? bus_mts × 8 / 1000 : 0`.
2. **Drawing.** In `ServerView`, under the slot blocks and above the
   board: a lane per channel, width proportional to `gbps` (41.6 GB/s =
   the reference width), a thin dashed trace when empty. Lanes on a
   doubled channel get a ring at their slot end; all lanes at 4,000 MT/s
   share one muted colour so the narrowing reads as one event.
3. **Sweep bar.** Under the map: a horizontal bar of length
   `capacity_gb / bandwidth_gbps` seconds on a fixed 0 to 5 s axis, with
   the 12 × 64 GB figure (1.54 s) as a faint reference tick, labelled
   "time to read all memory once (ceiling, not a measurement)".
4. Behind an optional prop (`lanes`), so the tour and other pages draw
   exactly as before.

## Implementation steps

1. Add `channels` to the anatomy response if missing (channel → slot ids),
   with a test that it matches `CHANNEL_SLOTS`.
2. Write `channelLanes.ts` with Vitest cases pinned to the table above
   (12 lanes of 41.6; step 8: 12 of 32.0 and one ring; step 9: 8 of 32.0
   and 4 empty; sweep 1.54 / 2.17 / 4.00 / 4.00 / 4.00 / 3.08).
3. Draw lanes and the sweep bar in `ServerView`; pass the prop from the
   trace page.
4. Check the default render with the prop off is unchanged.

## Acceptance criteria

- Lane widths equal `bus_mts × 8 / 1000` for every populated channel on
  every step, and zero for empty ones.
- Step 8 shows exactly one ringed lane and twelve lanes at 32.0 GB/s.
- Sweep values match the table to two decimals.
- Engine trace and its tests unchanged.

## Effort estimate

M (3 to 5 hours): one pure helper with tests, one SVG layer and one bar.
The only backend touch is exposing the channel map the engine already has.

## Risks

- The sweep is an arithmetic ceiling; real throughput is lower, and the
  label must say so (the engine's docstring already does).
- At 1U scale the lanes cross the DIMM rows; if the anatomy's slot
  layout puts both rows on one side, route lanes to the pair's midpoint.

## Status history

- 2026-12-16: Proposed (catalog run, 12:00 ET slot, started from the
  channel). Table from the R6715 engine run here at `5f368ec` with the
  repo's `twinkit`; lane widths and sweep times computed from its output.
- 2026-12-27: Approved by John ("Yes, update the catalog", 11:29 UTC, in answer
  to a question about approving DCI-351 to DCI-406).
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
