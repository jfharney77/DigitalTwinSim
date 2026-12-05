"""FastAPI app: serves the G-SYNC signal-chain map, the frame trace, catalog,
use cases, and narrated tour. All content is static data + a pure engine — no
state."""

from __future__ import annotations

from fastapi import HTTPException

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
    ScenarioFramesResponse,
    ScenarioInfo,
    UseCase,
)
from .scenarios import (
    ALL_FRAMES as SCENARIO_FRAMES,
    DEFAULT_ID,
    SCENARIO,
    SCENARIO_ID,
    SCENARIOS,
    simulate_below_the_floor,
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


def scenario_response() -> ScenarioFramesResponse:
    """The below-the-floor trace in the happy path's shape, with the
    fixed-refresh table recomputed over the scenario's own frames."""
    base = frames_response()
    return ScenarioFramesResponse(
        **{
            **{name: getattr(base, name) for name in FramesResponse.model_fields},
            "trace": simulate_below_the_floor(),
            "fixed_refresh_table": [
                FixedRefreshRow(**row) for row in fixed_refresh_table(SCENARIO_FRAMES)
            ],
        },
        scenario=SCENARIO,
    )


@app.get("/api/frames", response_model=FramesResponse | ScenarioFramesResponse)
def get_frames(
    level: int = Level, scenario: str = DEFAULT_ID
) -> FramesResponse | ScenarioFramesResponse:
    """The trace. With no ``scenario`` (or ``frames``) this is the stretch
    of play exactly as before; ``?scenario=below-the-floor`` serves the
    failure trace."""
    if scenario == DEFAULT_ID:
        return leveled(frames_response(), level)
    if scenario == SCENARIO_ID:
        return leveled(scenario_response(), level)
    raise HTTPException(
        status_code=404,
        detail=f"unknown scenario {scenario!r}; see /api/scenarios",
    )


@app.get("/api/scenarios", response_model=list[ScenarioInfo])
def get_scenarios(level: int = Level) -> list[ScenarioInfo]:
    """The traces this twin can play: the stretch of play and its failure."""
    return leveled_all(SCENARIOS, level)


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
