"""FastAPI app: serves the U5226KW desk map, the desk trace, catalog, use
cases, and narrated tour. All content is static data + a pure engine — no state."""

from __future__ import annotations

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, DESK_INTRO, DESK_INTRO_TITLE
from .catalog import CATALOG
from .engine import (
    MAX_WALL_W,
    PANEL_HEIGHT_PX,
    PANEL_PIXELS,
    PANEL_WIDTH_PX,
    PD_WATTS,
    REFRESH_HZ,
    layout_table,
    simulate,
)
from .leveling import leveled, leveled_all
from .models import CatalogCategory, DeskAnatomy, DeskResponse, UseCase
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="Dell UltraSharp 52 Thunderbolt Hub Monitor Inside",
    frontend_port=5262,
)


@app.get("/api/anatomy", response_model=DeskAnatomy)
def get_anatomy(level: int = Level) -> DeskAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/desk", response_model=DeskResponse)
def get_desk(level: int = Level) -> DeskResponse:
    return leveled(
        DeskResponse(
            trace=simulate(),
            viz=VIZ,
            panel_width_px=PANEL_WIDTH_PX,
            panel_height_px=PANEL_HEIGHT_PX,
            panel_pixels=PANEL_PIXELS,
            refresh_hz=REFRESH_HZ,
            pd_watts=PD_WATTS,
            max_wall_watts=MAX_WALL_W,
            layouts=layout_table(),
            intro_title=DESK_INTRO_TITLE,
            intro=DESK_INTRO,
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
