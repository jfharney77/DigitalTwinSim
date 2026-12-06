"""FastAPI app: serves the NIM container map, the startup trace, catalog,
use cases, and narrated tour. All content is static data + a pure engine —
no state."""

from __future__ import annotations

from fastapi import HTTPException

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, STARTUP_INTRO, STARTUP_INTRO_TITLE
from .catalog import CATALOG
from .context import context_fit
from .engine import HOST_A, HOST_B, ledger, simulate
from .leveling import leveled, leveled_all
from .models import (
    CatalogCategory,
    NoFitResponse,
    ScenarioInfo,
    StackAnatomy,
    StartupResponse,
    UseCase,
)
from .nofit import DEFAULT, HOST_C, SCENARIO, SCENARIO_ID, SCENARIOS, simulate_no_fit
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="NVIDIA NIM Inside",
    frontend_port=5283,
)


@app.get("/api/anatomy", response_model=StackAnatomy)
def get_anatomy(level: int = Level) -> StackAnatomy:
    return leveled(ANATOMY, level)


def startup_response() -> StartupResponse:
    return StartupResponse(
        trace=simulate(),
        context_fit=context_fit((HOST_A, HOST_B)),
        viz=VIZ,
        ledger=ledger(),
        intro_title=STARTUP_INTRO_TITLE,
        intro=STARTUP_INTRO,
    )


def no_fit_response() -> NoFitResponse:
    return NoFitResponse(
        scenario=SCENARIO,
        trace=simulate_no_fit(),
        context_fit=context_fit((HOST_C,)),
        viz=VIZ,
        intro_title=STARTUP_INTRO_TITLE,
        intro=STARTUP_INTRO,
    )


@app.get("/api/startup", response_model=StartupResponse | NoFitResponse)
def get_startup(
    level: int = Level, scenario: str = DEFAULT.id
) -> StartupResponse | NoFitResponse:
    """The trace. With no ``scenario`` this is the happy path exactly as
    before; ``?scenario=no-profile-fits`` serves the failure trace."""
    if scenario == DEFAULT.id:
        return leveled(startup_response(), level)
    if scenario == SCENARIO_ID:
        return leveled(no_fit_response(), level)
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
