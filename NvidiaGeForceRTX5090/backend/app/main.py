"""FastAPI app: serves the GeForce RTX 5090 anatomy, power trace,
catalog, use cases, and narrated tour. All content is static data + a pure
engine — no state."""

from __future__ import annotations

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, POWER_INTRO, POWER_INTRO_TITLE
from .catalog import CATALOG
from .engine import sense_table, sharing_table, simulate
from .leveling import leveled, leveled_all
from .models import CardAnatomy, CatalogCategory, PowerResponse, UseCase
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="NVIDIA GeForce RTX 5090 Inside",
    frontend_port=5267,
)


@app.get("/api/anatomy", response_model=CardAnatomy)
def get_anatomy(level: int = Level) -> CardAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/power", response_model=PowerResponse)
def get_power(level: int = Level) -> PowerResponse:
    return leveled(
        PowerResponse(
            trace=simulate(),
            viz=VIZ,
            sense_table=sense_table(),
            sharing=sharing_table(),
            intro_title=POWER_INTRO_TITLE,
            intro=POWER_INTRO,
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
