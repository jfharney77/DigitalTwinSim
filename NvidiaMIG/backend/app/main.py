"""FastAPI app: serves the MIG GPU map, slice trace, catalog,
use cases, and narrated tour. All content is static data + a pure engine — no state."""

from __future__ import annotations

from fastapi import HTTPException

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, SLICE_INTRO, SLICE_INTRO_TITLE
from .catalog import CATALOG
from .engine import simulate
from .leveling import leveled, leveled_all
from .models import (
    CatalogCategory,
    GpuAnatomy,
    ScenarioInfo,
    SliceResponse,
    UseCase,
)
from .scenarios import (
    DEFAULT_SCENARIO_ID,
    SCENARIO_ID,
    SCENARIOS,
    simulate_uncontained_error,
)
from .tour import TOUR_RESPONSE
from .viz import VIZ
from .usecases import USE_CASES

app = make_app(
    title="NVIDIA Multi-Instance GPU Inside",
    frontend_port=5282,
)


@app.get("/api/anatomy", response_model=GpuAnatomy)
def get_anatomy(level: int = Level) -> GpuAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/slice", response_model=SliceResponse)
def get_slice(
    level: int = Level, scenario: str = DEFAULT_SCENARIO_ID
) -> SliceResponse:
    """The trace. With no ``scenario`` this is the GPU's story exactly as
    before; ``?scenario=uncontained-memory-error`` serves the failure trace,
    derived by the same code."""
    if scenario == DEFAULT_SCENARIO_ID:
        trace = simulate()
    elif scenario == SCENARIO_ID:
        trace = simulate_uncontained_error()
    else:
        raise HTTPException(
            status_code=404,
            detail=f"unknown scenario {scenario!r}; see /api/scenarios",
        )
    return leveled(
        SliceResponse(
            trace=trace,
            viz=VIZ,
            intro_title=SLICE_INTRO_TITLE,
            intro=SLICE_INTRO,
        ),
        level,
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
