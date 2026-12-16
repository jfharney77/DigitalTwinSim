"""FastAPI app: serves the Pro 5 Micro map, the workday trace, catalog, use
cases, and narrated tour. All content is static data + a pure engine — no state."""

from __future__ import annotations

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, DAY_INTRO, DAY_INTRO_TITLE
from .catalog import CATALOG
from .engine import ADAPTER_RATING_W, simulate
from .leveling import leveled, leveled_all
from .models import (
    CatalogCategory,
    DeskAnatomy,
    SourcesResponse,
    SuppliesResponse,
    UseCase,
    WorkdayResponse,
)
from .sources import sources_response
from .tour import TOUR_RESPONSE
from .usbc import supplies_response
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="Dell Pro 5 Micro Inside",
    frontend_port=5265,
)


@app.get("/api/anatomy", response_model=DeskAnatomy)
def get_anatomy(level: int = Level) -> DeskAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/workday", response_model=WorkdayResponse)
def get_workday(level: int = Level) -> WorkdayResponse:
    return leveled(
        WorkdayResponse(
            trace=simulate(),
            viz=VIZ,
            adapter_rating_watts=ADAPTER_RATING_W,
            intro_title=DAY_INTRO_TITLE,
            intro=DAY_INTRO,
        ),
        level,
    )


@app.get("/api/sources", response_model=SourcesResponse)
def get_sources(level: int = Level) -> SourcesResponse:
    """The same day against each USB-C source rating. The trace is unchanged."""
    return leveled(sources_response(), level)


@app.get("/api/supplies", response_model=SuppliesResponse)
def get_supplies(level: int = Level) -> SuppliesResponse:
    """The same day on each supply and cable. The trace is unchanged."""
    return leveled(supplies_response(), level)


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
