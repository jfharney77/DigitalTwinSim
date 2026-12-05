"""FastAPI app: serves the Dell Pro 14 Premium management map, the repair
trace, catalog, use cases, and narrated tour. All content is static data + a
pure engine — no state."""

from __future__ import annotations

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, REPAIR_INTRO, REPAIR_INTRO_TITLE
from .catalog import CATALOG
from .engine import SHIP_ROUND_TRIP_DAYS, simulate
from .leveling import leveled, leveled_all
from .models import CatalogCategory, LaptopAnatomy, RepairResponse, UseCase
from .tour import TOUR_RESPONSE
from .viz import VIZ
from .usecases import USE_CASES

app = make_app(
    title="Dell Pro 14 Premium Inside",
    frontend_port=5264,
)


@app.get("/api/anatomy", response_model=LaptopAnatomy)
def get_anatomy(level: int = Level) -> LaptopAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/repair", response_model=RepairResponse)
def get_repair(level: int = Level) -> RepairResponse:
    return leveled(
        RepairResponse(
            trace=simulate(),
            viz=VIZ,
            ship_round_trip_days=SHIP_ROUND_TRIP_DAYS,
            intro_title=REPAIR_INTRO_TITLE,
            intro=REPAIR_INTRO,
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
