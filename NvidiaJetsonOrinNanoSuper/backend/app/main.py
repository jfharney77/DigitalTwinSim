"""FastAPI app: serves the Jetson Orin Nano Super map, the power-mode trace,
catalog, use cases, and narrated tour. All content is static data + a pure
engine — no state."""

from __future__ import annotations

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, MODE_INTRO, MODE_INTRO_TITLE
from .catalog import CATALOG
from .engine import MEMORY_TOTAL_GB, MODES, THROTTLE_TRIP_C, simulate
from .leveling import leveled, leveled_all
from .models import CatalogCategory, KitAnatomy, PowerModeResponse, UseCase
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="NVIDIA Jetson Orin Nano Super Inside",
    frontend_port=5269,
)


@app.get("/api/anatomy", response_model=KitAnatomy)
def get_anatomy(level: int = Level) -> KitAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/powermode", response_model=PowerModeResponse)
def get_powermode(level: int = Level) -> PowerModeResponse:
    return leveled(
        PowerModeResponse(
            trace=simulate(),
            viz=VIZ,
            modes=MODES,
            memory_total_gb=MEMORY_TOTAL_GB,
            throttle_trip_c=THROTTLE_TRIP_C,
            intro_title=MODE_INTRO_TITLE,
            intro=MODE_INTRO,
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
