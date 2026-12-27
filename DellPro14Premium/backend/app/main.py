"""FastAPI app: serves the Dell Pro 14 Premium management map, the repair
trace, catalog, use cases, and narrated tour. All content is static data + a
pure engine — no state."""

from __future__ import annotations

from fastapi import HTTPException

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, REPAIR_INTRO, REPAIR_INTRO_TITLE
from .catalog import CATALOG
from .encrypted_steps import SCENARIOS, intro as encrypted_intro
from .engine import SHIP_ROUND_TRIP_DAYS, simulate
from .fleet import build_fleet
from .leveling import leveled, leveled_all
from .models import (
    CatalogCategory,
    FleetRequest,
    FleetResponse,
    LaptopAnatomy,
    ModelsResponse,
    RepairResponse,
    ScenarioInfo,
    UseCase,
)
from .models_catalog import DEFAULT_MODEL, PLUS_MODEL, config_by_id
from .models_view import build_models
from .tour import TOUR_RESPONSE
from .viz import VIZ
from .plus_steps import plus_intro
from .usecases import USE_CASES

app = make_app(
    title="Dell Pro 14 Premium Inside",
    frontend_port=5264,
)


@app.get("/api/anatomy", response_model=LaptopAnatomy)
def get_anatomy(level: int = Level) -> LaptopAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/repair", response_model=RepairResponse)
def get_repair(
    level: int = Level,
    model: str = DEFAULT_MODEL,
    config: str | None = None,
    scenario: str | None = None,
) -> RepairResponse:
    """The repair trace. With no parameters, the Pro 14 Premium's; with
    ``model=pb14250&config=<id>``, the same ten steps on that Pro 14 Plus
    card (ids from ``/api/models``). ``scenario=<id>`` (ids from
    ``/api/scenarios``) plays the Premium's repair on an encrypted drive."""
    try:
        trace = simulate(model, config, scenario)
    except KeyError as e:
        raise HTTPException(status_code=404, detail=str(e.args[0])) from None
    title, intro = REPAIR_INTRO_TITLE, REPAIR_INTRO
    if model == PLUS_MODEL:
        title, intro = plus_intro(config_by_id(config))
    elif scenario is not None:
        title, intro = encrypted_intro(scenario)
    return leveled(
        RepairResponse(
            trace=trace,
            viz=VIZ,
            ship_round_trip_days=SHIP_ROUND_TRIP_DAYS,
            intro_title=title,
            intro=intro,
        ),
        level,
    )


@app.get("/api/scenarios", response_model=list[ScenarioInfo])
def get_scenarios(level: int = Level) -> list[ScenarioInfo]:
    """The encrypted-drive stories ``/api/repair`` can play."""
    return leveled_all(SCENARIOS, level)


@app.get("/api/models", response_model=ModelsResponse)
def get_models(level: int = Level) -> ModelsResponse:
    """Every build the twin knows, each with whether it can be repaired
    where it sits."""
    return leveled(build_models(), level)


@app.get("/api/fleet", response_model=FleetResponse)
def get_fleet(level: int = Level) -> FleetResponse:
    """The fleet rescue plan for the illustrative default fleet."""
    return leveled(build_fleet(FleetRequest()), level)


@app.post("/api/fleet", response_model=FleetResponse)
def post_fleet(request: FleetRequest, level: int = Level) -> FleetResponse:
    return leveled(build_fleet(request), level)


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
