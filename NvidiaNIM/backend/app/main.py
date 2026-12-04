"""FastAPI app: serves the NIM container map, the startup trace, catalog,
use cases, and narrated tour. All content is static data + a pure engine —
no state."""

from __future__ import annotations

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, STARTUP_INTRO, STARTUP_INTRO_TITLE
from .catalog import CATALOG
from .engine import ledger, simulate
from .leveling import leveled, leveled_all
from .models import CatalogCategory, StackAnatomy, StartupResponse, UseCase
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="NVIDIA NIM Inside",
    frontend_port=5283,
)


@app.get("/api/anatomy", response_model=StackAnatomy)
def get_anatomy(level: int = Level) -> StackAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/startup", response_model=StartupResponse)
def get_startup(level: int = Level) -> StartupResponse:
    return leveled(
        StartupResponse(
            trace=simulate(),
            viz=VIZ,
            ledger=ledger(),
            intro_title=STARTUP_INTRO_TITLE,
            intro=STARTUP_INTRO,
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
