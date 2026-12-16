"""FastAPI app for the XE8640: anatomy, power-on trace with its pump-out
scenario, catalog, use cases and tour. Static data and a pure engine."""

from __future__ import annotations

from fastapi import HTTPException, Query
from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, POWERON_INTRO, POWERON_INTRO_TITLE
from .catalog import CATALOG
from .engine import MAX_ALTITUDE_M, simulate
from .leveling import leveled, leveled_all
from .models import (CatalogCategory, PowerOnResponse, ScenarioInfo,
                     ServerAnatomy, UseCase)
from .scenarios import SCENARIOS
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="PowerEdge XE8640",
    frontend_port=5315,
)


@app.get("/api/anatomy", response_model=ServerAnatomy)
def get_anatomy(level: int = Level) -> ServerAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/poweron", response_model=PowerOnResponse)
def get_poweron(
    level: int = Level,
    scenario: str = "power-on",
    altitude: int = Query(0, ge=0, le=MAX_ALTITUDE_M),
) -> PowerOnResponse:
    """The trace. ``?scenario=pump-out`` adds a failed loop pump, then a
    second; ``?altitude=`` (metres) moves the inlet limit and the volume of
    air needed."""
    if scenario not in {s.id for s in SCENARIOS}:
        raise HTTPException(
            status_code=404,
            detail=f"unknown scenario {scenario!r}; see /api/scenarios")
    return leveled(
        PowerOnResponse(
            trace=simulate(altitude, scenario),
            viz=VIZ,
            intro_title=POWERON_INTRO_TITLE,
            intro=POWERON_INTRO,
        ),
        level,
    )


@app.get("/api/scenarios", response_model=list[ScenarioInfo])
def get_scenarios(level: int = Level) -> list[ScenarioInfo]:
    return leveled_all(SCENARIOS, level)


@app.get("/api/catalog", response_model=list[CatalogCategory])
def get_catalog(level: int = Level) -> list[CatalogCategory]:
    return leveled_all(CATALOG, level)


@app.get("/api/usecases", response_model=list[UseCase])
def get_usecases(level: int = Level) -> list[UseCase]:
    return leveled_all(USE_CASES, level)


@app.get("/api/tour", response_model=TourResponse)
def get_tour(level: int = Level) -> TourResponse:
    return leveled(TOUR_RESPONSE, level)
