"""FastAPI app: serves the XPS 14 board map, the day trace, catalog, use
cases, and narrated tour. All content is static data + a pure engine — no state."""

from __future__ import annotations

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, DAY_INTRO, DAY_INTRO_TITLE
from .catalog import CATALOG
from .engine import BATTERY_WH_FULL, LIGHT_PACKAGE_CEILING_W, simulate
from .leveling import leveled, leveled_all
from .models import CatalogCategory, DayResponse, LaptopAnatomy, UseCase
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="Dell XPS 14 Inside",
    frontend_port=5226,
)


@app.get("/api/anatomy", response_model=LaptopAnatomy)
def get_anatomy(level: int = Level) -> LaptopAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/day", response_model=DayResponse)
def get_day(level: int = Level) -> DayResponse:
    return leveled(
        DayResponse(
            viz=VIZ, trace=simulate(),
            battery_wh_full=BATTERY_WH_FULL,
            light_package_ceiling_watts=LIGHT_PACKAGE_CEILING_W,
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
