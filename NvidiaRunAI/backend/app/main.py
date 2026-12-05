"""FastAPI app: serves the NVIDIA Run:ai map, scheduling trace, catalog, use
cases, and narrated tour. All content is static data + a pure engine — no state."""

from __future__ import annotations

from fastapi import HTTPException

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, SCHEDULE_INTRO, SCHEDULE_INTRO_TITLE
from .catalog import CATALOG
from .engine import POOL_INFO, simulate
from .leveling import leveled, leveled_all
from .models import (
    CatalogCategory,
    FailureScheduleResponse,
    PoolAnatomy,
    ScenarioInfo,
    ScheduleResponse,
    UseCase,
)
from .scenarios import (
    DEFAULT_SCENARIO_ID,
    SCENARIO_ID,
    SCENARIO_POOL,
    SCENARIOS,
    simulate_non_preemptible,
)
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="NVIDIA Run:ai Scheduling",
    frontend_port=5285,
)


@app.get("/api/anatomy", response_model=PoolAnatomy)
def get_anatomy(level: int = Level) -> PoolAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/schedule", response_model=ScheduleResponse | FailureScheduleResponse)
def get_schedule(
    level: int = Level, scenario: str = DEFAULT_SCENARIO_ID
) -> ScheduleResponse | FailureScheduleResponse:
    """The trace. With no ``scenario`` this is the day exactly as before;
    ``?scenario=non-preemptible-over-quota`` serves the failure trace, run by
    the same scheduler, whose states may carry a non-zero hero counter."""
    if scenario == SCENARIO_ID:
        return leveled(
            FailureScheduleResponse(
                trace=simulate_non_preemptible(),
                viz=VIZ,
                pool=SCENARIO_POOL,
                intro_title=SCHEDULE_INTRO_TITLE,
                intro=SCHEDULE_INTRO,
            ),
            level,
        )
    if scenario != DEFAULT_SCENARIO_ID:
        raise HTTPException(
            status_code=404,
            detail=f"unknown scenario {scenario!r}; see /api/scenarios",
        )
    return leveled(
        ScheduleResponse(
            trace=simulate(),
            viz=VIZ,
            pool=POOL_INFO,
            intro_title=SCHEDULE_INTRO_TITLE,
            intro=SCHEDULE_INTRO,
        ),
        level,
    )


@app.get("/api/scenarios", response_model=list[ScenarioInfo])
def get_scenarios(level: int = Level) -> list[ScenarioInfo]:
    """The traces this twin can play: the happy path and its failure."""
    return leveled_all(SCENARIOS, level)


@app.get("/api/catalog", response_model=list[CatalogCategory])
def get_catalog(level: int = Level) -> list[CatalogCategory]:
    return leveled_all(CATALOG, level)


@app.get("/api/usecases", response_model=list[UseCase])
def get_usecases(level: int = Level) -> list[UseCase]:
    return leveled_all(USE_CASES, level)


@app.get("/api/tour", response_model=TourResponse)
def get_tour(level: int = Level) -> TourResponse:
    """The narrated tour: steps, the region-to-layer map, and the map bounds.

    Pure data built once at import (``app/tour.py``); the frontend player owns
    the clock."""
    return leveled(TOUR_RESPONSE, level)


# --- A reader's own scenario, and the graded labs (docs/LAB_PATTERN.md) ------
# ``GET /api/schedule`` above is unchanged. ``POST /api/schedule`` runs the
# same scheduler on the policy, quotas, checkpoint interval and workloads in
# the body. app/labs.py is pure; this is its HTTP edge, and the only place
# lab prose is resolved to a reading level. Reference solutions are never
# served.
from twinkit.labs import Lab, LabResult  # noqa: E402

from .engine import scenario_pool, scenario_summary, simulate_scenario  # noqa: E402
from .labs import LABS, LABS_BY_ID, grade_scenario  # noqa: E402
from .models import Explain, RunResponse, Scenario  # noqa: E402
from .presets import EXPLAINS  # noqa: E402


def run_response(scenario: Scenario) -> RunResponse:
    return RunResponse(
        trace=simulate_scenario(scenario),
        viz=VIZ,
        pool=scenario_pool(scenario),
        intro_title=SCHEDULE_INTRO_TITLE,
        intro=SCHEDULE_INTRO,
        inputs=scenario,
        summary=scenario_summary(scenario),
    )


@app.post("/api/schedule", response_model=RunResponse)
def post_schedule(scenario: Scenario, level: int = Level) -> RunResponse:
    """The reader's scenario through the engine's scheduler."""
    return leveled(run_response(scenario), level)


@app.get("/api/explain", response_model=list[Explain])
def get_explain(level: int = Level) -> list[Explain]:
    """The equations the labs test."""
    return leveled_all(EXPLAINS, level)


@app.get("/api/labs", response_model=list[Lab])
def get_labs(level: int = Level) -> list[Lab]:
    """The graded labs: goal, criteria, hints and start scenario."""
    return leveled_all(LABS, level)


@app.post("/api/labs/{lab_id}/grade", response_model=LabResult)
def post_lab_grade(lab_id: str, scenario: Scenario, level: int = Level) -> LabResult:
    """Run the reader's scenario through the engine and grade the trace."""
    if lab_id not in LABS_BY_ID:
        raise HTTPException(status_code=404, detail=f"unknown lab {lab_id!r}")
    return leveled(grade_scenario(lab_id, scenario), level)
