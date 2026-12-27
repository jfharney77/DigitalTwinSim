# IMP-060 One shared virtual environment instead of 142 copies using 11 GB

- **Category:** Performance
- **Visual:** no
- **Priority:** P2
- **Effort:** M
- **Scope:** `*/scripts/start_backend.sh`, `scripts/dev.sh`, `scripts/smoke.sh`, `scripts/build_static.py`, `scripts/link_twinkit.sh`

## Problem
Each `start_backend.sh` creates `<Component>/backend/.venv` on first run and runs `pip install -r requirements.txt` on every run. There are 142 such venvs on this machine, and `du -shc */backend/.venv` totals **11 GB**. For comparison, `node_modules` is 118 MB and `.git` 75 MB.

The requirements barely differ: 119 files are identical, 17 add `hypothesis`, 4 add `anthropic`, 2 raise the pydantic floor. Every new twin costs another install and roughly 80 MB, and starting a twin for the first time waits on pip.

## Proposed change
A single `.venv` at the repo root with the union of the requirements, used by all backends, with a per-component venv still honoured when present.

## Implementation steps
1. Add `requirements-all.txt` at the root and a generator or test that keeps it equal to the union of the component files.
2. Add `scripts/venv.sh`: print the interpreter to use (component `.venv` if it exists, else the root `.venv`, creating it if needed), install only when a hash of `requirements-all.txt` changes, and write the `twinkit.pth`.
3. Change `start_backend.sh` (all 142, generated) and `scripts/smoke.sh` to use it.
4. Make `reexec_in_venv` in `scripts/build_static.py` and the venv lookup in `scripts/check_budgets.py` and `twinkit/tests` use the same order.
5. Add `.venv/` cleanup instructions; delete nothing automatically.
6. Update `scripts/new_twin.py` docs.

## Acceptance criteria
- With no component venvs, `scripts/dev.sh DellPowerStore` starts using the root venv.
- A second start runs no `pip install`.
- `pytest` at the root behaves as today.
- Tests in `twinkit/tests` that skip with "has no .venv" (`test_ask.py`, `test_ask_numbers.py`) now run against the root venv.

## Risks
A component that needs a conflicting version loses isolation; the per-component fallback covers it. The `anthropic` extra would be installed for everyone, which is harmless because the feature stays off without a key.
