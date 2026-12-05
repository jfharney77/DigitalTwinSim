"""FastAPI app: serves the thin-client map, the session trace, catalog, use
cases, and narrated tour. All content is static data + a pure engine — no state."""

from __future__ import annotations

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, SESSION_INTRO, SESSION_INTRO_TITLE
from .catalog import CATALOG
from .engine import DEVICE_CONFIG_KB, simulate
from .leveling import leveled, leveled_all
from .models import CatalogCategory, SessionResponse, StackAnatomy, UseCase
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="Dell Thin Client Inside",
    frontend_port=5235,
)


@app.get("/api/anatomy", response_model=StackAnatomy)
def get_anatomy(level: int = Level) -> StackAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/session", response_model=SessionResponse)
def get_session(level: int = Level) -> SessionResponse:
    return leveled(
        SessionResponse(
            trace=simulate(),
            viz=VIZ,
            device_config_kb=DEVICE_CONFIG_KB,
            intro_title=SESSION_INTRO_TITLE,
            intro=SESSION_INTRO,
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
