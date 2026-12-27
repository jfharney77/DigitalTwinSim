"""FastAPI app: serves the R860 map, feed trace, catalog, use cases, and
narrated tour. All content is static data + a pure engine, with no state."""

from __future__ import annotations

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, FEED_INTRO, FEED_INTRO_TITLE
from .catalog import CATALOG
from .engine import NOTES, arithmetic, build_rows, matrix, processor_rows, simulate, supply_rows
from .leveling import leveled, leveled_all
from .models import CatalogCategory, FeedResponse, NodeAnatomy, UseCase
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="Dell PowerEdge R860",
    frontend_port=5345,
)


@app.get("/api/anatomy", response_model=NodeAnatomy)
def get_anatomy(level: int = Level) -> NodeAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/feed", response_model=FeedResponse)
def get_feed(level: int = Level) -> FeedResponse:
    return leveled(
        FeedResponse(
            viz=VIZ, trace=simulate(),
            arithmetic=arithmetic(),
            supplies=supply_rows(),
            builds=build_rows(),
            matrix=matrix(),
            processors=processor_rows(),
            notes=list(NOTES),
            intro_title=FEED_INTRO_TITLE,
            intro=FEED_INTRO,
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
