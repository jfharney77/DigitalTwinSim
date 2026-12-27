"""FastAPI app: serves the KM746 keyboard map, the cell trace, Dell's claims
and what they imply, catalog, use cases, and narrated tour. All content is
static data + a pure engine, no state."""

from __future__ import annotations

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, INTRO, INTRO_TITLE
from .catalog import CATALOG
from .claims import CLAIMS
from .engine import DRAWER_NOTE, ESTIMATE_NOTE, cell_figures, simulate
from .leveling import leveled, leveled_all
from .models import (
    CatalogCategory,
    ChargeResponse,
    ClaimsResponse,
    KmAnatomy,
    UseCase,
)
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="Dell Pro 7 Rechargeable Keyboard and Mouse Inside",
    frontend_port=5326,
)


@app.get("/api/anatomy", response_model=KmAnatomy)
def get_anatomy(level: int = Level) -> KmAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/charge", response_model=ChargeResponse)
def get_charge(level: int = Level) -> ChargeResponse:
    return leveled(
        ChargeResponse(
            trace=simulate(),
            viz=VIZ,
            cell=cell_figures(),
            intro_title=INTRO_TITLE,
            intro=INTRO,
            estimate_note=ESTIMATE_NOTE,
            drawer_note=DRAWER_NOTE,
        ),
        level,
    )


@app.get("/api/claims", response_model=ClaimsResponse)
def get_claims(level: int = Level) -> ClaimsResponse:
    """Dell's claims and the constants each implies (``app/claims.py``)."""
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
