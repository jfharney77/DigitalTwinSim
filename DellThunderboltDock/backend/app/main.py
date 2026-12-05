"""FastAPI app: serves the SD25TB5 dock map, the plug-in trace, catalog, use
cases, and narrated tour. All content is static data + a pure engine — no state."""

from __future__ import annotations

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, DOCK_INTRO, DOCK_INTRO_TITLE
from .catalog import CATALOG
from .engine import (
    ADAPTER_RATING_W,
    DOWNSTREAM_BUDGET_W,
    host_contracts,
    simulate,
)
from .leveling import leveled, leveled_all
from .models import CatalogCategory, DockAnatomy, DockResponse, UseCase
from .tour import TOUR_RESPONSE
from .viz import VIZ
from .usecases import USE_CASES

app = make_app(
    title="Dell Pro Thunderbolt 5 Smart Dock Inside",
    frontend_port=5233,
)


@app.get("/api/anatomy", response_model=DockAnatomy)
def get_anatomy(level: int = Level) -> DockAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/dock", response_model=DockResponse)
def get_dock(level: int = Level) -> DockResponse:
    return leveled(
        DockResponse(
            trace=simulate(),
            viz=VIZ,
            adapter_rating_watts=ADAPTER_RATING_W,
            downstream_budget_watts=DOWNSTREAM_BUDGET_W,
            contracts=host_contracts(),
            intro_title=DOCK_INTRO_TITLE,
            intro=DOCK_INTRO,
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
