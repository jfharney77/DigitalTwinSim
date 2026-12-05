"""FastAPI app: serves the SafeBIOS map, verification trace, catalog, use
cases, and narrated tour. All content is static data + a pure engine — no state."""

from __future__ import annotations

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, VERIFY_INTRO, VERIFY_INTRO_TITLE
from .catalog import CATALOG
from .engine import simulate
from .leveling import leveled, leveled_all
from .models import CatalogCategory, TrustMap, UseCase, VerifyResponse
from .tour import TOUR_RESPONSE
from .viz import VIZ
from .usecases import USE_CASES

app = make_app(
    title="Dell SafeBIOS Inside",
    frontend_port=5260,
)


@app.get("/api/anatomy", response_model=TrustMap)
def get_anatomy(level: int = Level) -> TrustMap:
    return leveled(ANATOMY, level)


@app.get("/api/verify", response_model=VerifyResponse)
def get_verify(level: int = Level) -> VerifyResponse:
    return leveled(
        VerifyResponse(
            trace=simulate(),
            viz=VIZ,
            intro_title=VERIFY_INTRO_TITLE,
            intro=VERIFY_INTRO,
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
