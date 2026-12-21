"""FastAPI app: serves the CloudIQ / Dell AIOps platform architecture, the
telemetry-to-insight pipeline trace, the capability catalog, use cases,
and the narrated tour.
All content is static data + a pure engine — no state."""

from __future__ import annotations

from fastapi import HTTPException, Query

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from . import alarms as al
from .alarms_view import alarm_response
from .anatomy import ANATOMY
from .capacity_view import capacity_response
from .catalog import CATALOG
from .engine import simulate
from .leveling import leveled, leveled_all
from .models import (
    AlarmRequest,
    AlarmResponse,
    CapacityRequest,
    CapacityResponse,
    CapacitySeriesId,
    CatalogCategory,
    PipelineResponse,
    PlatformMap,
    ScenarioInfo,
    UseCase,
)
from .scenarios import HEALTHY, POINTS_PER_INTERVAL, SCENARIOS, simulate_scenario
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="CloudIQ Inside",
    frontend_port=5180,
)


@app.get("/api/anatomy", response_model=PlatformMap)
def get_anatomy(level: int = Level) -> PlatformMap:
    return leveled(ANATOMY, level)


@app.get("/api/pipeline", response_model=PipelineResponse)
def get_pipeline(
    level: int = Level,
    scenario: str = Query(HEALTHY, description="A scenario id from /api/scenarios"),
) -> PipelineResponse:
    """The trace. Without ``?scenario=`` this is the healthy pipeline, exactly
    as before; a failure scenario id returns that scenario's trace instead."""
    if scenario == HEALTHY:
        return leveled(
            PipelineResponse(viz=VIZ, trace=simulate(), points_per_interval=POINTS_PER_INTERVAL),
            level,
        )
    try:
        trace = simulate_scenario(scenario)
    except KeyError:
        raise HTTPException(404, f"unknown scenario {scenario!r}") from None
    return leveled(
        PipelineResponse(
            viz=VIZ, trace=trace, scenario=scenario,
            points_per_interval=POINTS_PER_INTERVAL,
        ),
        level,
    )


@app.get("/api/scenarios", response_model=list[ScenarioInfo])
def get_scenarios(level: int = Level) -> list[ScenarioInfo]:
    """The selectable traces: the healthy pipeline and the failure scenarios,
    each failure carrying the sources its behaviour is anchored to."""
    return leveled_all(SCENARIOS, level)


@app.get("/api/capacity", response_model=CapacityResponse)
def get_capacity(
    level: int = Level,
    series: CapacitySeriesId = Query("capacity-forecast", description="Which drawn array"),
) -> CapacityResponse:
    """The capacity forecast at the default lead time and risk (DCI-183)."""
    return leveled(capacity_response(series), level)


@app.post("/api/capacity/forecast", response_model=CapacityResponse)
def post_capacity(request: CapacityRequest, level: int = Level) -> CapacityResponse:
    """The same forecast at the reader's lead time and risk."""
    return leveled(
        capacity_response(request.series, request.lead_days, round(request.alpha, 3)), level
    )


@app.get("/api/alarms", response_model=AlarmResponse)
def get_alarms(
    level: int = Level,
    systems: int = Query(al.SYSTEMS, ge=1, le=10_000),
    metrics: int = Query(al.METRICS, ge=1, le=200),
    sigma: float = Query(al.SIGMA_K, ge=1.5, le=6.0, description="Band half width"),
    persist: int = Query(al.PERSIST, ge=1, le=12, description="Samples in a row"),
    rho: float = Query(al.RHO, ge=0.0, le=0.95, description="Sample-to-sample correlation"),
    cycle: float = Query(al.CYCLE, ge=0.0, le=6.0, description="Daily swing, noise sigmas"),
    shift: float = Query(al.SHIFT, ge=0.5, le=6.0),
    spike: float = Query(al.SPIKE, ge=1.0, le=10.0),
) -> AlarmResponse:
    """What a plain threshold would flag over a fleet (TI-049)."""
    request = AlarmRequest(
        systems=systems, metrics=metrics, sigma=sigma, persist=persist,
        rho=rho, cycle=cycle, shift=shift, spike=spike,
    )
    return leveled(alarm_response(request), level)


@app.post("/api/alarms/check", response_model=AlarmResponse)
def post_alarms(request: AlarmRequest, level: int = Level) -> AlarmResponse:
    """The same, from a body: the hosted build runs this one in the browser."""
    return leveled(alarm_response(request), level)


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
