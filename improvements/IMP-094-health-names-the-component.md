# IMP-094 Make /api/health say which component answered, and check it

- **Category:** Engineering
- **Visual:** no
- **Priority:** P2
- **Effort:** M (2-6 h)
- **Scope:** `twinkit/api.py`, `scripts/dev.sh`, `scripts/smoke.sh`, `CustomerSetup/shared/setup.js`

## Problem
`health_payload` returns `{"status": "ok"}` and nothing else, so nothing can tell one twin from another.

- `ports.json` records a collision: `DellPowerMax` and `DellPowerSwitchE3200` both use backend 8005 and frontend 5178.
- `scripts/dev.sh` starts the backend script in the background and then polls `http://localhost:$BACKEND_PORT/api/health`. If another process already holds the port, uvicorn fails to bind while the poll succeeds against the stranger, and the script prints "backend up".
- The liveness chips in `CustomerSetup/shared/setup.js` fetch `http://localhost:<port>/` in `no-cors` mode, so anything on the port reads as "running". The link may then open the other product.

## Proposed change
Health answers `{"status": "ok", "component": "<directory>"}`; `make_app` takes the directory name, defaulting to the one derived from the caller's file path. `dev.sh` and `smoke.sh` compare it and stop with "port 8005 is held by DellPowerMax; stop it or set the port". The chips read health through the port and show "another twin is on this port: <name>" when it differs from `data-twin-start`.

## Implementation steps
1. Extend `health_payload` and `make_app`; keep `status` so existing readers work.
2. Add the field to GPU's own health route.
3. Add the comparison to `dev.sh` and `smoke.sh`.
4. Update `enrichChip` in `setup.js`, falling back to "running" when the field or CORS access is missing.
5. Accept the health change in the golden digests if they include it.

## Acceptance criteria
- With PowerMax running, `scripts/dev.sh DellPowerSwitchE3200` exits non-zero and names PowerMax.
- Every component's health carries its own directory name (one root test).
- The CustomerSetup link tests pass.
- The static build still passes `scripts/smoke_static.sh`.

## Risks
Reading JSON from the chip page depends on the Vite dev server permitting the 5170 origin, which I did not test. An old backend without the field must be treated as unknown, not wrong.
