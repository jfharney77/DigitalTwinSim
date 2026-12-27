"""FastAPI app: serves the map, the extend-into-Azure trace, catalog, use
cases, and narrated tour. All content is static data + a pure engine — no
state."""

from __future__ import annotations

from fastapi import HTTPException, Query
from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY
from .catalog import CATALOG
from .engine import ARITHMETIC, simulate
from .failback import (
    DEFAULT_DAYS,
    EGRESS_USD_PER_GB,
    MAX_DAYS,
    SCENARIO_IDS,
    intro,
    scenario_infos,
    simulate_failover,
)
from .leveling import L, leveled, leveled_all
from .models import (
    CatalogCategory,
    ClusterAnatomy,
    ExtendResponse,
    FailoverResponse,
    ScenarioInfo,
    UseCase,
)
from .schedule import (
    BURST_TB,
    BUSINESS_HOURS,
    BUSINESS_SHARE,
    FIXED_MINUTES,
    ChangeProfile,
    ScheduleResponse,
    ScheduleRow,
    row,
    rows,
    schedule,
)
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import FAILOVER_VIZ, VIZ

app = make_app(
    title="Dell PowerScale for Microsoft Azure",
    frontend_port=5236,
)


@app.get("/api/anatomy", response_model=ClusterAnatomy)
def get_anatomy(level: int = Level) -> ClusterAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/extend", response_model=ExtendResponse | FailoverResponse)
def get_extend(
    level: int = Level,
    scenario: str | None = None,
    days: int = Query(DEFAULT_DAYS, ge=1, le=MAX_DAYS),
) -> ExtendResponse | FailoverResponse:
    """The extension trace. ``?scenario=<id>`` (ids from ``/api/scenarios``)
    plays a failover and failback instead, with ``days`` of work in Azure."""
    if scenario is not None:
        if scenario not in SCENARIO_IDS:
            raise HTTPException(404, f"unknown scenario {scenario!r}; see /api/scenarios")
        trace = simulate_failover(scenario, days)
        return leveled(
            FailoverResponse(
                scenario=scenario,
                days=days,
                egress_usd_per_gb=EGRESS_USD_PER_GB,
                intro=intro(scenario),
                trace=trace,
                arithmetic=ARITHMETIC,
                viz=FAILOVER_VIZ,
            ),
            level,
        )
    arithmetic = ARITHMETIC.model_copy(update={"schedule_rows": rows()})
    return leveled(ExtendResponse(viz=VIZ, trace=simulate(), arithmetic=arithmetic), level)


@app.get("/api/scenarios", response_model=list[ScenarioInfo])
def get_scenarios(level: int = Level) -> list[ScenarioInfo]:
    """The two ways of losing the data centre."""
    return leveled_all(scenario_infos(), level)


SCHEDULE_NOTE = L(
    standard=(
        "The copy is current only once the job that started at the end of the "
        "interval has finished, so the most that can be lost is one interval "
        "plus one job's run. The fixed time each job takes, not the link, sets "
        "the shortest schedule. The 5-minute fixed time, the 80% of change in "
        "10 business hours and the burst are estimates; change them to fit a "
        "real site. Dell's guide does not say what a scheduled start does "
        "while the last job is still running; here jobs never overlap."
    ),
    novice=(
        "The copy in Azure is brought up to date by a job that runs on a timer. "
        "Work saved just after one run starts has to wait for the next run to "
        "begin and then to finish. So the most you can lose is the wait between "
        "runs plus the time one run takes. Each run also spends a few minutes "
        "getting ready before it sends anything, which is why it cannot be run "
        "every minute. The 5 minutes of getting ready, and how the day's "
        "changes are spread out, are our estimates and not Dell's figures."
    ),
    expert=(
        "Worst-case loss = T + s + changed(T)/L; keep-up needs T >= s/(1-rho). "
        "s and the change profile are estimates. Overrun behaviour is assumed."
    ),
)


@app.get("/api/schedule", response_model=ScheduleResponse)
def get_schedule(
    level: int = Level,
    fixed_minutes: float = Query(FIXED_MINUTES, ge=0, le=60),
    business_share: float = Query(BUSINESS_SHARE, gt=0, le=1),
    business_hours: float = Query(BUSINESS_HOURS, gt=0, le=24),
    burst_tb: float = Query(BURST_TB, gt=0, le=50),
) -> ScheduleResponse:
    """DCI-189: how current the copy is at each schedule, and after a burst."""
    try:
        answer = schedule(fixed_minutes, business_share, business_hours, burst_tb,
                          note=SCHEDULE_NOTE)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    return leveled(answer, level)


@app.get("/api/schedule/row", response_model=ScheduleRow)
def get_schedule_row(
    interval_minutes: float = Query(..., gt=0, le=10080),
    fixed_minutes: float = Query(FIXED_MINUTES, ge=0, le=60),
) -> ScheduleRow:
    """One interval of the reader's choosing; refused if jobs cannot keep up."""
    try:
        return row(interval_minutes, ChangeProfile(), fixed_min=fixed_minutes)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc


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
