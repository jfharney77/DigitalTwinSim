"""FastAPI app: serves the EB525 earbuds map, the day trace, catalog, use
cases, and narrated tour. All content is static data + a pure engine, no state."""

from __future__ import annotations

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, DAY_INTRO, DAY_INTRO_TITLE
from .catalog import CATALOG
from .engine import ARBITRATION_NOTE, PAIRING_LIMIT, arbitration_table, simulate
from .leveling import leveled, leveled_all
from .models import CatalogCategory, DayResponse, EarbudAnatomy, UseCase
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="Dell Pro 5 Earbuds Inside",
    frontend_port=5290,
)


@app.get("/api/anatomy", response_model=EarbudAnatomy)
def get_anatomy(level: int = Level) -> EarbudAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/day", response_model=DayResponse)
def get_day(level: int = Level) -> DayResponse:
    return leveled(
        DayResponse(
            trace=simulate(),
            viz=VIZ,
            pairing_limit=PAIRING_LIMIT,
            arbitration=arbitration_table(),
            arbitration_note=ARBITRATION_NOTE,
            intro_title=DAY_INTRO_TITLE,
            intro=DAY_INTRO,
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
