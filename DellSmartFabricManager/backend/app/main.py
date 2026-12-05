"""FastAPI app: serves the SmartFabric Manager map, intent trace, catalog, use
cases, and narrated tour. All content is static data + a pure engine — no state."""

from __future__ import annotations

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, INTENT_INTRO, INTENT_INTRO_TITLE
from .catalog import CATALOG
from .engine import INTENT_INFO, simulate
from .leveling import leveled, leveled_all
from .models import CatalogCategory, FabricAnatomy, IntentResponse, UseCase
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="SmartFabric Manager Intent",
    frontend_port=5256,
)


@app.get("/api/anatomy", response_model=FabricAnatomy)
def get_anatomy(level: int = Level) -> FabricAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/intent", response_model=IntentResponse)
def get_intent(level: int = Level) -> IntentResponse:
    return leveled(
        IntentResponse(
            viz=VIZ, trace=simulate(),
            intent=INTENT_INFO,
            intro_title=INTENT_INTRO_TITLE,
            intro=INTENT_INTRO,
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
