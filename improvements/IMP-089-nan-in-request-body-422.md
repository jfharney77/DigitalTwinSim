# IMP-089 Answer 422, not 500, when a request body carries NaN or Infinity

- **Category:** Engineering
- **Visual:** no
- **Priority:** P2
- **Effort:** M (2-6 h)
- **Scope:** `twinkit/api.py`, `twinkit/static_dispatch.py`, a root API test

## Problem
Python's JSON parser accepts the bare words `NaN` and `Infinity`. When pydantic then rejects the value, FastAPI's default validation handler echoes the input back, `JSONResponse` refuses to serialise a non-finite float, and the request dies with `ValueError: Out of range float values are not JSON compliant: nan`. The client sees a bare 500 with no field name.

I posted `NaN` into numeric fields of the POST routes and got 500 in all 17 scenario apps and in 32 other twins, including `PhysicsStorage /api/simulate`, `DellPowerScale /api/protection`, `NvidiaTriton /api/batch` and `DellPrivateCloud /api/plan`. Every component `main.py` uses `twinkit.api.make_app`, and no backend registers its own exception handler.

## Proposed change
Register one `RequestValidationError` handler in `make_app` that replaces non-finite numbers in `input` and `ctx` with their string names before encoding. Also refuse the three constants at parse time where a model holds a free `float` with no validation, so that NaN never reaches an engine.

## Implementation steps
1. Add the handler to `twinkit/api.py`.
2. Set `allow_inf_nan=False` on the shared `CamelModel` base (`twinkit/models.py`), or on the bases components actually use; check which first.
3. Mirror the behaviour in `twinkit/static_dispatch.py` so the hosted engine answers the same, and give `fastapi_stub` whatever import it needs.
4. Add a root test that walks every component's POST routes, puts `NaN` into each numeric field of a default body and asserts a status below 500.

## Acceptance criteria
- `POST /api/simulate` on PhysicsStorage with `{"config":{"units":NaN}}` answers 422 and names `config.units`.
- The walking test passes for every POST route in the repo.
- `python3 scripts/golden.py --check` passes: no served answer changes.

## Risks
Some components define their own model bases, so one setting may not cover all; the walking test finds the rest. Loading many `app` packages in one interpreter needs the turn-taking arrangement the root `conftest.py` already provides.
