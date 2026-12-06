"""FastAPI app: serves the PowerScale F910 map, the expansion trace and its
one-node counterfactual, the catalog, use cases and tour. All content is
static data plus a pure engine; there is no state."""

from __future__ import annotations

from fastapi import HTTPException

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY
from .catalog import CATALOG
from .engine import simulate, simulate_single_node
from .leveling import leveled, leveled_all
from .models import (
    CatalogCategory,
    ClusterAnatomy,
    ExpandResponse,
    ScenarioInfo,
    UseCase,
)
from .scenarios import DEFAULT, DEFAULT_ID, SCENARIOS, SINGLE_NODE, SINGLE_NODE_ID
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="Dell PowerScale F910",
    frontend_port=5289,
)


@app.get("/api/anatomy", response_model=ClusterAnatomy)
def get_anatomy(level: int = Level) -> ClusterAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/expand", response_model=ExpandResponse)
def get_expand(level: int = Level, scenario: str = DEFAULT_ID) -> ExpandResponse:
    """The trace. With no ``scenario`` (or ``three-nodes``) this is the
    expansion; ``?scenario=single-node`` is the counterfactual in which one
    F910 arrives and cannot form a pool."""
    if scenario == DEFAULT_ID:
        return leveled(ExpandResponse(scenario=DEFAULT, trace=simulate(), viz=VIZ), level)
    if scenario == SINGLE_NODE_ID:
        return leveled(
            ExpandResponse(scenario=SINGLE_NODE, trace=simulate_single_node(), viz=VIZ),
            level,
        )
    raise HTTPException(
        status_code=404,
        detail=f"unknown scenario {scenario!r}; see /api/scenarios",
    )


@app.get("/api/scenarios", response_model=list[ScenarioInfo])
def get_scenarios(level: int = Level) -> list[ScenarioInfo]:
    """The traces this twin can play."""
    return leveled_all(SCENARIOS, level)


@app.get("/api/catalog", response_model=list[CatalogCategory])
def get_catalog(level: int = Level) -> list[CatalogCategory]:
    return leveled_all(CATALOG, level)


@app.get("/api/usecases", response_model=list[UseCase])
def get_usecases(level: int = Level) -> list[UseCase]:
    return leveled_all(USE_CASES, level)


@app.get("/api/tour", response_model=TourResponse)
def get_tour(level: int = Level) -> TourResponse:
    return leveled(TOUR_RESPONSE, level)
