"""FastAPI app: serves the ED-DCX7 fabric map, fabric trace, catalog, use
cases, and narrated tour. All content is static data + a pure engine — no state."""

from __future__ import annotations

from typing import Literal

from fastapi import Query
from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY, FABRIC_INTRO, FABRIC_INTRO_TITLE
from .catalog import CATALOG
from .credits_trace import model_info
from .engine import ZONE_LIST, simulate
from .leveling import leveled, leveled_all
from .logins import RUNGS_RESPONSE
from .models import (
    CatalogCategory,
    FabricAnatomy,
    FabricResponse,
    RscnModel,
    RungsResponse,
    SlowDrainResponse,
    UseCase,
    ZoningPlanResponse,
)
from .rscn import ARRAY_PORTS, CHASSIS_PORTS, DEFAULT_HOSTS, rscn_model
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import viz_for
from .zoning import plan

app = make_app(
    title="Connectrix ED-DCX7 Director",
    frontend_port=5232,
)


@app.get("/api/anatomy", response_model=FabricAnatomy)
def get_anatomy(level: int = Level) -> FabricAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/fabric", response_model=FabricResponse)
def get_fabric(level: int = Level) -> FabricResponse:
    trace = simulate()
    return leveled(
        FabricResponse(
            trace=trace,
            viz=viz_for(trace),
            zones=ZONE_LIST,
            intro_title=FABRIC_INTRO_TITLE,
            intro=FABRIC_INTRO,
        ),
        level,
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


@app.get("/api/slowdrain", response_model=SlowDrainResponse)
def get_slowdrain(
    scenario: Literal["slow", "stuck"] = "slow", level: int = Level
) -> SlowDrainResponse:
    """The trace under the credit-flow model (DCI-148): the victim's rate from
    buffer-to-buffer credits, the remedy table, per-port transmit-credit-zero
    and, with ``scenario=stuck``, hold-time discards. ``/api/fabric`` keeps
    the constant model, unchanged."""
    return leveled(
        SlowDrainResponse(
            trace=simulate(slowdrain_model="credits", scenario=scenario),
            model=model_info(scenario),
        ),
        level,
    )


@app.get("/api/zoning", response_model=ZoningPlanResponse)
def get_zoning(
    style: Literal[
        "today", "one-zone", "single-initiator", "single-initiator-single-target", "peer"
    ] = "today",
    hosts: int = Query(3, ge=1, le=128),
    targets: int = Query(2, ge=1, le=8),
    level: int = Level,
) -> ZoningPlanResponse:
    """The zoning planner (TI-056): what a style permits and whom a port flap
    notifies. ``today`` is the trace's zone set and ignores the size."""
    return leveled(plan(style, hosts, targets), level)


@app.get("/api/rungs", response_model=RungsResponse)
def get_rungs(level: int = Level) -> RungsResponse:
    """Per-device login state for every phase (DCI-321): the ladder rung, the
    illustrative address and each host's directory. ``/api/fabric`` is
    unchanged; the map joins the two by phase."""
    return leveled(RUNGS_RESPONSE, level)


@app.get("/api/rscn", response_model=RscnModel)
def get_rscn(
    storm_hosts: int = Query(DEFAULT_HOSTS, ge=8, le=CHASSIS_PORTS - ARRAY_PORTS),
    level: int = Level,
) -> RscnModel:
    """What each zoning style costs the control plane on a full chassis
    (DCI-324): notifications and directory entries in a boot storm, and
    notifications per link bounce. The query rate behind the drain time is an
    estimate."""
    return leveled(rscn_model(hosts=storm_hosts), level)
