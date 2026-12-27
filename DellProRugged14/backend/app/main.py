"""FastAPI app: serves the Pro Rugged 14 power map, the shift trace, catalog,
use cases, and narrated tour. All content is static data + a pure engine — no state."""

from __future__ import annotations

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, SHIFT_INTRO, SHIFT_INTRO_TITLE
from .catalog import CATALOG
from .engine import HANDOVER_WH, INSTALLED_WH_AT_START, PACK_WH_FULL, simulate
from .leveling import leveled, leveled_all
from .models import CatalogCategory, LaptopAnatomy, ShiftResponse, UseCase
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="Dell Pro Rugged 14 Inside",
    frontend_port=5243,
)


@app.get("/api/anatomy", response_model=LaptopAnatomy)
def get_anatomy(level: int = Level) -> LaptopAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/shift", response_model=ShiftResponse)
def get_shift(level: int = Level) -> ShiftResponse:
    return leveled(
        ShiftResponse(
            viz=VIZ, trace=simulate(),
            pack_wh_full=PACK_WH_FULL,
            installed_wh_at_start=INSTALLED_WH_AT_START,
            handover_wh=HANDOVER_WH,
            intro_title=SHIFT_INTRO_TITLE,
            intro=SHIFT_INTRO,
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
