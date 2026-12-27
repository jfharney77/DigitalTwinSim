"""FastAPI app: serves the PowerScale Cybersecurity Suite map, incident trace,
catalog, use cases, and narrated tour. All content is static data + a pure
engine — no state."""

from __future__ import annotations

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, INCIDENT_INTRO, INCIDENT_INTRO_TITLE
from .catalog import CATALOG
from .engine import ACCESS, COMPROMISED, simulate
from .leveling import leveled, leveled_all
from .models import CatalogCategory, IncidentResponse, PlatformAnatomy, UseCase
from .tour import TOUR_RESPONSE
from .viz import VIZ
from .usecases import USE_CASES

app = make_app(
    title="PowerScale Cybersecurity Suite",
    frontend_port=5258,
)


def incident_response() -> IncidentResponse:
    return IncidentResponse(
        trace=simulate(),
        viz=VIZ,
        access={user: list(shares) for user, shares in ACCESS.items()},
        compromised_user=COMPROMISED,
        intro_title=INCIDENT_INTRO_TITLE,
        intro=INCIDENT_INTRO,
    )


@app.get("/api/anatomy", response_model=PlatformAnatomy)
def get_anatomy(level: int = Level) -> PlatformAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/incident", response_model=IncidentResponse)
def get_incident(level: int = Level) -> IncidentResponse:
    return leveled(incident_response(), level)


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
