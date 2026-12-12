"""The frontend's drawing tests (DCI-176, frontend/src/*.test.ts) run against
data saved from this backend. This test keeps the saved files equal to what the
backend emits today, so the Vitest cases can never pass on stale figures.

Regenerate after a deliberate change:
    REGEN_FIXTURES=1 python3 -m pytest -q -p no:cacheprovider \\
        DellProPrecision5/backend/tests/test_frontend_fixture.py
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from app.anatomy import ANATOMY
from app.engine import repair_ledger, simulate, soldered_counterfactual

FIXTURES = Path(__file__).resolve().parents[2] / "frontend" / "src" / "fixtures"


def build() -> dict:
    # camelCase as on the wire, at the standard reading level.
    cf = soldered_counterfactual(ANATOMY)
    return {
        "anatomy.json": ANATOMY.model_dump(by_alias=True),
        "trace.json": [s.model_dump(by_alias=True) for s in simulate()],
        # repair_ledger() for every region, on the machine as built and on the
        # soldered counterfactual. ledgerGlyphs.ts is held to this table.
        "ledger.json": {
            "real": {r.id: repair_ledger(ANATOMY, r.id).model_dump(by_alias=True) for r in ANATOMY.regions},
            "soldered": {r.id: repair_ledger(cf, r.id).model_dump(by_alias=True) for r in cf.regions},
        },
    }


def _text(data: object) -> str:
    return json.dumps(data, indent=1, sort_keys=True, ensure_ascii=False) + "\n"


def test_the_saved_fixtures_are_what_the_backend_emits():
    for name, data in build().items():
        path = FIXTURES / name
        if os.environ.get("REGEN_FIXTURES"):
            FIXTURES.mkdir(parents=True, exist_ok=True)
            path.write_text(_text(data), encoding="utf-8")
        assert path.read_text(encoding="utf-8") == _text(data), (
            f"frontend/src/fixtures/{name} is stale; see this file's docstring"
        )
