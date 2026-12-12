"""FastAPI app: serves the R9825 map, consolidation trace, catalog,
use cases, and narrated tour. All content is static data + a pure engine — no state."""

from __future__ import annotations

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, CONSOLIDATE_INTRO, CONSOLIDATE_INTRO_TITLE
from .catalog import CATALOG
from .engine import arithmetic, simulate
from .fallback import FallbackResponse, HoldInputs, report
from .leveling import leveled, leveled_all
from .models import CatalogCategory, ConsolidateResponse, NodeAnatomy, UseCase
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="PowerEdge R9825 Inside",
    frontend_port=5247,
)


@app.get("/api/anatomy", response_model=NodeAnatomy)
def get_anatomy(level: int = Level) -> NodeAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/consolidate", response_model=ConsolidateResponse)
def get_consolidate(level: int = Level) -> ConsolidateResponse:
    return leveled(
        ConsolidateResponse(
            viz=VIZ, trace=simulate(),
            arithmetic=arithmetic(),
            intro_title=CONSOLIDATE_INTRO_TITLE,
            intro=CONSOLIDATE_INTRO,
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


@app.get("/api/fallback", response_model=FallbackResponse)
def get_fallback(level: int = Level) -> FallbackResponse:
    """How long to keep the old row powered, at the illustrative defaults."""
    return leveled(report(HoldInputs()), level)


@app.post("/api/fallback", response_model=FallbackResponse)
def post_fallback(inputs: HoldInputs, level: int = Level) -> FallbackResponse:
    """The same, for the reader's own figures (the panel's sliders)."""
    return leveled(report(inputs), level)
