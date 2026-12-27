"""FastAPI app: serves the MIG GPU map, slice trace, catalog,
use cases, and narrated tour. All content is static data + a pure engine — no state."""

from __future__ import annotations

from fastapi import HTTPException

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, SLICE_INTRO, SLICE_INTRO_TITLE
from .catalog import CATALOG
from .engine import simulate
from .leveling import leveled, leveled_all
from .models import (
    CatalogCategory,
    GpuAnatomy,
    PowerResponse,
    ScenarioInfo,
    SliceResponse,
    UseCase,
)
from .scenarios import (
    DEFAULT_SCENARIO_ID,
    POWER_SCENARIO_ID,
    SCENARIO_ID,
    SCENARIOS,
    simulate_shared_power_cap,
    simulate_uncontained_error,
)
from .tour import TOUR_RESPONSE
from .viz import POWER_VIZ, VIZ
from .usecases import USE_CASES

app = make_app(
    title="NVIDIA Multi-Instance GPU Inside",
    frontend_port=5282,
)


@app.get("/api/anatomy", response_model=GpuAnatomy)
def get_anatomy(level: int = Level) -> GpuAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/slice", response_model=SliceResponse | PowerResponse)
def get_slice(
    level: int = Level, scenario: str = DEFAULT_SCENARIO_ID
) -> SliceResponse | PowerResponse:
    """The trace. With no ``scenario`` this is the GPU's story exactly as
    before; ``?scenario=uncontained-memory-error`` serves the failure trace,
    derived by the same code, as does ``?scenario=shared-power-cap``, whose
    steps also carry the clock factor."""
    if scenario == POWER_SCENARIO_ID:
        return leveled(
            PowerResponse(
                trace=simulate_shared_power_cap(),
                viz=POWER_VIZ,
                intro_title=SLICE_INTRO_TITLE,
                intro=SLICE_INTRO,
            ),
            level,
        )
    if scenario == DEFAULT_SCENARIO_ID:
        trace = simulate()
    elif scenario == SCENARIO_ID:
        trace = simulate_uncontained_error()
    else:
        raise HTTPException(
            status_code=404,
            detail=f"unknown scenario {scenario!r}; see /api/scenarios",
        )
    return leveled(
        SliceResponse(
            trace=trace,
            viz=VIZ,
            intro_title=SLICE_INTRO_TITLE,
            intro=SLICE_INTRO,
        ),
        level,
    )


@app.get("/api/scenarios", response_model=list[ScenarioInfo])
def get_scenarios(level: int = Level) -> list[ScenarioInfo]:
    """The traces this twin can play: the happy path and its two failures."""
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


# --- A reader's own partition, and the graded labs (docs/LAB_PATTERN.md) -----
# ``GET /api/slice`` above is unchanged. ``POST /api/slice`` runs the same
# allocation rules on the partition and demand in the body. app/labs.py is
# pure; this is its HTTP edge, and the only place lab prose is resolved to a
# reading level. Reference solutions are never served.
from twinkit.labs import Lab, LabResult  # noqa: E402
from twinkit.viz import Viz  # noqa: E402

from .engine import (  # noqa: E402
    scenario_anatomy,
    scenario_summary,
    simulate_scenario,
)
from .labs import LABS, LABS_BY_ID, grade_scenario  # noqa: E402
from .models import Explain, RunResponse, Scenario  # noqa: E402
from .presets import EXPLAINS  # noqa: E402
from .viz import HERO_COUNTERS  # noqa: E402

# The same hero counter as the default trace. No timeline note: which step
# is longest depends on what the reader configured.
RUN_VIZ = Viz(hero_counters=HERO_COUNTERS)


def run_response(scenario: Scenario) -> RunResponse:
    return RunResponse(
        trace=simulate_scenario(scenario),
        viz=RUN_VIZ,
        intro_title=SLICE_INTRO_TITLE,
        intro=SLICE_INTRO,
        inputs=scenario,
        summary=scenario_summary(scenario),
        anatomy=scenario_anatomy(scenario),
    )


@app.post("/api/slice", response_model=RunResponse)
def post_slice(scenario: Scenario, level: int = Level) -> RunResponse:
    """The reader's partition through the engine's allocation rules."""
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
    """Run the reader's partition through the engine and grade the trace."""
    if lab_id not in LABS_BY_ID:
        raise HTTPException(status_code=404, detail=f"unknown lab {lab_id!r}")
    return leveled(grade_scenario(lab_id, scenario), level)


# --- The placement planner (app/planner.py) ----------------------------------
# ``GET /api/plan`` is what the "Try a layout" panel shows before anything is
# asked: the profile table, the worked examples already computed, the scope
# notes. ``POST /api/plan`` runs a reader's own request list. Both are thin:
# the rules are in app/planner.py and the payloads in app/plan_view.py, both
# pure. Nothing here touches the trace.
from .anatomy import PROFILES  # noqa: E402
from .models import PlanOptions, PlanRequest, PlanResponse  # noqa: E402
from .plan_view import PLAN_OPTIONS, plan_response  # noqa: E402


@app.get("/api/plan", response_model=PlanOptions)
def get_plan(level: int = Level) -> PlanOptions:
    """The planner's profile table, worked examples and scope notes."""
    return leveled(PLAN_OPTIONS, level)


@app.post("/api/plan", response_model=PlanResponse)
def post_plan(body: PlanRequest, level: int = Level) -> PlanResponse:
    """First-fit and the exact search on the reader's request list."""
    unknown = sorted({p for p in body.requests if p not in PROFILES})
    if unknown:
        raise HTTPException(
            status_code=422,
            detail=f"unknown profile {unknown[0]!r}; see GET /api/plan",
        )
    return leveled(plan_response(body.requests), level)


# --- Repartition or wait (app/repartition.py, DCI-134) -----------------------
# The layouts that would shorten instance 2's queue on the saturate step,
# what draining the tenants they touch costs, and the answer at every drain
# time the panel's slider offers. Built once at import from the engine's own
# trace (app/repartition_view.py); nothing here touches the trace.
from .models import RepartitionResponse  # noqa: E402
from .repartition_view import REPARTITION_RESPONSE  # noqa: E402


@app.get("/api/repartition", response_model=RepartitionResponse)
def get_repartition(level: int = Level) -> RepartitionResponse:
    """The option table, the notes beside it and the advice per drain time."""
    return leveled(REPARTITION_RESPONSE, level)
