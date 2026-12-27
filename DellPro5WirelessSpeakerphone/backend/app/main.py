"""FastAPI app: serves the SL525 speakerphone map, the meeting trace, the
three-room table, catalog, use cases, and narrated tour. All content is
static data + a pure engine, no state."""

from __future__ import annotations

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, MEETING_INTRO, MEETING_INTRO_TITLE
from .catalog import CATALOG
from .engine import FIGURES_NOTE, figures, simulate
from .leveling import leveled, leveled_all
from .models import (
    CatalogCategory,
    MeetingResponse,
    PuckAnatomy,
    RoomsResponse,
    UseCase,
)
from .rooms import ROOMS_RESPONSE
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="Dell Pro 5 Wireless Speakerphone Inside",
    frontend_port=5333,
)


@app.get("/api/anatomy", response_model=PuckAnatomy)
def get_anatomy(level: int = Level) -> PuckAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/meeting", response_model=MeetingResponse)
def get_meeting(level: int = Level) -> MeetingResponse:
    return leveled(
        MeetingResponse(
            trace=simulate(),
            viz=VIZ,
            figures=figures(),
            figures_note=FIGURES_NOTE,
            intro_title=MEETING_INTRO_TITLE,
            intro=MEETING_INTRO,
        ),
        level,
    )


@app.get("/api/rooms", response_model=RoomsResponse)
def get_rooms(level: int = Level) -> RoomsResponse:
    """The three estimated rooms with the same four seats in each, and the
    table of every constant that is the twin's (``app/rooms.py``)."""
    return leveled(ROOMS_RESPONSE, level)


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
