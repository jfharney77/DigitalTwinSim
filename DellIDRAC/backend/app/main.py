"""FastAPI app: serves the iDRAC9 subsystem map, bring-up trace, capability
catalog, management use cases, and narrated tour. All content is static data + a pure engine
— no state."""

from __future__ import annotations

from fastapi import HTTPException, Query

from twinkit.api import Level, make_app
from twinkit.tour import TourResponse

from .anatomy import ANATOMY
from .catalog import CATALOG
from .engine import simulate_scenario
from .leveling import leveled, leveled_all
from .memhistory import model as memfault_model
from .powercap import powercap
from .predictive import prognosis
from .telemetry import telemetry
from .models import (
    BringUpResponse,
    CatalogCategory,
    PowerCapRequest,
    PowerCapResponse,
    ScenarioInfo,
    SubsystemMap,
    TelemetryRequest,
    TelemetryResponse,
    UseCase,
)
from .scenarios import DEFAULT_SCENARIO, SCENARIOS
from .tour import TOUR_RESPONSE
from .viz import VIZ, VIZ_MEMORY, VIZ_PREDICTIVE
from .usecases import USE_CASES

app = make_app(
    title="iDRAC9 Inside",
    frontend_port=5177,
)


@app.get("/api/anatomy", response_model=SubsystemMap)
def get_anatomy(level: int = Level) -> SubsystemMap:
    return leveled(ANATOMY, level)


# The failure-scenario fields on BringUpState default to None and the
# bring-up trace never sets them; dropping None keeps the happy path's wire
# format exactly what it was before scenarios existed.
# (One line on purpose: scripts/gen_components.py finds the trace route by
# scanning for the decorator and its response model on the same line.)
@app.get("/api/bringup", response_model=BringUpResponse, response_model_exclude_none=True)  # noqa: E501
def get_bringup(
    level: int = Level,
    scenario: str = Query(DEFAULT_SCENARIO),
) -> dict:
    """The trace. ``?scenario=firmware-update-rollback`` serves the failure
    scenario, ``?scenario=predictive-failure`` the sixty days of wear and
    ``?scenario=memory-ce-history`` twelve weeks of correctable memory errors;
    without it this is the bring-up, as it always was."""
    try:
        trace = simulate_scenario(scenario)
    except KeyError:
        raise HTTPException(404, f"unknown scenario {scenario!r}") from None
    # Returned as the already-dumped dict (None fields dropped) so the static
    # snapshot builder, which calls this function directly, writes exactly what
    # FastAPI's response_model_exclude_none path serves. See docs/STATIC_HOSTING.md.
    if scenario == "predictive-failure":
        # The chart's fixed facts (limits, alert and swap days, the days the
        # parts fail in the other branch) ride beside the trace.
        response = BringUpResponse(trace=trace, viz=VIZ_PREDICTIVE, prognosis=prognosis())
    elif scenario == "memory-ce-history":
        # The model's fixed facts (mode table, parameters and their sources)
        # ride beside the trace, as the prognosis does for predictive-failure.
        response = BringUpResponse(trace=trace, viz=VIZ_MEMORY, memfault=memfault_model())
    else:
        response = BringUpResponse(trace=trace, viz=VIZ)
    return leveled(response, level).model_dump(
        mode="json", by_alias=True, exclude_none=True
    )


# A power cap on the host (TI-050). GET takes the inputs as a query; the page
# POSTs the same ones, because the hosted site can only answer arbitrary GET
# queries from snapshots and runs a POST in the browser (docs/STATIC_HOSTING.md).
@app.get("/api/powercap", response_model=PowerCapResponse)
def get_powercap(
    level: int = Level,
    cap: int = Query(300, ge=100, le=2000),
    load: int = Query(100, ge=0, le=100),
    servers: int = Query(20, ge=1, le=200),
    circuitW: int = Query(6600, ge=500, le=200000),  # noqa: N803 - the wire name
) -> PowerCapResponse:
    request = PowerCapRequest(
        cap=cap, load=load, servers=servers, circuit_w=circuitW, level=level
    )
    return leveled(powercap(request), level)


@app.post("/api/powercap", response_model=PowerCapResponse)
def post_powercap(request: PowerCapRequest) -> PowerCapResponse:
    return leveled(powercap(request), request.level)


# What a telemetry reporting interval costs (DCI-284). One GET: the page
# fetches the defaults once and moves its two sliders with the same arithmetic
# in the browser (frontend/src/telemetry.ts, pinned to this model by a fixture),
# so the hosted site needs nothing but the snapshot.
@app.get("/api/telemetry", response_model=TelemetryResponse)
def get_telemetry(
    level: int = Level,
    interval: int = Query(10, ge=1, le=300),
    fleet: int = Query(1000, ge=1, le=100000),
    poll: int | None = Query(None, ge=1, le=300),
) -> TelemetryResponse:
    request = TelemetryRequest(interval=interval, fleet=fleet, poll=poll, level=level)
    return leveled(telemetry(request), level)


@app.get("/api/scenarios", response_model=list[ScenarioInfo])
def get_scenarios(level: int = Level) -> list[ScenarioInfo]:
    """The traces this twin can play, with each one's sources."""
    return leveled_all(SCENARIOS, level)


@app.get("/api/catalog", response_model=list[CatalogCategory])
def get_catalog(level: int = Level) -> list[CatalogCategory]:
    return leveled_all(CATALOG, level)


@app.get("/api/usecases", response_model=list[UseCase])
def get_usecases(level: int = Level) -> list[UseCase]:
    return leveled_all(USE_CASES, level)


@app.get("/api/tour", response_model=TourResponse)
def get_tour(level: int = Level) -> TourResponse:
    """The narrated tour: steps, the block-to-layer map, and the map bounds.

    Pure data built once at import (``app/tour.py``); the frontend player owns
    the clock."""
    return leveled(TOUR_RESPONSE, level)
