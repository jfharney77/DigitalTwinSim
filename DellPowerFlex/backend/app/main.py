"""FastAPI app: serves the PowerFlex pool map, cluster trace, catalog, and
use cases, and narrated tour. All content is static data + a pure engine — no state."""

from __future__ import annotations

from typing import Literal

from fastapi import HTTPException, Query

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY
from .catalog import CATALOG
from .engine import simulate
from .leveling import leveled, leveled_all
from .models import (
    CatalogCategory,
    ClusterAnatomy,
    ClusterResponse,
    ProtectionResponse,
    Scenario,
    UseCase,
)
from .protection import COMPARE_NODES, response as protection_response
from .secondnode import SCENARIOS, capacity_for, simulate_second_node
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="Dell PowerFlex Inside",
    frontend_port=5189,
)


@app.get("/api/anatomy", response_model=ClusterAnatomy)
def get_anatomy(level: int = Level) -> ClusterAnatomy:
    return leveled(ANATOMY, level)


# ``node-loss`` is the default: it answers exactly what /api/cluster answered
# before scenarios existed. (The decorator stays on one line:
# scripts/gen_components.py finds the trace route by scanning for it.)
@app.get("/api/cluster", response_model=ClusterResponse)
def get_cluster(
    level: int = Level,
    scenario: str = Query("node-loss", description="node-loss (default) or second-node"),
    fill: Literal["70", "90"] = Query(
        "90", description="second-node only: percent of usable capacity written"),
) -> ClusterResponse:
    if scenario not in {s.id for s in SCENARIOS}:
        raise HTTPException(
            status_code=404, detail=f"unknown scenario {scenario!r}; see /api/scenarios")
    if scenario == "second-node":
        return leveled(ClusterResponse(
            viz=VIZ, trace=simulate_second_node(int(fill)),
            capacity=capacity_for(int(fill))), level)
    return leveled(ClusterResponse(viz=VIZ, trace=simulate()), level)


@app.get("/api/scenarios", response_model=list[Scenario])
def get_scenarios(level: int = Level) -> list[Scenario]:
    return leveled_all(SCENARIOS, level)


@app.get("/api/protection", response_model=ProtectionResponse)
def get_protection(nodes: int = Query(COMPARE_NODES, ge=3, le=128)) -> ProtectionResponse:
    """One node failure under mirroring, 2+2 and 8+2 at ``nodes`` (DCI-114):
    usable share, bytes read, rebuild time, failures to loss and the odds of
    loss during the rebuild. A scheme below its minimum is refused in its
    row, quoting Dell."""
    return protection_response(nodes)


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
    the clock and drives the existing trace cursor."""
    return leveled(TOUR_RESPONSE, level)
