"""FastAPI app: serves the XE9712 rack anatomy, power-on trace, catalog,
use cases, and narrated tour. All content is static data + a pure engine — no state."""

from __future__ import annotations

from typing import Optional

from fastapi import HTTPException, Query

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY
from .catalog import CATALOG
from .engine import SCENARIOS, simulate
from .feeds import (
    DEFAULT_SHELVES,
    LOAD_WATTS,
    SHELF_WATTS,
    SUPPLIES_PER_SHELF,
    feeds,
)
from .hold import DEFAULT_JOB_GPUS, DEFAULT_RESTART_MIN, SURVIVOR_GPUS, hold
from .leveling import leveled, leveled_all
from .models import (
    CatalogCategory,
    FeedFailure,
    FeedsResponse,
    HoldResponse,
    PowerOnResponse,
    RackAnatomy,
    ScenarioInfo,
    UseCase,
)
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="PowerEdge XE9712 Inside",
    frontend_port=5181,
)


@app.get("/api/anatomy", response_model=RackAnatomy)
def get_anatomy(level: int = Level) -> RackAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/poweron", response_model=PowerOnResponse)
def get_poweron(level: int = Level, scenario: str = "nominal") -> PowerOnResponse:
    """The power-on trace. ``?scenario=coolant-fault`` serves the failure
    trace; with no parameter this is the nominal bring-up, as before."""
    if scenario not in {s.id for s in SCENARIOS}:
        raise HTTPException(status_code=404, detail=f"unknown scenario {scenario!r}")
    return leveled(
        PowerOnResponse(viz=VIZ, trace=simulate(scenario), scenario=scenario), level
    )


@app.get("/api/scenarios", response_model=list[ScenarioInfo])
def get_scenarios(level: int = Level) -> list[ScenarioInfo]:
    """The selectable traces, with the sources each failure is modelled on."""
    return leveled_all(SCENARIOS, level)


@app.get("/api/feeds", response_model=FeedsResponse)
def get_feeds(
    level: int = Level,
    shelves: int = Query(DEFAULT_SHELVES, ge=1, le=16),
    split_a: int | None = Query(None, ge=0, le=16),
    failure: FeedFailure = "none",
    load_watts: int = Query(LOAD_WATTS, ge=1, le=1_000_000),
    shelf_watts: int = Query(SHELF_WATTS, ge=1_000, le=200_000),
    supplies_per_shelf: int = Query(SUPPLIES_PER_SHELF, ge=1, le=24),
) -> FeedsResponse:
    """Power shelves against a lost supply, shelf or feed (``app/feeds.py``).
    With no parameters: eight shelves, four a feed, at the trace's peak load."""
    if split_a is not None and split_a > shelves:
        raise HTTPException(status_code=422, detail="split_a exceeds shelves")
    return leveled(
        feeds(
            shelves=shelves,
            split_a=split_a,
            failure=failure,
            load_watts=load_watts,
            shelf_watts=shelf_watts,
            supplies_per_shelf=supplies_per_shelf,
        ),
        level,
    )


@app.get("/api/hold", response_model=HoldResponse)
def get_hold(
    level: int = Level,
    restart_min: int = Query(DEFAULT_RESTART_MIN, ge=0, le=1_440),
    job_gpus: int = Query(DEFAULT_JOB_GPUS, ge=1, le=SURVIVOR_GPUS),
    whole_domain: bool = False,
    # Optional[int], not "int | None": twinkit's static dispatcher only
    # coerces the former.
    wait_min: Optional[int] = Query(None, ge=1, le=100_000),
) -> HoldResponse:
    """Hold the rack or run the survivors (``app/hold.py``): idle GPU-hours
    under each choice while the coolant-fault scenario's tray is repaired.
    With no parameters: a 64-GPU job, a 15-minute move back, and the wait the
    scenario's trace adds. Estimates; the trace is not changed."""
    return leveled(
        hold(
            restart_min=restart_min,
            job_gpus=job_gpus,
            whole_domain=whole_domain,
            wait_min=wait_min,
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
