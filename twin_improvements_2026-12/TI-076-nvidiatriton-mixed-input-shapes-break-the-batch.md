# TI-076 NvidiaTriton: the dynamic batcher only joins requests of the same shape, so two alternating input sizes leave no batch at all
- **Category:** Intelligence
- **Priority:** P1
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
The twin's 68 requests are identical, which is the case most favourable to dynamic
batching. Real traffic with variable sequence lengths or image sizes does not
concatenate unless the model config allows ragged inputs or the client pads to a few
sizes. With two shapes strictly alternating, the same arrivals run as 68 batches of one:
170 ms of GPU time, the batching-off figure, under a config that says `max_batch_size:
8`.

## Current state
`NvidiaTriton/backend/app/engine.py`: `run_schedule(arrival_times, max_batch, delay_us,
max_queue_size)` takes arrival times only, and `Request` has no shape. `frontier.py`
(DCI-034) sweeps delay, `generate.py` (DCI-119) is token generation, `overflow.py` is
the bounded queue. A grep for "ragged" in the twin returns nothing.

## Proposed design
Add an optional `shapes: list[str]` argument to `run_schedule`: a batch is the longest
run of equal-shape requests at the head of the queue, up to `max_batch`; a mismatch
behind the head closes the batch at once. `None` keeps today's behaviour exactly.
Add `shapes.py` with four traffic mixes over the same arrivals: one shape, two
alternating, four random from a fixed table, and four padded to one length (execution
cost grows by an estimated padding factor). Each row reports executions, mean batch, GPU
ms, p99 latency. `GET /api/shapes` and a panel under the comparison rows; the lanes
colour requests by shape. The panel states the three remedies: pad at the client, bucket
into separate models, or `allow_ragged_batch` where the backend accepts it.

## Implementation steps
1. Read `dynamic_batch_scheduler.cc` and Triton's ragged-batching documentation and
   record the exact head-of-queue rule in `VERIFICATION.md`; adjust the model if Triton
   reorders.
2. Add the argument and `shapes.py` with tests.
3. Add the panel, copy at levels 1, 3 and 5, and a smoke selector.

## Acceptance criteria
- `run_schedule` with `shapes=None` or one shape reproduces today's schedule exactly.
- Two alternating shapes give 68 executions and 170 ms of GPU time (68 x 2.5 ms).
- No batch ever mixes shapes.
- Padding restores batching (19 executions at a padding
  factor of 1.0) and above 1.0 costs more GPU time than one shape.
- `requestsDropped` is 0 in every row, and golden digests of `/api/batch` are unchanged.

## Sources to confirm
To confirm: the matching rule, whether a mismatch forces the pending batch out without
waiting for the delay, and which backends support ragged input. The cost model and
padding factor are the twin's estimates.

## Risks
The result depends on how regularly shapes alternate. Show the random mix beside the
worst case so the reader does not take 68 batches of one as typical.
