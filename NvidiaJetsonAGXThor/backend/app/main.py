"""FastAPI app: serves the Jetson AGX Thor robot-and-module map, the control
loop trace, catalog, use cases, and narrated tour. All content is static data
+ a pure engine — no state."""

from __future__ import annotations

from fastapi import HTTPException, Query

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, LOOP_INTRO, LOOP_INTRO_TITLE
from .catalog import CATALOG
from .chunking import chunking
from .developer import (
    SCENARIO as DEVELOPER_SCENARIO,
    SCENARIO_ID as DEVELOPER_ID,
    arithmetic as developer_arithmetic,
    simulate_developer_engine,
)
from .engine import arithmetic, simulate
from .leveling import leveled, leveled_all
from .models import (
    CatalogCategory,
    ChunkingResponse,
    LoopResponse,
    OverrunResponse,
    RobotAnatomy,
    ScenarioInfo,
    ScenarioLoopResponse,
    SharingResponse,
    UseCase,
)
from .scenarios import (
    DEFAULT_ID,
    SCENARIO,
    SCENARIO_ID,
    SCENARIOS,
    arithmetic as overrun_arithmetic,
    simulate_loop_overruns,
)
from .sharing import MAX_KERNEL_US, MAX_SHARE_PERMILLE, sharing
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


def loop_response() -> LoopResponse:
    return LoopResponse(
        trace=simulate(),
        viz=VIZ,
        arithmetic=arithmetic(),
        intro_title=LOOP_INTRO_TITLE,
        intro=LOOP_INTRO,
    )


def overrun_response() -> OverrunResponse:
    return OverrunResponse(
        scenario=SCENARIO,
        trace=simulate_loop_overruns(),
        viz=VIZ,
        arithmetic=overrun_arithmetic(),
        intro_title=LOOP_INTRO_TITLE,
        intro=LOOP_INTRO,
    )


def developer_response() -> ScenarioLoopResponse:
    return ScenarioLoopResponse(
        scenario=DEVELOPER_SCENARIO,
        trace=simulate_developer_engine(),
        viz=VIZ,
        arithmetic=developer_arithmetic(),
        intro_title=LOOP_INTRO_TITLE,
        intro=LOOP_INTRO,
    )


@app.get(
    "/api/loop",
    response_model=LoopResponse | OverrunResponse | ScenarioLoopResponse,
)
def get_loop(
    level: int = Level, scenario: str = DEFAULT_ID
) -> LoopResponse | OverrunResponse | ScenarioLoopResponse:
    """The trace. With no ``scenario`` (or ``loop``) this is the control
    cycle on NVIDIA's published figure; ``?scenario=loop-overruns`` serves
    the failure trace, whose states carry two extra fields, and
    ``?scenario=developer-engine`` serves the former default."""
    if scenario == DEFAULT_ID:
        return leveled(loop_response(), level)
    if scenario == DEVELOPER_ID:
        return leveled(developer_response(), level)
    if scenario == SCENARIO_ID:
        return leveled(overrun_response(), level)
    raise HTTPException(
        status_code=404,
        detail=f"unknown scenario {scenario!r}; see /api/scenarios",
    )


@app.get("/api/scenarios", response_model=list[ScenarioInfo])
def get_scenarios(level: int = Level) -> list[ScenarioInfo]:
    """The traces this twin can play: the control cycle, its failure, and
    the former default as a counterfactual."""
    return leveled_all(SCENARIOS, level)


@app.get("/api/chunking", response_model=ChunkingResponse)
def get_chunking(level: int = Level) -> ChunkingResponse:
    """Deadline or buffer (DCI-203): the same loop with the model called
    every h ticks and the last chunk of actions played meanwhile. A separate
    answer: the trace and its counters are untouched."""
    return leveled(chunking(), level)


@app.get("/api/sharing", response_model=SharingResponse)
def get_sharing(
    level: int = Level,
    share: int = Query(0, ge=0, le=MAX_SHARE_PERMILLE),
    kernelMs: float = Query(0.0, ge=0, le=MAX_KERNEL_US / 1000),
    horizon: int = Query(2, ge=1, le=40),
) -> SharingResponse:
    """A second model beside the policy (TI-040). ``share`` is the second
    model's share of the GPU during the call, in permille; ``kernelMs`` the
    length of its uninterruptible kernels; ``horizon`` the execution horizon
    h (a policy call every h ticks). The trace is untouched."""
    return leveled(
        sharing(share, round(kernelMs * 1000), horizon), level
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
