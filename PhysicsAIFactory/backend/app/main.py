"""FastAPI app: serves the factory map, constants, presets, guided
scenarios, explain entries, and the simulator itself. The engine is pure;
this file is the only impure edge. ``POST /api/simulate`` takes a Scenario
and returns the deterministic trace; ``GET /api/simulate`` runs the
default scenario so the CustomerSetup liveness enrichment — which expects
a GET — has something to read."""

from __future__ import annotations

from twinkit.api import Level, make_app

from .anatomy import ANATOMY
from .constants import CONSTANTS
from .engine import simulate, soft_error_report
from .leveling import leveled, leveled_all
from .models import (
    Explain,
    FactoryMap,
    FactoryPreset,
    GuidedScenario,
    JobPreset,
    Scenario,
    SimResponse,
)
from .presets import EXPLAINS, FACTORY_PRESETS, GUIDED_SCENARIOS, JOB_PRESETS
from .spares import spares_report
from .validation import validate

app = make_app(
    title="Dell AI Factory — capstone simulator",
    frontend_port=5219,
)


@app.get("/api/anatomy", response_model=FactoryMap)
def get_anatomy(level: int = Level) -> FactoryMap:
    return leveled(ANATOMY, level)


@app.get("/api/constants")
def get_constants() -> dict[str, object]:
    """The whole constants table, sources and all — so the UI can badge
    estimate-derived readouts and there is no second copy of any value."""
    return {
        "constants": {
            k: v.model_dump(by_alias=True) for k, v in CONSTANTS.items()
        },
    }


@app.get("/api/presets/configs", response_model=list[FactoryPreset])
def get_factory_presets() -> list[FactoryPreset]:
    return FACTORY_PRESETS


@app.get("/api/presets/jobs", response_model=list[JobPreset])
def get_job_presets() -> list[JobPreset]:
    return JOB_PRESETS


@app.get("/api/scenarios", response_model=list[GuidedScenario])
def get_scenarios(level: int = Level) -> list[GuidedScenario]:
    return leveled_all(GUIDED_SCENARIOS, level)


@app.get("/api/explain", response_model=list[Explain])
def get_explain(level: int = Level) -> list[Explain]:
    return leveled_all(EXPLAINS, level)


def _run(scenario: Scenario, level: int = 3) -> SimResponse:
    trace, log, summary = simulate(scenario)
    return SimResponse(
        validations=validate(scenario),
        trace=trace,
        log=log,
        summary=summary,
        soft_errors=soft_error_report(scenario),
        spares=_leveled_spares(scenario, level),
        curtailment=_leveled_curtailment(scenario, level),
    )


def _leveled_curtailment(scenario: Scenario, level: int):
    from .curtail import report as curtail_report

    report = curtail_report(scenario)
    return None if report is None else leveled(report, level)


def _leveled_spares(scenario: Scenario, level: int):
    report = spares_report(scenario)
    return None if report is None else leveled(report, level)


@app.post("/api/simulate", response_model=SimResponse)
def post_simulate(scenario: Scenario, level: int = Level) -> SimResponse:
    return _run(scenario, level)


@app.get("/api/simulate", response_model=SimResponse)
def get_simulate() -> SimResponse:
    """The default scenario (the balanced AI factory, frontier-LLM job)."""
    from .presets import FACTORY, FRONTIER_LLM

    return _run(Scenario(config=FACTORY, job=FRONTIER_LLM, duration_h=480))


# Graded labs (docs/LAB_PATTERN.md). app/labs.py is pure; this is its HTTP edge.
from fastapi import HTTPException  # noqa: E402

from twinkit.labs import Lab, LabResult  # noqa: E402

from .labs import LABS, LABS_BY_ID, grade_scenario  # noqa: E402


@app.get("/api/labs", response_model=list[Lab])
def get_labs(level: int = Level) -> list[Lab]:
    """The graded labs: goal, criteria, hints and start scenario. Reference
    solutions and gaming attempts stay server-side."""
    return leveled_all(LABS, level)


@app.post("/api/labs/{lab_id}/grade", response_model=LabResult)
def post_lab_grade(lab_id: str, scenario: Scenario, level: int = Level) -> LabResult:
    if lab_id not in LABS_BY_ID:
        raise HTTPException(status_code=404, detail=f"unknown lab {lab_id!r}")
    return leveled(grade_scenario(lab_id, scenario), level)


# The balancer (DCI-009). app/balance.py is pure and searches by calling the
# engine; app/balance_copy.py writes its sentences at the reader's level.
from .balance import balance  # noqa: E402
from .balance_copy import narrate  # noqa: E402
from .models import BalanceRequest, BalanceResult  # noqa: E402


@app.post("/api/balance", response_model=BalanceResult)
def post_balance(request: BalanceRequest, level: int = Level) -> BalanceResult:
    """Search storage, oversubscription, rack count and checkpoint interval
    for the cheapest token inside the power budget, and say why each step
    was taken. Sized for nominal conditions: the request carries no events."""
    return narrate(
        balance(request.config, request.job, request.objective,
                request.budget, request.duration_h),
        level,
    )
