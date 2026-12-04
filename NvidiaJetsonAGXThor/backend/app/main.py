"""FastAPI app: serves the Jetson AGX Thor robot-and-module map, the control
loop trace, catalog, use cases, and narrated tour. All content is static data
+ a pure engine — no state."""

from __future__ import annotations

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, LOOP_INTRO, LOOP_INTRO_TITLE
from .catalog import CATALOG
from .engine import arithmetic, simulate
from .leveling import leveled, leveled_all
from .models import CatalogCategory, LoopResponse, RobotAnatomy, UseCase
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="NVIDIA Jetson AGX Thor Inside",
    frontend_port=5268,
)


@app.get("/api/anatomy", response_model=RobotAnatomy)
def get_anatomy(level: int = Level) -> RobotAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/loop", response_model=LoopResponse)
def get_loop(level: int = Level) -> LoopResponse:
    return leveled(
        LoopResponse(
            trace=simulate(),
            viz=VIZ,
            arithmetic=arithmetic(),
            intro_title=LOOP_INTRO_TITLE,
            intro=LOOP_INTRO,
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
