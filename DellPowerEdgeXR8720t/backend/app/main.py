"""FastAPI app: serves the XR8720t sled anatomy, cell-site bring-up trace, catalog,
use cases, and narrated tour. All content is static data + a pure engine — no state."""

from __future__ import annotations

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, CELLSITE_INTRO, CELLSITE_INTRO_TITLE
from .catalog import CATALOG
from .engine import simulate, site_arithmetic
from .leveling import leveled, leveled_all
from .models import CatalogCategory, CellSiteResponse, SledAnatomy, UseCase
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="PowerEdge XR8720t Inside",
    frontend_port=5238,
)


@app.get("/api/anatomy", response_model=SledAnatomy)
def get_anatomy(level: int = Level) -> SledAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/cellsite", response_model=CellSiteResponse)
def get_cellsite(level: int = Level) -> CellSiteResponse:
    return leveled(
        CellSiteResponse(
            trace=simulate(),
            viz=VIZ,
            arithmetic=site_arithmetic(),
            intro_title=CELLSITE_INTRO_TITLE,
            intro=CELLSITE_INTRO,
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
