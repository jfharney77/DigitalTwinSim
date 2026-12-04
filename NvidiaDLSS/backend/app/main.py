"""FastAPI app: serves the DLSS pipeline map, the pixel-ledger trace, catalog,
use cases, and narrated tour. All content is static data + a pure engine — no
state."""

from __future__ import annotations

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, PIXELS_INTRO, PIXELS_INTRO_TITLE
from .catalog import CATALOG
from .engine import (
    OUTPUT_FRAME_PIXELS,
    OUTPUT_HEIGHT_PX,
    OUTPUT_WIDTH_PX,
    PANEL_HZ,
    PANEL_PIXELS_PER_SECOND,
    mode_table,
    simulate,
)
from .leveling import leveled, leveled_all
from .models import CatalogCategory, PipelineAnatomy, PixelsResponse, UseCase
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="NVIDIA DLSS Inside",
    frontend_port=5279,
)


@app.get("/api/anatomy", response_model=PipelineAnatomy)
def get_anatomy(level: int = Level) -> PipelineAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/pixels", response_model=PixelsResponse)
def get_pixels(level: int = Level) -> PixelsResponse:
    return leveled(
        PixelsResponse(
            trace=simulate(),
            viz=VIZ,
            output_width_px=OUTPUT_WIDTH_PX,
            output_height_px=OUTPUT_HEIGHT_PX,
            output_frame_pixels=OUTPUT_FRAME_PIXELS,
            panel_hz=PANEL_HZ,
            panel_pixels_per_second=PANEL_PIXELS_PER_SECOND,
            modes=mode_table(),
            intro_title=PIXELS_INTRO_TITLE,
            intro=PIXELS_INTRO,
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
