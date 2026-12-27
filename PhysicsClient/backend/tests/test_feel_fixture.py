"""The frontend's loudness and feels-like tests (frontend/test/feel.test.ts,
DCI-064 and DCI-105) read a handful of frames saved from this engine. This
test keeps the saved file equal to what the engine emits today.

Regenerate after a deliberate engine change:
    REGEN_FIXTURES=1 backend/.venv/bin/python -m pytest -q -p no:cacheprovider \\
        PhysicsClient/backend/tests/test_feel_fixture.py
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from app.constants import value as C
from app.engine import simulate
from app.models import Environment, Scenario
from app.presets import AAA, AW_LAPTOP, GUIDED_SCENARIOS, SHELL_ABS

FIXTURE = (
    Path(__file__).resolve().parents[2]
    / "frontend" / "test" / "fixtures" / "feel-frames.json"
)

FIELDS = (
    "t", "poweredOn", "plState", "skinTempC", "skinContactC",
    "skinContactLongC", "onLap", "fanRpmPct", "noiseDba",
)


def _frames(scenario: Scenario, ticks: tuple[int, ...]) -> list[dict]:
    trace, _, _ = simulate(scenario)
    return [
        {f: trace[t].model_dump(by_alias=True)[f] for f in FIELDS} for t in ticks
    ]


def build() -> dict:
    by_id = {g.id: g.scenario for g in GUIDED_SCENARIOS}
    hand = by_id["same-heat-different-hand"]
    return {
        "roomDba": C("room_dba"),
        "skinCapC": C("skin_cap_c"),
        "frames": {
            # No shell material stated: the default build.
            "default": _frames(Scenario(config=AW_LAPTOP, workload=AAA), (0, 600)),
            "aluminium": _frames(hand, (237, 238, 1200)),
            "abs": _frames(hand.model_copy(update={"config": SHELL_ABS}), (238, 1200)),
            "abs-on-lap": _frames(
                Scenario(config=SHELL_ABS, workload=AAA,
                         environment=Environment(on_lap=True), duration_s=900),
                (900,),
            ),
            "quiet-cost": _frames(by_id["quiet-cost"], (0, 299, 1200)),
            "dark": _frames(by_id["render-on-battery"], (6000,)),
        },
    }


def _text(data: dict) -> str:
    return json.dumps(data, sort_keys=True, indent=1) + "\n"


def test_the_saved_frames_are_what_the_engine_emits():
    data = build()
    if os.environ.get("REGEN_FIXTURES"):
        FIXTURE.write_text(_text(data), encoding="utf-8")
    assert FIXTURE.read_text(encoding="utf-8") == _text(data), (
        "frontend/test/fixtures/feel-frames.json is stale; see this file's docstring"
    )
    assert FIXTURE.stat().st_size < 20_000
