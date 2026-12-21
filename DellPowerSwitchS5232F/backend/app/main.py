"""FastAPI app: serves the S5232F-ON row map, the spine trace, catalog, use
cases, and narrated tour. All content is static data + a pure engine — no
state."""

from __future__ import annotations

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, ROW_INTRO, ROW_INTRO_TITLE
from .catalog import CATALOG
from .engine import arithmetic, simulate
from .leveling import leveled, leveled_all
from .models import CatalogCategory, RowAnatomy, RowResponse, UseCase
from .tour import TOUR_RESPONSE
from .viz import VIZ
from .usecases import USE_CASES

app = make_app(
    title="Dell PowerSwitch S5232F-ON",
    frontend_port=5343,
)


@app.get("/api/anatomy", response_model=RowAnatomy)
def get_anatomy(level: int = Level) -> RowAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/row", response_model=RowResponse)
def get_row(level: int = Level) -> RowResponse:
    """The trace: two spines and sixteen leaves, a reload, then four spines
    and thirty-two leaves, and a spine failure."""
    return leveled(
        RowResponse(
            trace=simulate(),
            viz=VIZ,
            arithmetic=arithmetic(),
            intro_title=ROW_INTRO_TITLE,
            intro=ROW_INTRO,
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
