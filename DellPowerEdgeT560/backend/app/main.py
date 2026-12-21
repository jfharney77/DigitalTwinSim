"""FastAPI app: serves the T560 tower anatomy, office-day trace, catalog,
use cases, and narrated tour. All content is static data + a pure engine — no state."""

from __future__ import annotations

from fastapi import Query

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, DAY_INTRO, DAY_INTRO_TITLE
from .catalog import CATALOG
from .engine import (
    CATEGORIES,
    ROOM_START_C,
    UA_DEFAULT,
    acoustic_rows,
    after_six,
    EVENING_CAPACITY_KJ,
    EVENING_UA,
    listen,
    room_heat,
    simulate,
    supply_rows,
)
from .leveling import leveled, leveled_all
from .models import (
    CatalogCategory,
    DayResponse,
    EveningResponse,
    HeatResponse,
    Listener,
    ListenerResponse,
    RoomId,
    TowerAnatomy,
    UseCase,
)
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="PowerEdge T560 in an Office",
    frontend_port=5250,
)


@app.get("/api/anatomy", response_model=TowerAnatomy)
def get_anatomy(level: int = Level) -> TowerAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/office", response_model=DayResponse)
def get_office(level: int = Level) -> DayResponse:
    return leveled(
        DayResponse(
            trace=simulate(),
            intro_title=DAY_INTRO_TITLE,
            intro=DAY_INTRO,
            categories=CATEGORIES,
            acoustics=acoustic_rows(),
            supplies=supply_rows(),
            viz=VIZ,
        ),
        level,
    )


@app.get("/api/listener", response_model=ListenerResponse)
def get_listener(
    distance_m: float = Query(1.0, ge=0.5, le=6.0),
    room: RoomId = "hard",
    towers: int = Query(1, ge=1, le=2),
) -> ListenerResponse:
    """The office day as heard from a chair (DCI-120): Dell's sound power on
    each step, carried through distance and an illustrative room. A separate
    route so that /api/office answers exactly as it did."""
    return listen(Listener(distance_m=distance_m, room=room, towers=towers))


@app.get("/api/room", response_model=HeatResponse)
def get_room(
    watts: float | None = Query(None, ge=0, le=3000),
    ua: float = Query(UA_DEFAULT, ge=5, le=500),
    start: float = Query(ROOM_START_C, ge=10, le=35),
    level: int = Level,
) -> HeatResponse:
    """The office with the air conditioning off (TI-119): where each build's
    wall watts would take the room. ``watts`` defaults to the idle build."""
    return leveled(room_heat(watts, ua, start), level)


@app.get("/api/evening", response_model=EveningResponse)
def get_evening(
    watts: float | None = Query(None, ge=0, le=3000),
    ua: float = Query(EVENING_UA, ge=5, le=500),
    c: float = Query(EVENING_CAPACITY_KJ, ge=50, le=5000),
    level: int = Level,
) -> EveningResponse:
    """After six (DCI-379): how much of the evening's 28 °C the server's own
    watts account for. ``ua`` in W/K and ``c`` in kJ/K are estimates the
    reader may move; ``watts`` adds a third case beside idle and working."""
    return leveled(after_six(watts, ua, c), level)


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
