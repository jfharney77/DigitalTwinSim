"""The sliders on the desk page recompute both battery lives in the browser
(frontend/src/life.ts), a second copy of app/load.py's arithmetic. The
frontend's tests hold that copy to a table saved from this backend, and this
test keeps the saved table equal to what the backend computes today, so the
`node --test` cases can never pass on stale figures.

Regenerate after a deliberate change:
    REGEN_FIXTURES=1 .venv/bin/python -m pytest -q tests/test_frontend_fixture.py
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from app import load
from app.engine import figures

FIXTURE = Path(__file__).resolve().parents[2] / "frontend" / "test" / "lifeFixture.json"

AWAKE_H = (1.0, 4.0, 8.0, 12.0, 24.0)
ACTIVE_DAYS = (1.0, 5.0, 7.0)
MOVE_H = (0.0, 0.25, 0.5, 2.0)
KEYSTROKES = (0.0, 10_000.0, 20_000.0)


def build() -> dict:
    desks = []
    for awake_h in AWAKE_H:
        for active_days in ACTIVE_DAYS:
            for move_h in MOVE_H:
                if move_h > awake_h:
                    continue
                for keystrokes in KEYSTROKES:
                    desks.append({
                        "awakeH": awake_h, "activeDays": active_days, "moveH": move_h,
                        "keystrokes": keystrokes,
                        "kbMonths": load.keyboard_months(awake_h, keystrokes, active_days),
                        "mouseMonths": load.mouse_months(move_h, awake_h, active_days),
                        "keystrokeShare": load.keystroke_share(awake_h, keystrokes, active_days),
                    })
    return {
        # camelCase as on the wire.
        "figures": figures().model_dump(by_alias=True),
        "desks": desks,
        # Movement at which the mouse lasts exactly as long as the keyboard.
        "crossMoveH": load.mouse_move_h_for(load.keyboard_months()),
    }


def _text(data: object) -> str:
    return json.dumps(data, indent=1, sort_keys=True, ensure_ascii=False) + "\n"


def test_the_saved_fixture_is_what_the_backend_computes():
    text = _text(build())
    if os.environ.get("REGEN_FIXTURES"):
        FIXTURE.parent.mkdir(parents=True, exist_ok=True)
        FIXTURE.write_text(text, encoding="utf-8")
    assert FIXTURE.read_text(encoding="utf-8") == text, (
        "frontend/test/lifeFixture.json is stale; see this file's docstring"
    )


def test_the_grid_covers_the_defaults_and_the_specs_rows():
    desks = build()["desks"]
    assert len(desks) >= 40
    find = lambda **kw: next(d for d in desks if all(d[k] == v for k, v in kw.items()))
    default = find(awakeH=8.0, activeDays=5.0, moveH=0.5, keystrokes=10_000.0)
    assert round(default["kbMonths"], 1) == 37.2 and round(default["mouseMonths"], 1) == 34.8
    assert round(find(awakeH=8.0, activeDays=7.0, moveH=0.5, keystrokes=10_000.0)["kbMonths"], 1) == 27.5
    assert round(find(awakeH=8.0, activeDays=5.0, moveH=2.0, keystrokes=10_000.0)["mouseMonths"], 1) == 12.1
