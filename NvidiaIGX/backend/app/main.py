"""FastAPI app: serves the IGX board anatomy, the frame-and-stop trace,
catalog, use cases, and narrated tour. All content is static data + a pure
engine — no state."""

from __future__ import annotations

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, FRAME_INTRO, FRAME_INTRO_TITLE
from .catalog import CATALOG
from .engine import FRAME_LEDGER, STOP_LEDGER, simulate
from .leveling import leveled, leveled_all
from .models import BoardAnatomy, CatalogCategory, FrameResponse, UseCase
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="NVIDIA IGX Inside",
    frontend_port=5271,
)


@app.get("/api/anatomy", response_model=BoardAnatomy)
def get_anatomy(level: int = Level) -> BoardAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/frame", response_model=FrameResponse)
def get_frame(level: int = Level) -> FrameResponse:
    return leveled(
        FrameResponse(
            trace=simulate(),
            viz=VIZ,
            frame_ledger=FRAME_LEDGER,
            stop_ledger=STOP_LEDGER,
            intro_title=FRAME_INTRO_TITLE,
            intro=FRAME_INTRO,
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
