# IMP-055 All 142 start_backend.sh scripts listen on every interface; default to loopback

- **Category:** Security
- **Visual:** no
- **Priority:** P2
- **Effort:** S
- **Scope:** `*/scripts/start_backend.sh`, `scripts/dev.sh`, `scripts/new_twin.py`

## Problem
All 142 `start_backend.sh` scripts contain `--host 0.0.0.0`, with `--reload`. `DellPowerStore/scripts/start_backend.sh` ends `exec uvicorn app.main:app --reload --host 0.0.0.0 --port 8002`. `scripts/smoke.sh` already uses `--host 127.0.0.1`.

The CORS list in `twinkit/api.py` limits browsers to localhost origins, but it does nothing against a direct request from another machine on the network. Two things are reachable that way:

- `POST /api/ask` on the backends that mount `twinkit.ask` (`DellPowerStore`, `DellIR7000`, `DellPowerEdgeR760`, `DellPowerEdgeR760xa`). When `ANTHROPIC_API_KEY` is set, anyone who can reach the port spends it. I saw no authentication or local rate limit in `twinkit/ask.py`.
- `DELETE /api/live/sessions/{session_id}` and the import and ingest routes in `GPU/backend/app/main.py`, which change files under `GPU/backend/sessions/`.

The vite proxy targets `http://localhost:<port>`, so the browser path does not need the wider binding.

## Proposed change
Bind `127.0.0.1` by default and let an environment variable widen it for the one case that needs it.

## Implementation steps
1. In every `start_backend.sh`, replace `--host 0.0.0.0` with `--host "${TWIN_HOST:-127.0.0.1}"`.
2. Do it with a one-off rewrite and check the diff is one line per file.
3. Document `TWIN_HOST=0.0.0.0` in `GPU/README.md` for a probe on another machine sending to `/api/live/ingest`.
4. Add a rule to `tools/check_twins.py` rejecting a literal `0.0.0.0` in a start script.

## Acceptance criteria
- `grep -l "host 0.0.0.0" */scripts/start_backend.sh` returns nothing.
- `scripts/dev.sh DellPowerStore` still serves the app at `http://localhost:5175`.
- With `TWIN_HOST=0.0.0.0`, the backend answers on the machine's LAN address.

## Risks
Under WSL2, whether a Windows browser still reaches a loopback-bound backend directly (not through the vite proxy) is to confirm on the owner's machine. The frontend path is unaffected because the proxy runs inside WSL. Anyone relying on LAN access must set the variable.
