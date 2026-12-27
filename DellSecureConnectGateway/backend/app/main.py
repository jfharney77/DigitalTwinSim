"""FastAPI app: serves the Secure Connect Gateway map, the support trace, catalog, use
cases, and narrated tour. All content is static data + a pure engine — no state."""

from __future__ import annotations

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, SUPPORT_INTRO, SUPPORT_INTRO_TITLE
from .catalog import CATALOG
from .engine import simulate
from .leveling import leveled, leveled_all
from .models import CatalogCategory, GatewayMap, SupportResponse, UseCase
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="Dell Secure Connect Gateway Inside",
    frontend_port=5259,
)


@app.get("/api/anatomy", response_model=GatewayMap)
def get_anatomy(level: int = Level) -> GatewayMap:
    return leveled(ANATOMY, level)


@app.get("/api/support", response_model=SupportResponse)
def get_support(level: int = Level) -> SupportResponse:
    return leveled(
        SupportResponse(
            trace=simulate(),
            viz=VIZ,
            intro_title=SUPPORT_INTRO_TITLE,
            intro=SUPPORT_INTRO,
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
