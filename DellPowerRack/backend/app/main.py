"""FastAPI app: serves the PowerRack site anatomy, delivery trace, catalog,
use cases, and narrated tour. All content is static data + a pure engine — no state."""

from __future__ import annotations

from fastapi import HTTPException, Query

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from . import factory
from .anatomy import ANATOMY, DELIVERY_INTRO, DELIVERY_INTRO_TITLE
from .catalog import CATALOG
from .engine import simulate
from .leveling import leveled, leveled_all
from .models import (
    CatalogCategory,
    DeliveryResponse,
    Factory,
    FactoryRequest,
    RackAnatomy,
    ScenarioInfo,
    ScenarioResponse,
    UseCase,
)
from .scenarios import DEFAULT, SCENARIOS, SCENARIO_RESPONSES
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="Dell PowerRack Inside",
    frontend_port=5253,
)


@app.get("/api/anatomy", response_model=RackAnatomy)
def get_anatomy(level: int = Level) -> RackAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/delivery", response_model=DeliveryResponse | ScenarioResponse)
def get_delivery(
    level: int = Level,
    scenario: str = Query(DEFAULT, description="A scenario id from /api/scenarios"),
) -> DeliveryResponse | ScenarioResponse:
    """The delivery; without ``?scenario=`` it is the trace where every rack
    passes its recheck."""
    if scenario != DEFAULT:
        produce = SCENARIO_RESPONSES.get(scenario)
        if produce is None:
            raise HTTPException(
                status_code=404,
                detail=f"unknown scenario {scenario!r}; see /api/scenarios",
            )
        return leveled(produce(), level)
    return leveled(
        DeliveryResponse(
            trace=simulate(),
            viz=VIZ,
            intro_title=DELIVERY_INTRO_TITLE,
            intro=DELIVERY_INTRO,
        ),
        level,
    )


@app.get("/api/scenarios", response_model=list[ScenarioInfo])
def get_scenarios(level: int = Level) -> list[ScenarioInfo]:
    """The selectable traces, the clean delivery first."""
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


@app.get("/api/factory", response_model=Factory)
def get_factory(
    level: int = Level,
    ratePerWeek: float = Query(2.0, ge=0.1, le=4),
    testBays: int = Query(1, ge=1, le=4),
    retestPct: float = Query(10.0, ge=0, le=50),
    arrivals: str = "random",
) -> Factory:
    """Lead time when the factory is busy (DCI-215). Additive: the delivery
    trace and its ledger are untouched."""
    return leveled(
        factory.build(
            rate_per_week=ratePerWeek,
            test_bays=testBays,
            retest_percent=retestPct,
            scheduled=arrivals == "scheduled",
        ),
        level,
    )


@app.post("/api/factory", response_model=Factory)
def post_factory(req: FactoryRequest) -> Factory:
    """The same model for the panel's controls. A POST so the hosted build can
    answer any position with this code."""
    return leveled(
        factory.build(
            rate_per_week=req.rate_per_week,
            test_bays=req.test_bays,
            retest_percent=req.retest_pct,
            scheduled=req.arrivals == "scheduled",
        ),
        req.level,
    )
