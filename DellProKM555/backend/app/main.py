"""FastAPI app: serves the KM555 desk map, the charge trace, Dell's claim
and what it implies, catalog, use cases, and narrated tour. All content is
static data + a pure engine, no state."""

from __future__ import annotations

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, INTRO, INTRO_TITLE
from .catalog import CATALOG
from .claims import CLAIMS
from .engine import AVERAGE_NOTE, ESTIMATE_NOTE, figures, simulate
from .leveling import leveled, leveled_all
from .models import (
    CatalogCategory,
    ClaimsResponse,
    KmAnatomy,
    UseCase,
    WeekResponse,
)
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="Dell Pro 5 Silent Compact Keyboard and Mouse Inside",
    frontend_port=5340,
)


@app.get("/api/anatomy", response_model=KmAnatomy)
def get_anatomy(level: int = Level) -> KmAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/week", response_model=WeekResponse)
def get_week(level: int = Level) -> WeekResponse:
    return leveled(
        WeekResponse(
            trace=simulate(),
            viz=VIZ,
            figures=figures(),
            intro_title=INTRO_TITLE,
            intro=INTRO,
            estimate_note=ESTIMATE_NOTE,
            average_note=AVERAGE_NOTE,
        ),
        level,
    )


@app.get("/api/claims", response_model=ClaimsResponse)
def get_claims(level: int = Level) -> ClaimsResponse:
    """Dell's claim and the currents it implies (``app/claims.py``)."""
    return leveled(CLAIMS, level)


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
