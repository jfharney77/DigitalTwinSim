"""FastAPI app: serves the WL7024 headset map, the day trace, the planner,
catalog, use cases, and narrated tour. All content is static data + a pure
engine, no state."""

from __future__ import annotations

from fastapi import HTTPException, Query

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from . import battery
from .anatomy import ANATOMY, DAY_INTRO, DAY_INTRO_TITLE
from .catalog import CATALOG
from .engine import FIGURES_NOTE, MAX_DAY_HOURS, figures, ledger, plan_response, simulate
from .leveling import leveled, leveled_all
from .models import (
    CatalogCategory,
    HeadsetAnatomy,
    DayResponse,
    PlanResponse,
    UseCase,
)
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="Dell Pro Premium Wireless ANC Headset Inside",
    frontend_port=5339,
)


@app.get("/api/anatomy", response_model=HeadsetAnatomy)
def get_anatomy(level: int = Level) -> HeadsetAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/day", response_model=DayResponse)
def get_day(level: int = Level) -> DayResponse:
    return leveled(
        DayResponse(
            trace=simulate(),
            viz=VIZ,
            ledger=ledger(),
            figures=figures(),
            figures_note=FIGURES_NOTE,
            intro_title=DAY_INTRO_TITLE,
            intro=DAY_INTRO,
        ),
        level,
    )


@app.get("/api/plan", response_model=PlanResponse)
def get_plan(
    calls_h: float = Query(battery.DEFAULT_CALLS_H, ge=0, le=MAX_DAY_HOURS),
    hours: float = Query(battery.DAY_HOURS, gt=0, le=MAX_DAY_HOURS),
    anc: bool = Query(True),
    level: int = Level,
) -> PlanResponse:
    """One day on the ledger (``app/battery.py``): hours worn, hours of
    calls, ANC on or off. More hours of calls than hours worn is a 422."""
    if calls_h > hours:
        raise HTTPException(status_code=422, detail="calls_h cannot exceed hours")
    return leveled(plan_response(calls_h, anc, hours), level)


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
