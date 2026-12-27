"""FastAPI app: serves the T160 tower anatomy, branch-office-year trace, catalog,
use cases, and narrated tour. All content is static data + a pure engine — no state."""

from __future__ import annotations

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, OFFICE_INTRO, OFFICE_INTRO_TITLE
from .catalog import CATALOG
from .engine import (
    CONSTANTS,
    TRACED_BUILD,
    ambient_rows,
    build_rows,
    psu_rows,
    simulate,
)
from .leveling import leveled, leveled_all
from .models import CatalogCategory, OfficeResponse, TowerAnatomy, UseCase
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="Dell PowerEdge T160",
    frontend_port=5288,
)


@app.get("/api/anatomy", response_model=TowerAnatomy)
def get_anatomy(level: int = Level) -> TowerAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/office", response_model=OfficeResponse)
def get_office(level: int = Level) -> OfficeResponse:
    """The year's trace for the traced build, with the tables that run the
    same year on other builds."""
    return leveled(
        OfficeResponse(
            trace=simulate(),
            intro_title=OFFICE_INTRO_TITLE,
            intro=OFFICE_INTRO,
            build=TRACED_BUILD,
            builds=build_rows(),
            supplies=psu_rows(),
            ambient=ambient_rows(),
            constants=CONSTANTS,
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
