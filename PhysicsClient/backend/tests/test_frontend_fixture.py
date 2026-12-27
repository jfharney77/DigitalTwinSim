"""The frontend's supply-bar and boost-window tests
(frontend/test/powerGlyphs.test.ts, DCI-101) run against traces saved from
this engine. This test keeps the saved file equal to what the engine emits
today, so the node tests can never pass on a stale trace, and it pins the four
frames the drawing was specified against.

Regenerate after a deliberate engine change:
    REGEN_FIXTURES=1 backend/.venv/bin/python -m pytest -q -p no:cacheprovider \\
        PhysicsClient/backend/tests/test_frontend_fixture.py
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from app.constants import value as C
from app.engine import simulate
from app.models import Scenario
from app.presets import AAA, AW_DESKTOP, GUIDED_SCENARIOS, LLM_GPU, PRO24_AIO, PROMAX_GPU, STRESS

FIXTURE = (
    Path(__file__).resolve().parents[2]
    / "frontend" / "test" / "fixtures" / "supply-traces.json"
)

# Only what the drawing reads, one array per field, to keep the file small.
FIELDS = (
    "cpuPowerW", "gpuPowerW", "npuPowerW", "basePowerW", "fanPowerW",
    "systemPowerW", "acInputW", "batteryDischargeW", "chargeW",
    "psuEfficiency", "boostLeftS", "plState", "poweredOn",
)

# Devices no guided scenario plays: the tower (one source, no battery) and a
# Pro Max Plus without the NPU card (an engine zone with nothing in it).
EXTRA = {
    "tower-aaa": Scenario(config=AW_DESKTOP, workload=AAA, duration_s=120),
    "promax-no-npu": Scenario(config=PROMAX_GPU, workload=LLM_GPU, duration_s=60),
    # The all-in-one (DCI-162): a panel among the loads, a PSU as the source.
    "aio-burst": Scenario(config=PRO24_AIO, workload=STRESS, duration_s=60),
}
# Guided scenarios the drawing needs no frames from, left out so the file stays
# small: the all-in-one is covered above, and the 90-minute adapter run adds
# nothing the drawing has not seen.
NOT_SAVED = {
    "label-says-65w", "adapter-in-the-box", "dusty-after-two-years",
    # Device-class rows (DCI-317, 292, 287): supplies the drawing has seen.
    "fold-it-back", "same-watts-wider-chip", "charger-in-the-drawer",
    # DCI-305, 282, 297: long charge and adapter runs, and a second tower.
    "an-hour-to-eighty", "the-bricks-own-heat", "small-supply-holds-the-turbo",
}


def _entry(scenario: Scenario, guided: bool) -> dict:
    trace, _, _ = simulate(scenario)
    dumped = [s.model_dump(by_alias=True) for s in trace]
    assert [d["t"] for d in dumped] == list(range(len(dumped)))
    return {
        "guided": guided,
        "config": scenario.config.model_dump(by_alias=True),
        "events": [e.model_dump(by_alias=True) for e in scenario.events],
        "columns": {
            f: [_cell(f, d[f]) for d in dumped]
            # panelPowerW is on the wire only where a panel is modeled apart.
            for f in FIELDS + (("panelPowerW",) if "panelPowerW" in dumped[0] else ())
        },
    }


PL_STATES = ("idle", "pl2-boost", "pl1", "skin-limited", "budget-limited")


def _cell(field: str, value):
    """plState as an index into PL_STATES and poweredOn as 0/1: the two
    columns that would otherwise be a quarter of the file."""
    if field == "plState":
        return PL_STATES.index(value)
    if field == "poweredOn":
        return int(value)
    return value


def build() -> dict:
    scenarios = {
        g.id: _entry(g.scenario, True) for g in GUIDED_SCENARIOS if g.id not in NOT_SAVED
    }
    scenarios.update({k: _entry(v, False) for k, v in EXTRA.items()})
    return {"boostWindowS": C("pl2_tau_s"), "plStates": list(PL_STATES), "scenarios": scenarios}


def _text(data: dict) -> str:
    return json.dumps(data, sort_keys=True, separators=(",", ":")) + "\n"


def test_the_saved_traces_are_what_the_engine_emits():
    data = build()
    if os.environ.get("REGEN_FIXTURES"):
        FIXTURE.parent.mkdir(parents=True, exist_ok=True)
        FIXTURE.write_text(_text(data), encoding="utf-8")
    assert FIXTURE.read_text(encoding="utf-8") == _text(data), (
        "frontend/test/fixtures/supply-traces.json is stale; "
        "see this file's docstring"
    )


def test_the_four_frames_read_as_the_spec_table():
    """DCI-101's table, so the drawing's acceptance numbers are the engine's:
    (charger DC, battery out, system, CPU, GPU, NPU, base, fans)."""
    s = build()["scenarios"]
    table = {
        ("undersized-charger", 300): (180.0, 75.7, 255.7, 65.0, 163.6, 0.0, 24.0, 3.1),
        ("undersized-charger", 600): (180.0, 46.7, 226.7, 57.2, 144.0, 0.0, 24.0, 1.5),
        ("three-engines", 27): (0.0, 122.0, 122.0, 88.0, 6.9, 3.0, 24.0, 0.1),
        ("three-engines", 28): (0.0, 89.0, 89.0, 55.0, 6.9, 3.0, 24.0, 0.1),
    }
    for (sid, t), want in table.items():
        c = s[sid]["columns"]
        got = (
            round(c["acInputW"][t] * c["psuEfficiency"][t], 1),
            c["batteryDischargeW"][t], c["systemPowerW"][t], c["cpuPowerW"][t],
            c["gpuPowerW"][t], c["npuPowerW"][t], c["basePowerW"][t], c["fanPowerW"][t],
        )
        assert got == want, (sid, t, got)
