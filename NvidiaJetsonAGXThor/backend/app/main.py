"""FastAPI app: serves the Jetson AGX Thor robot-and-module map, the control
loop trace, catalog, use cases, and narrated tour. All content is static data
+ a pure engine — no state."""

from __future__ import annotations

from fastapi import HTTPException

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, LOOP_INTRO, LOOP_INTRO_TITLE
from .catalog import CATALOG
from .engine import arithmetic, simulate
from .leveling import leveled, leveled_all
from .models import (
    CatalogCategory,
    LoopResponse,
    OverrunResponse,
    RobotAnatomy,
    ScenarioInfo,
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


@app.get("/api/loop", response_model=LoopResponse | OverrunResponse)
def get_loop(
    level: int = Level, scenario: str = DEFAULT_ID
) -> LoopResponse | OverrunResponse:
    """The trace. With no ``scenario`` (or ``loop``) this is the control
    cycle exactly as before; ``?scenario=loop-overruns`` serves the failure
    trace, whose states carry two extra fields."""
    if scenario == DEFAULT_ID:
        return leveled(loop_response(), level)
    if scenario == SCENARIO_ID:
        return leveled(overrun_response(), level)
    raise HTTPException(
        status_code=404,
        detail=f"unknown scenario {scenario!r}; see /api/scenarios",
    )


@app.get("/api/scenarios", response_model=list[ScenarioInfo])
def get_scenarios(level: int = Level) -> list[ScenarioInfo]:
    """The traces this twin can play: the control cycle and its failure."""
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
