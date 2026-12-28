"""The frontend's drawing tests (DCI-181, frontend/src/*.test.ts) run against
data saved from this backend. This test keeps the saved files equal to what the
backend emits today, so the Vitest cases can never pass on stale figures.

Regenerate after a deliberate change:
    REGEN_FIXTURES=1 python3 -m pytest -q -p no:cacheprovider \\
        DellAlienwareArea51/backend/tests/test_frontend_fixture.py
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from app.anatomy import ANATOMY
from app.engine import FANS, LAYOUTS, REAR_FAN_CFM, VENT_K, layouts, simulate, simulate_clog, vent_split
from app.fancurves import fan_curve_response
from app.supply import supply_response
from twinkit.golden import normalise

FIXTURES = Path(__file__).resolve().parents[2] / "frontend" / "src" / "fixtures"


def build() -> dict:
    # camelCase as on the wire, at the standard reading level.
    rows = layouts()
    return {
        "anatomy.json": ANATOMY.model_dump(by_alias=True),
        "trace.json": [s.model_dump(by_alias=True) for s in simulate()],
        "layouts.json": [r.model_dump(by_alias=True) for r in rows],
        "clog.json": [s.model_dump(by_alias=True) for s in simulate_clog()],
        # DCI-309 and DCI-333: what the two chart helpers in charts.ts draw.
        "fancurves.json": fan_curve_response().model_dump(by_alias=True),
        "supply.json": supply_response().model_dump(by_alias=True),
        # What the layout rows do not carry: each bank's full-speed flow, the
        # direction each layout turns it, and the vent split at full speed.
        "fans.json": {
            "ventK": VENT_K,
            "rearFanCfm": REAR_FAN_CFM,
            "banks": {f.id: f.count * f.cfm_each for f in FANS},
            "flippedOut": [
                f.id for f, (_, _, d) in zip(FANS, next(l for l in LAYOUTS if l.id == "flipped").fans) if d == "out"
            ],
            "vents": {r.id: vent_split(r.passive_out_cfm) for r in rows},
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
        # To 9 significant digits, as the golden stores: the last bits of exp
        # and erfc differ between processors.
        saved = json.loads(path.read_text(encoding="utf-8"))
        assert normalise(saved) == normalise(json.loads(_text(data))), (
            f"frontend/src/fixtures/{name} is stale; see this file's docstring"
        )
