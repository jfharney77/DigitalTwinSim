"""FastAPI app: serves the MetadataIQ metadata-path map, the index trace,
catalog, use cases, and narrated tour. All content is static data + a pure
engine — no state."""

from __future__ import annotations

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, INDEX_INTRO, INDEX_INTRO_TITLE
from .catalog import CATALOG
from .engine import LEDGER, QUESTION, SCHEDULE, simulate
from .leveling import leveled, leveled_all
from .models import CatalogCategory, IndexAnatomy, IndexResponse, UseCase
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="Dell PowerScale MetadataIQ",
    frontend_port=5257,
)


def index_response() -> IndexResponse:
    return IndexResponse(
        trace=simulate(),
        viz=VIZ,
        clusters=LEDGER,
        question=QUESTION,
        schedule=SCHEDULE,
        intro_title=INDEX_INTRO_TITLE,
        intro=INDEX_INTRO,
    )


@app.get("/api/anatomy", response_model=IndexAnatomy)
def get_anatomy(level: int = Level) -> IndexAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/index", response_model=IndexResponse)
def get_index(level: int = Level) -> IndexResponse:
    return leveled(index_response(), level)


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


# The counterfactual's map, for the side-by-side view (future_enhancements/12).
from .counterfactual import COUNTERFACTUAL, CounterfactualResponse  # noqa: E402


@app.get("/api/counterfactual", response_model=CounterfactualResponse)
def get_counterfactual(level: int = Level) -> CounterfactualResponse:
    return leveled(COUNTERFACTUAL, level)
