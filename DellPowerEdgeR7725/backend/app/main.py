"""FastAPI app: serves the PowerEdge R7725 anatomy, memory-tiering trace,
catalog, use cases, and narrated tour. All content is static data + a pure
engine — no state."""

from __future__ import annotations

from fastapi import HTTPException

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, MEMORY_INTRO, MEMORY_INTRO_TITLE
from .bandwidth import BANDWIDTH_CURVE
from .catalog import CATALOG
from .engine import simulate
from .leveling import leveled, leveled_all
from .models import CatalogCategory, ServerAnatomy, MemoryResponse, ScenarioInfo, UseCase
from .thermal import AMBIENTS, DEFAULT_SCENARIO, SCENARIOS, simulate_thermal, thermal_summary
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="Dell PowerEdge R7725 Inside",
    frontend_port=5240,
)


@app.get("/api/anatomy", response_model=ServerAnatomy)
def get_anatomy(level: int = Level) -> ServerAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/memory", response_model=MemoryResponse)
def get_memory(level: int = Level, scenario: str = DEFAULT_SCENARIO) -> MemoryResponse:
    """The memory trace. ``?scenario=drives-heat-the-processors-25c`` (or
    ``-35c``) adds a ``thermal`` block to each powered step (DCI-178)."""
    if scenario != DEFAULT_SCENARIO and scenario not in AMBIENTS:
        raise HTTPException(
            status_code=404,
            detail=f"unknown scenario {scenario!r}; see /api/scenarios",
        )
    ambient = AMBIENTS.get(scenario)
    return leveled(
        MemoryResponse(
            trace=simulate() if ambient is None else simulate_thermal(ambient),
            viz=VIZ,
            intro_title=MEMORY_INTRO_TITLE,
            intro=MEMORY_INTRO,
            bandwidth_curve=BANDWIDTH_CURVE,
            thermal_summary=None if ambient is None else thermal_summary(ambient),
        ),
        level,
    )


@app.get("/api/scenarios", response_model=list[ScenarioInfo])
def get_scenarios(level: int = Level) -> list[ScenarioInfo]:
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
