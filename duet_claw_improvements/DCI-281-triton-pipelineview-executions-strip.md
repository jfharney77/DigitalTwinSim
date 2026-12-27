# DCI-281 Draw the executions under NvidiaTriton's PipelineView: one block per GPU execution on a shared clock for both lanes, as wide as its run and as tall as its batch, so the reader sees 19 executions doing the work of 68 (72 ms of GPU time against 170 ms) and the batching-off lane's queue stretch to a 70.5 ms wait

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-13

## Summary

The NvidiaTriton twin already computes every execution of its dynamic
batcher: `BatchResponse.batches` carries one `BatchRecord` per run
(`dispatchUs`, `size`, `execUs`, `oldestWaitUs`, `reason`), and the
frontend's `types.ts` declares the type. No component draws it.
`PipelineView` lights regions, and `BatchCounters` prints totals, so the
two facts the twin exists to teach, that batching packs many requests
into one GPU run and that the batching-off copy pays in queueing, are
only ever read as numbers.

This item adds an **executions strip** to `PipelineView`, under the map:
two lanes on one time axis (0 to 340 ms, the longer run's end), the top
lane for dynamic batching and the bottom for batching off. Each
execution is a block placed at its dispatch time, as wide as its
`execUs` and as tall as its batch size. In the top lane a thin tail
before each block shows `oldestWaitUs`, the time its oldest request
waited, and the block's outline says why it left: `delay`, `full` or
`instance-free`. A cursor at the current step's `elapsedUs` crosses both
lanes, and blocks after it are drawn hollow.

## Motivation

The trace's three phases each make a different point, and the strip
makes each visible at a glance:

- **lone** (four requests 20 ms apart): every dynamic block is size 1
  with a 2 ms tail, the batcher's delay paid for nothing. Batching off
  has no tail at all.
- **stream** (48 requests 2.5 ms apart from 100 ms): the dynamic lane
  settles into ten size-4 blocks back to back (each 4.0 ms), each one
  leaving because the instance came free. The batching-off lane is a
  solid run of 2.5 ms blocks whose tails grow by 1.5 ms per request, to
  70.5 ms at 217.5 ms.
- **burst** (16 at 300 ms): two size-8 blocks, `full`, against sixteen
  single runs.

Run on `5f368ec` (scratch, unchanged engine): dynamic batching runs 19
executions for the 68 requests and keeps the GPU busy 72,000 µs; batching
off runs 68 executions and 170,000 µs. The dynamic run ends at 312 ms,
batching off at 340 ms. Stream throughput is 923.1 requests/s against
400.0, and the longest latency 12,000 µs against 73,000 µs. Those totals
are already in the comparison table; the strip shows where they come
from.

## Current state

- `NvidiaTriton/backend/app/engine.py`: `run_schedule`, `dynamic_run`,
  `single_run`, `batch_records(s)` (the dynamic run's records are served
  in `BatchResponse.batches`), `dispatch_reason`, `exec_us(n)` (2,000 µs
  plus 500 µs a request: 2,500 at 1, 6,000 at 8).
- `NvidiaTriton/backend/app/models.py`: `BatchRecord`, `BatchResponse`
  (`trace`, `settings`, `batches`, `comparison`).
- `NvidiaTriton/frontend/src/components/PipelineView.tsx`: region map
  with hops, `overlay` prop, tour camera; no time axis.
- `NvidiaTriton/frontend/src/components/BatchCounters.tsx`: totals.
- `NvidiaTriton/frontend/src/types.ts`: `BatchRecord`, `batches` typed
  but unused by any component.
- The batching-off run's executions are not served.

## Proposed design

1. **Backend, additive.** `BatchResponse.single_batches: list[BatchRecord]`
   = `batch_records(single_run())`. Reasons there are all `full` (a
   batch of one is full), which the strip shows as plain blocks. The
   golden trace is unchanged; only the response grows.
2. **`frontend/src/executions.ts`** (pure): `layoutStrip(batches,
   singleBatches, widthUnits)` returns blocks `{lane, x, w, h, tailX,
   reason, id}` on a shared scale `x = dispatchUs / endUs * width`,
   `h = size / maxBatchSize * laneHeight`, plus `cursorX(elapsedUs)`.
   Blocks narrower than 0.4 units keep 0.4 so a 2.5 ms run still shows.
3. **`PipelineView`** gains an optional `executions` prop; when given,
   the viewBox grows by one strip height and the strip is drawn below
   the regions in the anatomy's own units, so pan, zoom and tours keep
   working. Colours come from the existing `KIND_STYLE`: the `batcher`
   kind for the top lane, `baseline` (dashed outline, as the map already
   draws the baseline lane) for the bottom.
4. **Reason outlines.** `delay`: dotted outline (the batcher gave up
   waiting); `full`: solid; `instance-free`: no outline. A three-entry
   key sits at the strip's right end.
5. **Accessibility.** Each block is a `<g>` with a title: "Execution 6:
   4 requests, dispatched at 109.0 ms, ran 4.0 ms, oldest waited 3.0 ms,
   left when the instance came free." The strip is one region in
   `useAccessibleMap`'s order after the GPU.

## Implementation steps

1. Add `single_batches` to `BatchResponse` and `batch_response()`; add a
   test that its sizes sum to 68 and its `execUs` to 170,000.
2. Write `executions.ts` with tests: 19 and 68 blocks; dynamic block 6
   at 109,000 µs, size 4; burst blocks at 300,000 and 306,000 µs, size 8,
   reason `full`; last stream block of batching off (id 51) at 217,500 µs with tail
   70,500 µs; cursor at `elapsedUs`.
3. Thread `batches` and `singleBatches` from `App.tsx` into the
   `PipelineView` call on the trace page (not the compare or tour views
   unless the strip fits their camera).
4. Draw the strip, key and cursor; hollow blocks after the cursor.
5. Update `smoke.json` and the README's "What it shows".

## Acceptance criteria

- On the trace page the strip shows 19 blocks in the top lane and 68 in
  the bottom, and the sum of block widths per lane equals the lane's GPU
  busy time on the shared scale (72.0 and 170.0 ms).
- The stream phase's top-lane blocks are the ten size-4 blocks from
  109.0 ms; the bottom lane's tails grow to 70.5 ms.
- The cursor sits at the current step's `elapsedUs`; nothing after it is
  filled.
- `test_golden.py` passes unchanged; `executions.ts` tests pass; the
  frontend builds.

## Effort estimate with reasoning

M (about 4 to 5 hours): one additive response field with a test, one
pure layout helper with tests, and one drawing layer in an existing SVG.
The only care needed is the shared viewBox with the tour camera.

## Risks

- 68 narrow blocks in the bottom lane may merge at default zoom. They
  are meant to read as a solid run; the hover titles keep each one
  reachable.
- The overflow scenario (`/api/batch` with the failure trace) has a
  different arrival set; the strip must draw from whatever response is
  live, not from constants.
- The batching-off schedule is computed twice (comparison and strip);
  cache `single_run()` if it shows in timing.

## Status history

- 2026-12-13: Proposed (16:00 ET slot). `PipelineView.tsx`, `types.ts`,
  `engine.py` and `models.py` read on `add-ai-factory-twins` `5f368ec`;
  every number from running the unchanged engine in a scratch copy.
- 2026-12-15: Approved by John. He wrote "approve all DCI that has not
  been implemented yet" in the channel at 02:27 UTC on 2026-12-16 (21:27 ET
  on 2026-12-15), covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
