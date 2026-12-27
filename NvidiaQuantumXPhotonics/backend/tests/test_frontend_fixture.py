"""The frontend's blast-radius layout tests (frontend/test/portTicks.test.ts,
DCI-126) run against a trace saved from this engine. This test keeps the
saved file equal to what the engine emits today, so the node tests can never
pass on a stale trace. The file is trimmed to the fields and regions those
tests read.

Regenerate after a deliberate engine change:
    REGEN_FIXTURES=1 backend/.venv/bin/python -m pytest -q -p no:cacheprovider \\
        backend/tests/test_frontend_fixture.py
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path

import app.availability as av
from app.anatomy import ANATOMY
from app.constants import FIT_HOURS, HOURS_PER_YEAR
from app.engine import (
    ARITHMETIC,
    CPO_PATH,
    FAILED_ELS,
    FAILED_OSA,
    PLUGGABLE_PATH,
    simulate,
)
from app.models import ResiliencyCounts
from app.scenarios import SLOT_EMPTY_LIMIT_MINUTES, simulate_laser_source_fails

FRONTEND = Path(__file__).resolve().parents[2] / "frontend"
FIXTURE = FRONTEND / "test" / "fixtures" / "marks.json"

# The fields portTicks.ts computes the marks from (its MarkState), plus the
# step's name and the scenario's module number.
STEP_FIELDS = [
    "step", "phase", "portsUp", "portsDown", "cfPortsDown", "lasersLit",
    "electricalLossDb", "cfElectricalLossDb", "slotEmptyMinutes", "failedEls",
    "failedOsa", "darkPorts", "crossedPorts",
]
REGIONS = ["mpo", "els-bank", "ghost-cages", "ghost-trace", FAILED_OSA]


def _steps(trace) -> list[dict]:
    dumped = [s.model_dump(by_alias=True) for s in trace]
    return [{k: d[k] for k in STEP_FIELDS} for d in dumped]


def build() -> dict:
    by_id = {r.id: r for r in ANATOMY.regions}
    arithmetic = ARITHMETIC.model_dump(by_alias=True)
    return {
        "regions": {
            i: {"x": by_id[i].x, "y": by_id[i].y, "w": by_id[i].w, "h": by_id[i].h}
            for i in REGIONS
        },
        "arithmetic": {
            k: arithmetic[k]
            for k in ("ports", "elsModules", "portsPerEls",
                      "portsPerSubAssembly", "portsPerModule",
                      "electricalLossDb", "cfElectricalLossDb")
        },
        "failedEls": FAILED_ELS,
        "failedOsa": FAILED_OSA,
        "slotEmptyLimitMinutes": SLOT_EMPTY_LIMIT_MINUTES,
        "healthy": _steps(simulate()),
        "laserSourceFails": _steps(simulate_laser_source_fails()),
    }


def _text(data: dict) -> str:
    return json.dumps(data, sort_keys=True, separators=(",", ":")) + "\n"


def test_the_saved_trace_is_what_the_engine_emits():
    data = build()
    if os.environ.get("REGEN_FIXTURES"):
        FIXTURE.parent.mkdir(parents=True, exist_ok=True)
        FIXTURE.write_text(_text(data), encoding="utf-8")
    assert FIXTURE.read_text(encoding="utf-8") == _text(data), (
        "frontend/test/fixtures/marks.json is stale; see this file's docstring"
    )
    assert FIXTURE.stat().st_size < 100_000


def test_the_frontends_empty_slot_limit_is_the_manuals():
    """portTicks.ts drains the failed slot's ring over the same 30 minutes
    the scenario enforces; the constant is not served, so it is pinned here."""
    source = (FRONTEND / "src" / "portTicks.ts").read_text(encoding="utf-8")
    found = re.search(r"export const SLOT_EMPTY_LIMIT_MINUTES = (\d+);", source)
    assert found and int(found.group(1)) == SLOT_EMPTY_LIMIT_MINUTES == 30


# --- the resiliency model's frontend copy (DCI-130) -----------------------------

AVAILABILITY_FIXTURE = FRONTEND / "test" / "fixtures" / "availability.json"

# Rates the saved cases walk: the defaults, the spec's figures, both ends of
# every slider, and one case with nothing at a default.
_D = av.DEFAULT_RATES
AVAILABILITY_CASES = [
    _D,
    _D.with_(module_fit=1_000),
    _D.with_(module_fit=2_000, engine_fit=1.2),
    _D.with_(engine_fit=5),
    _D.with_(engine_fit=10, osa_dark_hours=24),
    _D.with_(engine_fit=40, osa_dark_hours=168, wait_hours=24),
    _D.with_(module_fit=0, wait_hours=0),
    _D.with_(osa_dark_hours=0, switch_out_hours=0, engine_fit=3),
    av.Rates(laser_fit=7, els_fit=311, module_fit=1_234, engine_fit=17.5,
             wait_hours=1.5, swap_hours=1.75, osa_dark_hours=100,
             switch_out_hours=9),
]


def build_availability() -> dict:
    cases = []
    for r in AVAILABILITY_CASES:
        t = av.terms(r)
        cases.append({
            "rates": dict(r.__dict__),
            "result": {
                "pluggableLasers": t["pluggable_lasers"],
                "pluggableElectronics": t["pluggable_electronics"],
                "cpoLasers": t["cpo_lasers"],
                "cpoEls": t["cpo_els"],
                "cpoEngines": t["cpo_engines"],
                "pluggable": av.expected_port_hours(PLUGGABLE_PATH, r),
                "cpoFaceplate": av.faceplate_port_hours(r),
                "cpo": av.expected_port_hours(CPO_PATH, r),
                "ratio": av.ratio(r),
                "ceilingRatio": av.ceiling_ratio(r),
                "portHoursPerEngineFit": av.port_hours_per_engine_fit(r),
                "engineFitForParity": av.engine_fit_for(1, r),
                "engineFitForTenX": av.engine_fit_for(10, r),
                "incidentRatio": av.incident_ratio(r),
            },
        })
    return {
        "counts": ResiliencyCounts(**av.counts()).model_dump(by_alias=True),
        "units": {"hoursPerYear": HOURS_PER_YEAR, "fitHours": FIT_HOURS},
        "cases": cases,
    }


def test_the_frontends_model_cases_are_what_the_backend_computes():
    """frontend/src/availability.ts is the same closed forms in TypeScript;
    frontend/test/availability.test.ts holds it to these saved answers, and
    this test holds the saved answers to availability.py."""
    data = build_availability()
    if os.environ.get("REGEN_FIXTURES"):
        AVAILABILITY_FIXTURE.write_text(_text(data), encoding="utf-8")
    assert AVAILABILITY_FIXTURE.read_text(encoding="utf-8") == _text(data), (
        "frontend/test/fixtures/availability.json is stale; see this file's docstring"
    )
    assert AVAILABILITY_FIXTURE.stat().st_size < 100_000


def test_the_frontend_types_no_part_count():
    """The page's model takes its counts from the endpoint: its source
    carries no 72, 144, 18 or 576 of its own."""
    source = (FRONTEND / "src" / "availability.ts").read_text(encoding="utf-8")
    code = "\n".join(
        line.split("//")[0] for line in source.splitlines()
    )
    assert not re.search(r"\b(72|144|18|576|8760)\b", code)
