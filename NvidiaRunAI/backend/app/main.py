"""FastAPI app: serves the NVIDIA Run:ai map, scheduling trace, catalog, use
cases, and narrated tour. All content is static data + a pure engine — no state."""

from __future__ import annotations

from fastapi import HTTPException, Query

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, SCHEDULE_INTRO, SCHEDULE_INTRO_TITLE
from .catalog import CATALOG
from .checkpoint_day import (
    BORROW_MEAN_MAX,
    BORROW_MEAN_MIN,
    DEFAULT_BORROW_MEAN_MINUTES,
    checkpoint_model,
    simulate_checkpointing,
)
from .engine import PLACEMENTS, POOL_INFO, simulate
from .power import POLICIES as POWER_POLICIES
from .power_day import BUDGET_MAX, BUDGET_MIN, DEFAULT_BUDGET_PCT, power_model, power_steps
from .topology_day import SCENARIOS as TOPOLOGY_SCENARIOS
from .topology_day import pool_for as topology_pool
from .topology_day import simulate_topology, topology_model
from .leveling import leveled, leveled_all
from .models import (
    CatalogCategory,
    CheckpointResponse,
    FailureScheduleResponse,
    PoolAnatomy,
    ScenarioInfo,
    ScheduleResponse,
    PowerResponse,
    ThrashInput,
    ThrashResponse,
    TopologyResponse,
    UseCase,
)
from .scenarios import (
    DEFAULT_SCENARIO_ID,
    SCENARIO_ID,
    SCENARIO_POOL,
    SCENARIOS,
    simulate_non_preemptible,
)
from .thrash import thrash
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


@app.get("/api/checkpointing", response_model=CheckpointResponse)
def get_checkpointing(
    level: int = Level,
    borrow_mean: int = Query(
        DEFAULT_BORROW_MEAN_MINUTES,
        ge=BORROW_MEAN_MIN,
        le=BORROW_MEAN_MAX,
        description="Mean minutes a borrower runs before a reclaim (an estimate).",
    ),
) -> CheckpointResponse:
    """The same day with each training workload's checkpoint interval set
    from how often it is interrupted, and a write that takes time (DCI-104).
    ``GET /api/schedule`` is the day with fixed intervals and is unchanged."""
    return leveled(
        CheckpointResponse(
            trace=simulate_checkpointing(borrow_mean),
            viz=VIZ,
            pool=POOL_INFO,
            intro_title=SCHEDULE_INTRO_TITLE,
            intro=SCHEDULE_INTRO,
            checkpointing=checkpoint_model(borrow_mean),
        ),
        level,
    )


@app.get("/api/topology", response_model=TopologyResponse)
def get_topology(
    level: int = Level,
    day: str = Query("day", description="day or the-split-gang"),
    placement: str = Query("node", description="flat (as served) or node (best fit by server)"),
    consolidate: str = Query("on", description="on or off; node placement only"),
) -> TopologyResponse:
    """The day placed by server (DCI-103). ``placement=flat`` is the day as
    ``GET /api/schedule`` serves it, with the servers each workload is in;
    ``node`` places by best fit over servers. ``day=the-split-gang`` is a second
    day built to strand an 8-GPU gang. ``GET /api/schedule`` is unchanged."""
    if day not in TOPOLOGY_SCENARIOS:
        raise HTTPException(status_code=404, detail=f"unknown topology day {day!r}")
    if placement not in PLACEMENTS:
        raise HTTPException(status_code=422, detail=f"placement must be one of {PLACEMENTS}")
    if consolidate not in ("on", "off"):
        raise HTTPException(status_code=422, detail="consolidate must be on or off")
    on = consolidate == "on"
    return leveled(
        TopologyResponse(
            trace=simulate_topology(day, placement, on),
            viz=VIZ,
            pool=topology_pool(day),
            intro_title=SCHEDULE_INTRO_TITLE,
            intro=SCHEDULE_INTRO,
            topology=topology_model(day, placement, on),
        ),
        level,
    )


@app.get("/api/power", response_model=PowerResponse)
def get_power(
    budget_pct: int = Query(
        DEFAULT_BUDGET_PCT, ge=BUDGET_MIN, le=BUDGET_MAX,
        description="Facility cap as a percent of the pool's full-clock draw at 11:00.",
    ),
    policy: str = Query("marginal", description="marginal, equal, cap, borrowers or weighted"),
) -> PowerResponse:
    """The day under a power budget (DCI-128): at each step, one clock per
    gang dividing the watts under the chosen policy, with the other policies
    beside it. The day's schedule is unchanged."""
    if policy not in POWER_POLICIES:
        raise HTTPException(status_code=422, detail=f"policy must be one of {POWER_POLICIES}")
    return PowerResponse(
        steps=power_steps(budget_pct, policy), power=power_model(budget_pct, policy)
    )


@app.get("/api/thrash", response_model=ThrashResponse)
def get_thrash(
    level: int = Level,
    period: int = Query(30, ge=10, le=240, description="Minutes between owner jobs."),
    ownerMinutes: int = Query(10, ge=1, le=120),
    checkpoint: int = Query(30, ge=1, le=240),
    restart: int = Query(2, ge=0, le=30),
    minRuntime: int = Query(0, ge=0, le=240),
    grace: int = Query(0, ge=0, le=5, description="Minutes to save on exit; 0 is off."),
) -> ThrashResponse:
    """An owner that keeps coming back (TI-054): the sweep's day when its GPUs
    are taken every ``period`` minutes. ``GET /api/schedule`` is unchanged."""
    if ownerMinutes >= period:
        raise HTTPException(status_code=422, detail="ownerMinutes must be less than period")
    inputs = ThrashInput(
        period=period, owner_minutes=ownerMinutes, checkpoint=checkpoint,
        restart=restart, min_runtime=minRuntime, grace=grace,
    )
    return leveled(thrash(inputs), level)


@app.post("/api/thrash", response_model=ThrashResponse)
def post_thrash(inputs: ThrashInput, level: int = Level) -> ThrashResponse:
    """The same answer from a body, so the hosted build can run any choice in
    the browser."""
    return leveled(thrash(inputs), level)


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
