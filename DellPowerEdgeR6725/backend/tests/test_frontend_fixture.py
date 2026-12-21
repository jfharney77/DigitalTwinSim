"""The frontend's drawing tests (frontend/src/*.test.ts, DCI-296 and DCI-299)
run against data saved from this backend. This test keeps the saved files
equal to what the backend emits today, so the Vitest cases can never pass on
stale figures.

Regenerate after a deliberate change:
    REGEN_FIXTURES=1 python3 -m pytest -q -p no:cacheprovider \\
        DellPowerEdgeR6725/backend/tests/test_frontend_fixture.py
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from app.anatomy import ANATOMY
from app.engine import build_order, simulate
from app.leveling import leveled
from app.main import OPTIONS
from app.nearest import build_nearest

FIXTURES = Path(__file__).resolve().parents[2] / "frontend" / "src" / "fixtures"

#: One order of each kind the verdict layers draw differently: Require DLC
#: (the default), a ** cell, plain air on each fan tier, no matrix row, and a
#: class the air table refuses.
ORDERS = [
    ("9755", "10x25", "A2"),
    ("9845", "10x25", "A2"),
    ("9335", "10x25", "A2"),
    ("9355", "10x25", "A2"),
    ("9845", "8x25-a", "A2"),
    ("9455", "10x25", "A2"),
    ("9355", "10x25", "A3"),
    ("9115", "no-bp", "A3"),
]


def build() -> dict:
    # camelCase as on the wire, at the standard reading level.
    return {
        "anatomy.json": leveled(ANATOMY, 3).model_dump(by_alias=True),
        "options.json": OPTIONS.model_dump(by_alias=True),
        "orders.json": {
            "/".join(o): {
                "order": leveled(build_order(*o), 3).model_dump(by_alias=True),
                "coldPlates": [s.cold_plates for s in simulate(*o)],
            }
            for o in ORDERS
        },
        "nearest.json": {
            "/".join(o): leveled(build_nearest(*o), 3).model_dump(by_alias=True)
            for o in (ORDERS[0], ORDERS[1], ORDERS[6])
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
