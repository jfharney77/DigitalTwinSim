# IMP-087 Refuse foreign Host and Origin headers on every twin API

- **Category:** Security
- **Visual:** no
- **Priority:** P2
- **Effort:** M (2-6 h)
- **Scope:** `twinkit/api.py`, `twinkit/fastapi_stub.py`, `GPU/backend`

## Problem
`make_app` (`twinkit/api.py`) adds CORS only. CORS stops a foreign page reading a response; it does not stop a request that needs no preflight from being executed, and it does nothing against DNS rebinding.

Checked with `TestClient` against GPU:
- `POST /api/live/session` with no body and `Origin: http://evil.example` answered 200. `start_session` first calls `stop_session`, so any web page open in the user's browser can cut off a recording in progress or fill `sessions/` with empty files.
- `GET /api/health` with `Host: evil.example` answered 200. A rebound hostname therefore counts as same-origin and can read, rename and delete recordings.

Body routes are already safe from the simple form: a `text/plain` JSON ingest got 422 under the installed FastAPI 0.138.

## Proposed change
In `make_app`:
1. Add Starlette's `TrustedHostMiddleware` allowing `localhost`, `127.0.0.1`, `testserver`, plus names from `TWIN_ALLOWED_HOSTS`.
2. Add a small middleware that, for POST, PUT, PATCH and DELETE, answers 403 when an `Origin` header is present and is neither in the CORS list nor equal to the request's own host. Requests with no `Origin` (curl, the CUDA probe) pass.

## Implementation steps
1. Implement both in `twinkit/api.py`.
2. Make `twinkit/fastapi_stub.py` accept the new imports so the Pyodide build still loads.
3. Add tests in `twinkit/tests/` for the allowed and refused cases.
4. Check the backends that build `FastAPI` directly (`compose/backend/app/main.py`) and apply the same helper.

## Acceptance criteria
- The two requests above answer 400 or 403.
- A POST from the twin's own Vite origin and a header-less POST both still work.
- `scripts/smoke.sh GPU` and `scripts/smoke_static.sh` pass.
- The root `pytest` passes.

## Risks
The Vite proxy forwards the browser's `Host` unless `changeOrigin` is set; check a proxied request before merging. Anyone reaching a twin by machine name must add it to `TWIN_ALLOWED_HOSTS`.
