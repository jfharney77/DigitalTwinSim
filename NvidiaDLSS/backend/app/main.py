"""FastAPI app: serves the DLSS pipeline map, the pixel-ledger trace, catalog,
use cases, and narrated tour. All content is static data + a pure engine — no
state."""

from __future__ import annotations

from fastapi import HTTPException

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
    fixed_share_table,
    ladder_table,
    mode_table,
    simulate,
)
from .leveling import leveled, leveled_all
from .models import (
    CatalogCategory,
    FixedShareResponse,
    PacingResponse,
    PipelineAnatomy,
    PixelsResponse,
    ScenarioInfo,
    UseCase,
)
from .pacing import pacing
from .scenarios import (
    DEFAULT_SCENARIO_ID,
    FIXED_SHARE_ID,
    FIXED_SHARE_INFO,
    FIXED_SHARE_SENTENCE,
    SCENARIO_ID,
    SCENARIOS,
    simulate_fixed_share,
    simulate_input_starved,
)
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

#: Built once at import, like the tour: pure data.
LADDER_TABLE = ladder_table()

app = make_app(
    title="NVIDIA DLSS Inside",
    frontend_port=5279,
)


@app.get("/api/anatomy", response_model=PipelineAnatomy)
def get_anatomy(level: int = Level) -> PipelineAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/pixels", response_model=PixelsResponse)
def get_pixels(
    level: int = Level, scenario: str = DEFAULT_SCENARIO_ID
) -> PixelsResponse:
    """The trace. With no ``scenario`` this is the one second of pixels
    exactly as before; ``?scenario=input-starved`` serves the failure trace
    and ``?scenario=fixed-share`` the what-if, run through the same
    ledgers."""
    if scenario == DEFAULT_SCENARIO_ID:
        trace = simulate()
    elif scenario == SCENARIO_ID:
        trace = simulate_input_starved()
    elif scenario == FIXED_SHARE_ID:
        trace = simulate_fixed_share()
    else:
        raise HTTPException(
            status_code=404,
            detail=f"unknown scenario {scenario!r}; see /api/scenarios",
        )
    return leveled(
        PixelsResponse(
            trace=trace,
            viz=VIZ,
            output_width_px=OUTPUT_WIDTH_PX,
            output_height_px=OUTPUT_HEIGHT_PX,
            output_frame_pixels=OUTPUT_FRAME_PIXELS,
            panel_hz=PANEL_HZ,
            panel_pixels_per_second=PANEL_PIXELS_PER_SECOND,
            modes=mode_table(),
            # The ladder assumes the linear render model, so it is not served
            # beside the fixed-share what-if, which changes it.
            multipliers=None if scenario == FIXED_SHARE_ID else LADDER_TABLE,
            intro_title=PIXELS_INTRO_TITLE,
            intro=PIXELS_INTRO,
        ),
        level,
    )


@app.get("/api/scenarios", response_model=list[ScenarioInfo])
def get_scenarios(level: int = Level) -> list[ScenarioInfo]:
    """The traces this twin can play: the happy path and its failure."""
    return leveled_all(SCENARIOS, level)


@app.get("/api/fixedshare", response_model=FixedShareResponse)
def get_fixed_share(level: int = Level) -> FixedShareResponse:
    """The mode comparison with part of the frame cost fixed (illustrative):
    the speedup over native 4K at each share, for the grouped bars."""
    return leveled(
        FixedShareResponse(
            title="Speedup over native 4K, by fixed share",
            note=FIXED_SHARE_SENTENCE,
            basis=FIXED_SHARE_INFO.basis,
            columns=fixed_share_table(),
        ),
        level,
    )


@app.get("/api/pacing", response_model=PacingResponse)
def get_pacing(level: int = Level) -> PacingResponse:
    """The pace step with render times that wobble (DCI-353): a seeded
    simulation beside its closed forms. Estimates; not part of any trace."""
    return leveled(pacing(), level)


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
