"""FastAPI app: serves the DRIVE Hyperion architecture map, the drive trace,
catalog, use cases, and narrated tour. All content is static data + a pure
engine — no state."""

from __future__ import annotations

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, DRIVE_INTRO, DRIVE_INTRO_TITLE
from .catalog import CATALOG
from .engine import counterfactuals, simulate
from .leveling import leveled, leveled_all
from .models import CatalogCategory, DriveResponse, UseCase, VehicleAnatomy
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="NVIDIA DRIVE Hyperion Inside",
    frontend_port=5270,
)


@app.get("/api/anatomy", response_model=VehicleAnatomy)
def get_anatomy(level: int = Level) -> VehicleAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/drive", response_model=DriveResponse)
def get_drive(level: int = Level) -> DriveResponse:
    return leveled(
        DriveResponse(
            trace=simulate(),
            viz=VIZ,
            intro_title=DRIVE_INTRO_TITLE,
            intro=DRIVE_INTRO,
            counterfactuals=counterfactuals(),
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
