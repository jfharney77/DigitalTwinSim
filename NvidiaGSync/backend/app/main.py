"""FastAPI app: serves the G-SYNC signal-chain map, the frame trace, catalog,
use cases, and narrated tour. All content is static data + a pure engine — no
state."""

from __future__ import annotations

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, FRAMES_INTRO, FRAMES_INTRO_TITLE
from .catalog import CATALOG
from .engine import (
    HOLD_TICKS,
    MAX_REFRESH_HZ,
    MIN_REFRESH_HZ,
    PULSAR_MIN_HZ,
    PULSE_DIVISOR,
    SCAN_TICKS,
    TICKS_PER_SECOND,
    fixed_refresh_table,
    simulate,
)
from .leveling import leveled, leveled_all
from .models import (
    CatalogCategory,
    ChainAnatomy,
    FixedRefreshRow,
    FramesResponse,
    UseCase,
)
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="NVIDIA G-SYNC Inside",
    frontend_port=5278,
)


def frames_response() -> FramesResponse:
    return FramesResponse(
        trace=simulate(),
        viz=VIZ,
        ticks_per_second=TICKS_PER_SECOND,
        max_refresh_hz=MAX_REFRESH_HZ,
        min_refresh_hz=MIN_REFRESH_HZ,
        pulsar_min_hz=PULSAR_MIN_HZ,
        scan_ticks=SCAN_TICKS,
        hold_ticks=HOLD_TICKS,
        pulse_duty_percent=100 // PULSE_DIVISOR,
        fixed_refresh_table=[FixedRefreshRow(**row) for row in fixed_refresh_table()],
        intro_title=FRAMES_INTRO_TITLE,
        intro=FRAMES_INTRO,
    )


@app.get("/api/anatomy", response_model=ChainAnatomy)
def get_anatomy(level: int = Level) -> ChainAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/frames", response_model=FramesResponse)
def get_frames(level: int = Level) -> FramesResponse:
    return leveled(frames_response(), level)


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
