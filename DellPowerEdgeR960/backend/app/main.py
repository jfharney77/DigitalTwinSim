"""FastAPI app: serves the R960 map, placement trace, catalog,
use cases, and narrated tour. All content is static data + a pure engine, with no state."""

from __future__ import annotations

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, PLACEMENT_INTRO, PLACEMENT_INTRO_TITLE
from .catalog import CATALOG
from .engine import arithmetic, simulate
from .leveling import leveled, leveled_all
from .models import CapResponse, CatalogCategory, PlacementResponse, NodeAnatomy, UseCase
from .powercap import response as cap_response
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="Dell PowerEdge R960",
    frontend_port=5293,
)


@app.get("/api/anatomy", response_model=NodeAnatomy)
def get_anatomy(level: int = Level) -> NodeAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/placement", response_model=PlacementResponse)
def get_placement(level: int = Level) -> PlacementResponse:
    return leveled(
        PlacementResponse(
            viz=VIZ, trace=simulate(),
            arithmetic=arithmetic(),
            intro_title=PLACEMENT_INTRO_TITLE,
            intro=PLACEMENT_INTRO,
        ),
        level,
    )


@app.get("/api/cap", response_model=CapResponse)
def get_cap(level: int = Level) -> CapResponse:
    """A processor power cap split over the four sockets (DCI-253): six worked
    steps, a grid for the page's slider, both tables and the sensitivity
    sweep. Every watt is the twin's estimate. ``/api/placement`` is untouched."""
    return leveled(cap_response(), level)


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
