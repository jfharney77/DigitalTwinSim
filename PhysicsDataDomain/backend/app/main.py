"""FastAPI app: serves the pipeline map, constants, appliance table,
presets, guided scenarios, explain entries, and the simulator itself. The
engine is pure; this file is the only impure edge. ``POST /api/simulate``
takes a Scenario and returns the deterministic trace; ``GET /api/simulate``
runs the default scenario so a zero-click first paint (and any liveness
enrichment) has something to read."""

from __future__ import annotations

from twinkit.api import Level, make_app

from .anatomy import ANATOMY
from .constants import APPLIANCES, CONSTANTS
from .engine import simulate
from .leveling import leveled, leveled_all
from .models import (
    Appliance,
    DatasetPreset,
    Explain,
    GuidedScenario,
    PipelineMap,
    Scenario,
    SimResponse,
)
from .presets import DATASET_PRESETS, EXPLAINS, GUIDED_SCENARIOS
from .validation import validate

app = make_app(
    title="Data Domain Dedupe Physics Simulator",
    frontend_port=5215,
)


@app.get("/api/anatomy", response_model=PipelineMap)
def get_anatomy(level: int = Level) -> PipelineMap:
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


@app.get("/api/appliances", response_model=list[Appliance])
def get_appliances() -> list[Appliance]:
    return list(APPLIANCES.values())


@app.get("/api/presets/datasets", response_model=list[DatasetPreset])
def get_dataset_presets() -> list[DatasetPreset]:
    return DATASET_PRESETS


@app.get("/api/scenarios", response_model=list[GuidedScenario])
def get_scenarios(level: int = Level) -> list[GuidedScenario]:
    return leveled_all(GUIDED_SCENARIOS, level)


@app.get("/api/explain", response_model=list[Explain])
def get_explain(level: int = Level) -> list[Explain]:
    return leveled_all(EXPLAINS, level)


def _run(scenario: Scenario) -> SimResponse:
    trace, log, summary = simulate(scenario)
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
    """The default scenario (thirty fulls on the DD9910) — a zero-click
    first paint that happens to be the product's founding demo."""
    from .presets import THIRTY_FULLS

    return _run(THIRTY_FULLS)


# --- Graded labs (docs/LAB_PATTERN.md) ---------------------------------------
# app/labs.py is pure; this is its HTTP edge, and the only place lab prose is
# resolved to a reading level. Reference solutions never leave the server.
from fastapi import HTTPException  # noqa: E402
from twinkit.labs import Lab, LabResult  # noqa: E402

from .labs import LABS, LABS_BY_ID, grade_scenario  # noqa: E402


@app.get("/api/labs", response_model=list[Lab])
def get_labs(level: int = Level) -> list[Lab]:
    """The graded labs: goal, criteria, hints and start scenario."""
    return leveled_all(LABS, level)


@app.post("/api/labs/{lab_id}/grade", response_model=LabResult)
def post_lab_grade(lab_id: str, scenario: Scenario, level: int = Level) -> LabResult:
    """Run the learner's scenario through the engine and grade the trace."""
    if lab_id not in LABS_BY_ID:
        raise HTTPException(status_code=404, detail=f"unknown lab {lab_id!r}")
    return leveled(grade_scenario(lab_id, scenario), level)


# --- The cleaner's schedule and Retention Lock (DCI-294) -----------------------
# A second trace beside /api/simulate: the same engine with space coming back
# only on a clean day and deletes a lock can refuse. /api/simulate is untouched.
from .cleaning import (  # noqa: E402
    CleanPolicy,
    CleanResponse,
    CleanScenario,
    clean_summary,
    validate_cleaning,
)
from .cleaning_presets import CLEANING_GUIDE, CleaningGuide  # noqa: E402
from .engine import resolve_capacity, simulate_cleaning  # noqa: E402


@app.get("/api/cleaning", response_model=CleaningGuide)
def get_cleaning(level: int = Level) -> CleaningGuide:
    """The two guided cleaning scenarios, the default and weekly policies,
    the sources and the assumptions."""
    return leveled(CLEANING_GUIDE, level)


def run_cleaning(body: CleanScenario) -> CleanResponse:
    policy = body.cleaning
    scenario = Scenario(**body.model_dump(exclude={"cleaning"}))
    trace, log, summary, ledger = simulate_cleaning(scenario, policy)
    # The same estate on the default policy: the line the buckets are read
    # against, and the closed forms' two inputs.
    base_trace, _l, _s, baseline = simulate_cleaning(scenario, CleanPolicy())
    usable, _ceiling, _tier = resolve_capacity(scenario)
    return CleanResponse(
        validations=validate(scenario) + validate_cleaning(scenario, policy),
        trace=trace,
        log=log,
        summary=summary,
        ledger=ledger,
        cleaning=clean_summary(
            trace, ledger, base_trace, baseline, policy,
            scenario.schedule.retention_days, usable,
        ),
    )


@app.post("/api/cleaning/simulate", response_model=CleanResponse)
def post_cleaning_simulate(body: CleanScenario) -> CleanResponse:
    return run_cleaning(body)
