"""FastAPI app for the Dell 15 (DC15250) twin. Static data and a pure engine."""

from __future__ import annotations

from fastapi import HTTPException, Query

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, INTRO, INTRO_TITLE
from .catalog import CATALOG
from .engine import AS_SOLD, ESTIMATE_NOTE, SCENARIO_IDS, SCENARIOS, roofline, simulate
from .layouts import layouts
from .leveling import leveled, leveled_all
from .models import (
    CatalogCategory, ChannelResponse, LaptopAnatomy, LayoutsResponse, Scenario,
    UseCase,
)
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(title="Dell 15 Laptop", frontend_port=5328)


@app.get("/api/anatomy", response_model=LaptopAnatomy)
def get_anatomy(level: int = Level) -> LaptopAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/channels", response_model=ChannelResponse)
def get_channels(
    level: int = Level,
    scenario: str = Query(AS_SOLD, description="A scenario id from /api/scenarios"),
) -> ChannelResponse:
    """One module, then two: the memory found, the graphics' name and one
    pass on each layout."""
    if scenario not in SCENARIO_IDS:
        raise HTTPException(404, f"unknown scenario {scenario!r}; see /api/scenarios")
    return leveled(
        ChannelResponse(
            trace=simulate(scenario), viz=VIZ, scenario=scenario,
            roofline=roofline(scenario), intro_title=INTRO_TITLE, intro=INTRO,
            estimate_note=ESTIMATE_NOTE,
        ),
        level,
    )


@app.get("/api/scenarios", response_model=list[Scenario])
def get_scenarios(level: int = Level) -> list[Scenario]:
    """The selectable traces, the build as sold first."""
    return leveled_all(SCENARIOS, level)


@app.get("/api/layouts", response_model=LayoutsResponse)
def get_layouts(level: int = Level) -> LayoutsResponse:
    """Dell's listed memory configurations as bandwidth and a graphics name."""
    return leveled(layouts(), level)


@app.get("/api/catalog", response_model=list[CatalogCategory])
def get_catalog(level: int = Level) -> list[CatalogCategory]:
    return leveled_all(CATALOG, level)


@app.get("/api/usecases", response_model=list[UseCase])
def get_usecases(level: int = Level) -> list[UseCase]:
    return leveled_all(USE_CASES, level)


@app.get("/api/tour", response_model=TourResponse)
def get_tour(level: int = Level) -> TourResponse:
    return leveled(TOUR_RESPONSE, level)
