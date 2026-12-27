"""FastAPI app: serves the P2726DEB desk map, the call trace, catalog, use
cases, and narrated tour. All content is static data + a pure engine: no state."""

from __future__ import annotations

from fastapi import HTTPException

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, DESK_INTRO, DESK_INTRO_TITLE
from .catalog import CATALOG
from .engine import (
    DEVICES,
    MAX_WALL_W,
    OPERATING_W,
    PD_WATTS,
    SCENARIOS,
    STANDBY_W,
    scenario_infos,
    scenario_response,
    simulate,
)
from .leveling import leveled, leveled_all
from .models import (
    CatalogCategory,
    DeskAnatomy,
    DeskResponse,
    ScenarioInfo,
    UseCase,
)
from .room import RoomResponse, room_response
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="Dell Pro P 27 Conferencing Monitor",
    frontend_port=5291,
)


@app.get("/api/anatomy", response_model=DeskAnatomy)
def get_anatomy(level: int = Level) -> DeskAnatomy:
    return leveled(ANATOMY, level)


# No ``response_model``: a scenario answers a subclass with the network fields,
# which a declared DeskResponse would strip.
@app.get("/api/desk", response_model=None)
def get_desk(level: int = Level, scenario: str | None = None) -> DeskResponse:
    """The call. ``?scenario=<id>`` (ids from ``/api/scenarios``) plays it with
    another way for the laptop to reach the network."""
    if scenario is not None:
        if scenario not in SCENARIOS:
            raise HTTPException(
                status_code=404,
                detail=f"unknown scenario {scenario!r}; see /api/scenarios",
            )
        return leveled(scenario_response(scenario, viz=VIZ), level)
    return leveled(
        DeskResponse(
            trace=simulate(),
            viz=VIZ,
            pd_watts=PD_WATTS,
            max_wall_watts=MAX_WALL_W,
            operating_watts=OPERATING_W,
            standby_watts=STANDBY_W,
            devices=DEVICES,
            intro_title=DESK_INTRO_TITLE,
            intro=DESK_INTRO,
        ),
        level,
    )


@app.get("/api/scenarios", response_model=list[ScenarioInfo])
def get_scenarios(level: int = Level) -> list[ScenarioInfo]:
    """The other ways the laptop can reach the network."""
    return leveled_all(scenario_infos(), level)


@app.get("/api/room", response_model=RoomResponse)
def get_room(level: int = Level) -> RoomResponse:
    """How long three rooms ring, against two illustrative echo-canceller
    tails (DCI-255). Not a statement about Dell's firmware."""
    return leveled(room_response(), level)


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
