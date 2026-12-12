"""The frontend's restore-order tests (frontend/test/restore.test.mjs,
DCI-090) run against plans saved from this engine. This test keeps the saved
file equal to what the engine emits today, so the node tests can never pass
on a stale plan.

Regenerate after a deliberate engine change:
    REGEN_FIXTURES=1 backend/.venv/bin/python -m pytest -q -p no:cacheprovider \\
        PhysicsResilience/backend/tests/test_frontend_fixture.py
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from app.engine import simulate_with_plan
from app.models import ResilienceConfig, Scenario, System
from app.presets import GUIDED_SCENARIOS

FIXTURE = (
    Path(__file__).resolve().parents[2]
    / "frontend" / "test" / "fixtures" / "restore-plans.json"
)

# The dependency graph on which the cost-per-pipe-hour rule loses
# (tests/test_restore.py): A is worth nothing itself and unlocks B.
TRAP = ResilienceConfig(estate_tb=30, systems=[
    System(id="x", name="X", tb=10, cost_per_h=10),
    System(id="a", name="A", tb=10, cost_per_h=0),
    System(id="b", name="B", tb=10, cost_per_h=100, needs=["a"]),
])


def build() -> dict:
    scenario = next(g for g in GUIDED_SCENARIOS if g.id == "ordered-recovery").scenario
    out: dict = {"systems": [s.model_dump(by_alias=True) for s in scenario.config.systems]}
    for policy in ("as-planned", "largest-first", "shared"):
        sc = scenario.model_copy(update={
            "config": scenario.config.model_copy(update={"restore_order": policy}),
        })
        trace, _, _, plan = simulate_with_plan(sc)
        out[policy] = plan.model_dump(by_alias=True)
        if policy == "as-planned":
            # The share back at the hours the curve steps, as the engine counts it.
            out["shareAtTick"] = {
                str(s.t_h): s.recovered_weight_pct for s in trace
                if s.t_h in (120, 126, 127, 133, 141, 169, 181, 182)
            }
    _, _, _, trap = simulate_with_plan(Scenario(config=TRAP))
    out["trap"] = trap.model_dump(by_alias=True)
    many = ResilienceConfig(estate_tb=90, systems=[
        System(id=f"s{i}", name=f"S{i}", tb=10, cost_per_h=i) for i in range(9)
    ])
    _, _, _, unchecked = simulate_with_plan(Scenario(config=many))
    out["unchecked"] = unchecked.model_dump(by_alias=True)
    return out


def test_the_saved_plans_are_what_the_engine_emits():
    built = json.loads(json.dumps(build()))
    if os.environ.get("REGEN_FIXTURES"):
        FIXTURE.parent.mkdir(parents=True, exist_ok=True)
        FIXTURE.write_text(json.dumps(built, indent=1) + "\n", encoding="utf-8")
    assert FIXTURE.exists(), "run with REGEN_FIXTURES=1 to write the fixture"
    assert json.loads(FIXTURE.read_text(encoding="utf-8")) == built
    assert FIXTURE.stat().st_size < 100_000
