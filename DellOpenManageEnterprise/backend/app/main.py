"""FastAPI app: serves the OpenManage Enterprise map, baseline trace, catalog, use
cases, and narrated tour. All content is static data + a pure engine — no state."""

from __future__ import annotations

from fastapi import HTTPException, Query

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from . import canary, staleness
from .anatomy import ANATOMY, BASELINE_INTRO, BASELINE_INTRO_TITLE
from .catalog import CATALOG
from .engine import BASELINE_INFO, simulate
from .leveling import leveled, leveled_all
from .models import (
    BaselineResponse,
    Canary,
    CanaryRequest,
    CatalogCategory,
    ConsoleAnatomy,
    Plan,
    PlanRequest,
    Staleness,
    StalenessRequest,
    UseCase,
)
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ
from .windows import GroupLoad, plan_for

app = make_app(
    title="OpenManage Enterprise Baseline",
    frontend_port=5245,
)


@app.get("/api/anatomy", response_model=ConsoleAnatomy)
def get_anatomy(level: int = Level) -> ConsoleAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/baseline", response_model=BaselineResponse)
def get_baseline(level: int = Level) -> BaselineResponse:
    return leveled(
        BaselineResponse(
            trace=simulate(),
            viz=VIZ,
            baseline=BASELINE_INFO,
            intro_title=BASELINE_INTRO_TITLE,
            intro=BASELINE_INTRO,
        ),
        level,
    )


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


@app.post("/api/plan", response_model=Plan)
def post_plan(req: PlanRequest) -> Plan:
    """The maintenance-window planner (DCI-150). Additive: the trace is
    untouched. Reads the engine's own fleet and reboot constants."""
    return plan_for(
        req.fleet,
        [GroupLoad(g.group, g.utilization) for g in req.loads],
        req.window_minutes,
        req.ceiling,
        req.max_down,
    )


@app.get("/api/staleness", response_model=Staleness)
def get_staleness(
    level: int = Level,
    n: int = Query(staleness.SERVERS, ge=1, le=8000),
    daysBetweenChanges: float = Query(staleness.DAYS_BETWEEN_CHANGES, ge=1, le=3650),
    c: float = Query(staleness.INVENTORY_MINUTES, ge=0.1, le=120),
    w: float = Query(staleness.WEIGHT, ge=0.001, le=10),
    hours: float = Query(staleness.INTERVAL_HOURS, ge=1, le=720),
) -> Staleness:
    """How stale the compliance view is between inventories (DCI-214).
    Additive: the trace is untouched."""
    return leveled(
        staleness.build(
            n=n, days_between_changes=daysBetweenChanges, c_minutes=c, w=w, hours=hours
        ),
        level,
    )


@app.post("/api/staleness", response_model=Staleness)
def post_staleness(req: StalenessRequest) -> Staleness:
    """The same model for the panel's controls. A POST so the hosted build can
    answer any position with this code."""
    return leveled(
        staleness.build(
            n=req.n,
            days_between_changes=req.days_between_changes,
            c_minutes=req.c,
            w=req.w,
            hours=req.hours,
        ),
        req.level,
    )


def _canary(req: CanaryRequest) -> Canary:
    try:
        result = canary.build(
            fleet=req.fleet,
            affected=req.affected,
            size=req.size,
            soak_days=req.soak_days,
            mean_days_to_show=req.mean_days_to_show,
            variants=req.variants,
            draw=req.draw,
        )
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e
    return leveled(result, req.level)


@app.get("/api/canary", response_model=Canary)
def get_canary(
    level: int = Level,
    fleet: int = Query(canary.FLEET, ge=2, le=400),
    affected: int = Query(canary.AFFECTED, ge=1, le=400),
    size: int = Query(canary.SIZE, ge=1, le=400),
    soakDays: float = Query(canary.SOAK_DAYS, ge=0, le=90),
    meanDaysToShow: float = Query(canary.MEAN_DAYS_TO_SHOW, ge=0, le=365),
    variants: int = Query(canary.VARIANTS, ge=2, le=8),
    draw: int = Query(canary.DRAW, ge=1, le=1000),
) -> Canary:
    """What a canary group can catch (TI-051). Additive: the trace is
    untouched."""
    return _canary(
        CanaryRequest(
            fleet=fleet,
            affected=affected,
            size=size,
            soak_days=soakDays,
            mean_days_to_show=meanDaysToShow,
            variants=variants,
            draw=draw,
            level=level,
        )
    )


@app.post("/api/canary", response_model=Canary)
def post_canary(req: CanaryRequest) -> Canary:
    """The same model for the panel's controls. A POST so the hosted build can
    answer any position with this code."""
    return _canary(req)
