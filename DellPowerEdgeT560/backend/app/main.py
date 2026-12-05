"""FastAPI app: serves the T560 tower anatomy, office-day trace, catalog,
use cases, and narrated tour. All content is static data + a pure engine — no state."""

from __future__ import annotations

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, DAY_INTRO, DAY_INTRO_TITLE
from .catalog import CATALOG
from .engine import CATEGORIES, acoustic_rows, simulate, supply_rows
from .leveling import leveled, leveled_all
from .models import CatalogCategory, DayResponse, TowerAnatomy, UseCase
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
