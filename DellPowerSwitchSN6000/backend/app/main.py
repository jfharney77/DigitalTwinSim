"""FastAPI app: serves the SN6000 fabric map, fabric trace, catalog, and
use cases, and narrated tour. All content is static data + a pure engine — no state."""

from __future__ import annotations

from typing import Literal

from fastapi import HTTPException, Query

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY
from .catalog import CATALOG
from .leveling import leveled, leveled_all
from .models import (
    CatalogCategory,
    FabricAnatomy,
    FabricResponse,
    LinkForecastResponse,
    LinkLoadsResponse,
    Scenario,
    SprayResponse,
    UseCase,
)
from .linkforecast import link_forecast
from .linkloads import link_loads
from .reorder import spray
from .scenarios import HEALTHY, PAUSE_STORM, SCENARIOS, TRACES, simulate_pause_storm
from .tour import TOUR_RESPONSE
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="PowerSwitch SN6000 Inside",
    frontend_port=5185,
)


@app.get("/api/anatomy", response_model=FabricAnatomy)
def get_anatomy(level: int = Level) -> FabricAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/fabric", response_model=FabricResponse)
def get_fabric(
    level: int = Level,
    scenario: str = Query(HEALTHY, description="A scenario id from /api/scenarios"),
    watchdog: Literal["on", "off"] = Query(
        "on", description="pause-storm only: whether the PFC watchdog is enabled"
    ),
) -> FabricResponse:
    """The fabric trace. Without ``?scenario=`` this is the healthy bring-up,
    exactly as before; ``?scenario=gray-link`` and ``?scenario=pause-storm``
    are the failure traces, and ``&watchdog=off`` ends the storm stopped."""
    produce = TRACES.get(scenario)
    if produce is None:
        raise HTTPException(
            status_code=404,
            detail=f"unknown scenario {scenario!r}; see /api/scenarios",
        )
    if scenario == PAUSE_STORM and watchdog == "off":
        trace = simulate_pause_storm(watchdog=False)
    else:
        trace = produce()
    return leveled(FabricResponse(trace=trace, scenario=scenario, viz=VIZ), level)


@app.get("/api/scenarios", response_model=list[Scenario])
def get_scenarios(level: int = Level) -> list[Scenario]:
    """The selectable traces, healthy first, each failure with its sources."""
    return leveled_all(SCENARIOS, level)


@app.get("/api/linkloads", response_model=LinkLoadsResponse)
def get_linkloads(level: int = Level) -> LinkLoadsResponse:
    """Load on each drawn uplink of the healthy trace, step by step, and the
    uplinks PFC pauses (DCI-291). Illustrative, and closed on the trace."""
    return leveled(link_loads(), level)


@app.get("/api/linkforecast", response_model=LinkForecastResponse)
def get_linkforecast(level: int = Level) -> LinkForecastResponse:
    """The gray link's margin over the 20 days before its trace (DCI-033):
    hourly estimates from the FEC histogram, a one-week Theil-Sen trend and
    the days left to the drain line, while every counter is green. Beside
    the trace, not in it, so no step number moves. Drift and swing are
    illustrative."""
    return leveled(link_forecast(), level)


@app.get("/api/spray", response_model=SprayResponse)
def get_spray(
    level: int = Level,
    scenario: str = Query(HEALTHY, description="A scenario id from /api/scenarios"),
    policy: Literal["gbn", "sr"] | None = Query(
        None, description="adds one custom case per step: the recovery policy"
    ),
    timeout_us: float = Query(0.0, ge=0.0, le=1000.0, description="custom case: reorder wait, µs"),
    window_max: int = Query(244, ge=1, le=65536, description="custom case: SR window cap, frames"),
    pause_us: float = Query(0.0, ge=0.0, le=41.94, description="custom case: PFC pause, µs"),
    frames: int = Query(256, ge=1, le=1_000_000, description="custom case: frames in a message"),
) -> SprayResponse:
    """What per-packet spraying costs the receiver (DCI-293): the reorder
    timeout each step's loads set, and what it makes a loss cost. The preset
    cases need no parameter; ``policy`` adds one case with the given values."""
    if scenario not in TRACES:
        raise HTTPException(
            status_code=404,
            detail=f"unknown scenario {scenario!r}; see /api/scenarios",
        )
    custom = None
    if policy is not None:
        custom = {
            "policy": policy, "timeout_us": timeout_us, "window_max": window_max,
            "pause_us": pause_us, "frames": frames,
        }
    return leveled(spray(scenario, custom), level)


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
