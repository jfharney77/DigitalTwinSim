"""FastAPI app: serves the IGX board anatomy, the frame-and-stop trace,
catalog, use cases, and narrated tour. All content is static data + a pure
engine — no state."""

from __future__ import annotations

from fastapi import HTTPException

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, FRAME_INTRO, FRAME_INTRO_TITLE
from .catalog import CATALOG
from .engine import FRAME_LEDGER, STOP_LEDGER, simulate
from .leveling import leveled, leveled_all
from .models import (
    BoardAnatomy,
    CatalogCategory,
    FrameResponse,
    ScenarioInfo,
    SilentResponse,
    UseCase,
)
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .smcusilent import (
    DEFAULT,
    SCENARIO,
    SCENARIO_ID,
    SCENARIOS,
    SILENT_STOP_LEDGER,
    simulate_smcu_silent,
)
from .viz import SILENT_VIZ, VIZ

app = make_app(
    title="NVIDIA IGX Inside",
    frontend_port=5271,
)


@app.get("/api/anatomy", response_model=BoardAnatomy)
def get_anatomy(level: int = Level) -> BoardAnatomy:
    return leveled(ANATOMY, level)


def frame_response() -> FrameResponse:
    return FrameResponse(
        trace=simulate(),
        viz=VIZ,
        frame_ledger=FRAME_LEDGER,
        stop_ledger=STOP_LEDGER,
        intro_title=FRAME_INTRO_TITLE,
        intro=FRAME_INTRO,
    )


def silent_response() -> SilentResponse:
    return SilentResponse(
        scenario=SCENARIO,
        trace=simulate_smcu_silent(),
        viz=SILENT_VIZ,
        frame_ledger=FRAME_LEDGER,
        stop_ledger=SILENT_STOP_LEDGER,
        intro_title=FRAME_INTRO_TITLE,
        intro=FRAME_INTRO,
    )


@app.get("/api/frame", response_model=FrameResponse | SilentResponse)
def get_frame(
    level: int = Level, scenario: str = DEFAULT.id
) -> FrameResponse | SilentResponse:
    """The trace. With no ``scenario`` this is the happy path exactly as
    before; ``?scenario=safety-mcu-heartbeat-lost`` serves the failure
    trace."""
    if scenario == DEFAULT.id:
        return leveled(frame_response(), level)
    if scenario == SCENARIO_ID:
        return leveled(silent_response(), level)
    raise HTTPException(
        status_code=404,
        detail=f"unknown scenario {scenario!r}; see /api/scenarios",
    )


@app.get("/api/scenarios", response_model=list[ScenarioInfo])
def get_scenarios(level: int = Level) -> list[ScenarioInfo]:
    """The traces this twin can play: the happy path and its failure."""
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
