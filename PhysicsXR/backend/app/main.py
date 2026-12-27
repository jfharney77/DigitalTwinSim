"""FastAPI app: serves the chassis map, constants, presets, guided
scenarios, explain entries, and the simulator itself. The engine is pure;
this file is the only impure edge. ``POST /api/simulate`` takes a Scenario
and returns the deterministic trace; ``GET /api/simulate`` runs the
default scenario so a liveness check that expects a GET has something to
read."""

from __future__ import annotations

from fastapi import HTTPException

from twinkit.api import Level, make_app
from twinkit.labs import Lab, LabResult

from .anatomy import ANATOMY, anatomy_for
from .constants import CONSTANTS, PSU_CURVE_SOURCE, PSU_EFFICIENCY_CURVE
from .engine import simulate
from .labs import LABS, LABS_BY_ID, grade_scenario
from .lesson import annotate
from .leveling import leveled, leveled_all
from .models import (
    ChassisMap,
    ConfigPreset,
    Explain,
    GuidedScenario,
    Scenario,
    SimResponse,
    WorkloadPreset,
)
from . import siteair
from .presets import CONFIG_PRESETS, EXPLAINS, GUIDED_SCENARIOS, WORKLOAD_PRESETS
from .spares import SparesPlan, SparesRequest, plan as spares_plan
from .validation import validate

app = make_app(
    title="PowerEdge XR Rugged-Edge Physics Simulator",
    frontend_port=5213,
)


@app.get("/api/anatomy", response_model=ChassisMap)
def get_anatomy(level: int = Level, platform: str = "") -> ChassisMap:
    """The chassis map. ``platform=xr7620`` selects that server's map; any
    other value, or none, is the sled the other two platforms share."""
    return leveled(anatomy_for(platform), level)


@app.get("/api/constants")
def get_constants() -> dict[str, object]:
    """The whole constants table, sources and all — so the UI can badge
    estimate-derived readouts and there is no second copy of any value."""
    return {
        "constants": {
            k: v.model_dump(by_alias=True) for k, v in CONSTANTS.items()
        },
        "psuEfficiencyCurve": PSU_EFFICIENCY_CURVE,
        "psuCurveSource": PSU_CURVE_SOURCE,
    }


@app.get("/api/presets/configs", response_model=list[ConfigPreset])
def get_config_presets() -> list[ConfigPreset]:
    return CONFIG_PRESETS


@app.get("/api/presets/workloads", response_model=list[WorkloadPreset])
def get_workload_presets() -> list[WorkloadPreset]:
    return WORKLOAD_PRESETS


@app.get("/api/scenarios", response_model=list[GuidedScenario])
def get_scenarios(level: int = Level) -> list[GuidedScenario]:
    return leveled_all(GUIDED_SCENARIOS, level)


@app.get("/api/explain", response_model=list[Explain])
def get_explain(level: int = Level) -> list[Explain]:
    return leveled_all(EXPLAINS, level)


def _run(scenario: Scenario) -> SimResponse:
    trace, log, summary = simulate(scenario)
    log, summary = annotate(scenario, log, summary, trace)
    # Site air (DCI-288): nothing is added without a humidity.
    trace, summary = siteair.annotate(scenario, trace, summary)
    return SimResponse(
        validations=validate(scenario),
        trace=trace,
        log=log,
        summary=summary,
    )


@app.post("/api/simulate", response_model=SimResponse)
def post_simulate(scenario: Scenario) -> SimResponse:
    return _run(scenario)


@app.get("/api/simulate", response_model=SimResponse)
def get_simulate() -> SimResponse:
    """The default scenario (cell-site build, RAN workload) — a zero-click
    first paint."""
    from .presets import CELL_SITE, RAN

    return _run(Scenario(config=CELL_SITE, workload=RAN))


# --- Spares kit (DCI-074) -----------------------------------------------------
# A separate route, not a Summary field: the planner reads the engine's
# answers and never alters them, so /api/simulate stays byte-identical.

@app.post("/api/spares", response_model=SparesPlan)
def post_spares(request: SparesRequest) -> SparesPlan:
    return spares_plan(request.scenario, request.site, request.costs)


@app.get("/api/spares", response_model=SparesPlan)
def get_spares() -> SparesPlan:
    """The default build at the default site: six servers, a visit every
    90 days."""
    from .presets import CELL_SITE, RAN

    return spares_plan(Scenario(config=CELL_SITE, workload=RAN))


# --- Graded labs (docs/LAB_PATTERN.md) --------------------------------------
# LABS only: the reference solutions and gaming attempts in labs.py never
# leave the server. Reading-level resolution happens here, as everywhere.

@app.get("/api/labs", response_model=list[Lab])
def get_labs(level: int = Level) -> list[Lab]:
    return leveled_all(LABS, level)


@app.post("/api/labs/{lab_id}/grade", response_model=LabResult)
def post_lab_grade(lab_id: str, scenario: Scenario, level: int = Level) -> LabResult:
    if lab_id not in LABS_BY_ID:
        raise HTTPException(status_code=404, detail=f"unknown lab: {lab_id}")
    return leveled(grade_scenario(lab_id, scenario), level)
