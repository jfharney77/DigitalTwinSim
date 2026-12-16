# IMP-088 Stop one bad name or file from turning GPU's live routes into 500s

- **Category:** Correctness
- **Visual:** no
- **Priority:** P2
- **Effort:** M (2-6 h)
- **Scope:** `GPU/backend/app/live_store.py`, `GPU/backend/app/main.py`

## Problem
Each case below was run with `TestClient` against a temporary sessions directory.

- A 300-character name to `POST /api/live/session`, `PATCH /api/live/sessions/{id}` or `POST /api/live/import` answers 500: `_slug` has no length limit and the file system refuses the name.
- After the failed start, `_session_id` is already set, so the next `POST /api/live/ingest` also answers 500 until someone calls `DELETE /api/live/session`.
- One `.jsonl` that is not UTF-8 makes `GET /api/live/sessions` and `GET /api/health` answer 500, because `list_sessions` opens every file.
- A truncated `measurements.json` makes `GET /api/measurements` answer 500 and a new measurement answer 422. `record_measurement` writes it with a plain `write_text`, so an interrupted process can leave exactly that. The file is tracked in git.

`/api/health` also reads up to 500 recordings line by line on every ping just to count them.

## Proposed change
- Cap the slug at 60 characters and refuse names over 200 with 422.
- In `start_session`, create the file before assigning the hub's state.
- In `list_sessions`, skip an unreadable file and list it with `eventCount: 0` and a `corrupt` flag.
- Write `measurements.json` to a temporary file and `os.replace` it. On a parse failure, move the bad file to `measurements.json.bad`, log it and start empty.
- Have health count files with `glob` without opening them.

## Implementation steps
1. Change `_slug`, `start_session`, `list_sessions`, `record_measurement`, `measurements` in `live_store.py`.
2. Add a `corrupt` field to `SessionInfo` and to `GPU/frontend/src/types.ts`; show it in `LivePage.tsx`.
3. Change the health route in `main.py`.
4. Add one test per case above.

## Acceptance criteria
- None of the five requests above answers 500.
- A failed session start leaves the hub with no active session.
- With one corrupt recording present, the others still list and replay.
- `test_api_surface_snapshot` passes unchanged.

## Risks
Moving a damaged calibration file aside loses the history until someone repairs it by hand; keeping the `.bad` copy makes that possible.
