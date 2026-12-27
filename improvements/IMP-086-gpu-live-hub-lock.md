# IMP-086 Lock GPU's LiveHub so two concurrent posters cannot corrupt a recording

- **Category:** Correctness
- **Visual:** no
- **Priority:** P1
- **Effort:** S (<2 h)
- **Scope:** `GPU/backend/app/live_store.py`, `GPU/backend/tests/`

## Problem
`live_ingest` is a sync route, so FastAPI runs it on a thread pool. `LiveHub.ingest` (`GPU/backend/app/live_store.py`) takes no lock: it reads the clock for `t_ms`, folds from `self._latest`, appends to the file, bumps `_event_count` and replaces `_latest`.

Two writers are the designed case: `twin-sampler` posts telemetry while a probe posts kernel events. If thread A stamps first and writes second, the file holds stamps out of order, and `replay()` in `live.py` refuses it.

Reproduced with six threads calling `HUB.ingest`, 100 events each, into a temporary sessions directory. `GET /api/live/sessions/{id}/trace` then answered 422: `recording ... is corrupt: non-monotonic stamp: 9.977 after 11.286`. The recording cannot be replayed or summarised afterwards. The same window lets two folds start from one `_latest`, losing per-SM progress counts, and lets `stop_session` clear `_session_id` mid-ingest. `record_measurement` is an unlocked read-modify-write of `measurements.json`.

Subscriber queues are `asyncio.Queue` objects filled from a worker thread, which asyncio does not support.

## Proposed change
One `threading.RLock` on the hub around `start_session`, `stop_session`, `ingest`, `record_measurement`, `delete_session`, `rename_session` and `import_session`. Stamping, folding and appending happen inside it. Capture the event loop in `subscribe()` and publish with `loop.call_soon_threadsafe`.

## Implementation steps
1. Add the lock and wrap the methods above.
2. Store `(queue, loop)` on `Subscriber`; publish through the loop, keeping the dropped-frame count.
3. Add `test_concurrent_ingest_replays` using threads and a temporary `SESSIONS_DIR`.
4. Keep `live.py` untouched; the purity test still applies to it.

## Acceptance criteria
- With eight threads and 1,000 mixed events, the trace route answers 200, `total` equals the number of accepted events and stamps are non-decreasing.
- Concurrent `kernel_progress` events converge to the same counts as the same events sent one by one.
- `test_live.py` and the streaming tests pass unchanged.

## Risks
The lock covers one file append per event, which is small beside HTTP handling. It protects one process only; running uvicorn with several workers would still be wrong, and the scripts do not.
