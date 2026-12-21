"""FastAPI app: serves the IR7000 loop anatomy, thermal trace, catalog,
use cases, and narrated tour. All content is static data + a pure engine — no state."""

from __future__ import annotations

from fastapi import HTTPException, Query

from twinkit.api import Level, make_app
from twinkit.ask import mount_ask
from twinkit.tour import TourResponse

from .anatomy import ANATOMY
from .catalog import CATALOG
from .engine import simulate
from .leveling import leveled, leveled_all
from .loadstep import (
    LoadStepResponse,
    TransientResponse,
    loadstep_response,
    transient_response,
)
from .models import CatalogCategory, RackAnatomy, Scenario, ThermalResponse, UseCase
from .pagecopy import PAGE_COPY
from .scenarios import (
    HEALTHY,
    LEAK,
    LEAK_PAGE_COPY,
    LEAK_VIZ,
    ORDERS,
    POWER_FIRST,
    SCENARIOS,
    branch_leak,
)
from .tour import TOUR_RESPONSE
from .transient import CASE_FULL, CASES, DEFAULT_DELAY_S, FEEDFORWARD, STRATEGIES, TELEMETRY_DELAYS_S
from .usecases import USE_CASES
from .viz import VIZ

app = make_app(
    title="IR7000 + PowerCool Inside",
    frontend_port=5182,
)

# Ask the twin a question (future_enhancements/31): off unless
# ANTHROPIC_API_KEY is set. The engine is untouched; twinkit.ask does the work.
mount_ask(
    app,
    twin="DellIR7000",
    content=lambda level: {
        "trace": leveled_all(simulate(), level),
        "anatomy": leveled(ANATOMY, level),
        "catalog": leveled_all(CATALOG, level),
    },
)


@app.get("/api/anatomy", response_model=RackAnatomy)
def get_anatomy(level: int = Level) -> RackAnatomy:
    return leveled(ANATOMY, level)


@app.get("/api/thermal", response_model=ThermalResponse)
def get_thermal(
    level: int = Level,
    scenario: str = Query(HEALTHY, description="A scenario id from /api/scenarios"),
    order: str = Query(POWER_FIRST, description="branch-leak only: power-first or valve-first"),
) -> ThermalResponse:
    """The bring-up trace. ``?scenario=branch-leak`` is a leak under bay 3 at
    full load, answered in one of two orders."""
    if scenario not in (HEALTHY, LEAK):
        raise HTTPException(404, f"unknown scenario {scenario!r}; see /api/scenarios")
    if order not in ORDERS:
        raise HTTPException(404, f"unknown order {order!r}; one of {', '.join(ORDERS)}")
    if scenario == HEALTHY:
        return leveled(ThermalResponse(trace=simulate(), viz=VIZ, page_copy=PAGE_COPY), level)
    return leveled(
        ThermalResponse(trace=branch_leak(order), viz=LEAK_VIZ, page_copy=LEAK_PAGE_COPY),
        level,
    )


@app.get("/api/scenarios", response_model=list[Scenario])
def get_scenarios(level: int = Level) -> list[Scenario]:
    """The selectable traces, healthy first."""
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
    the clock and drives the thermal trace cursor from it."""
    return leveled(TOUR_RESPONSE, level)


@app.get("/api/transient", response_model=TransientResponse)
def get_transient(
    strategy: str = Query(FEEDFORWARD, description="hold, pi-light, pi-full, feedforward or full"),
    telemetry_delay: float = Query(
        DEFAULT_DELAY_S, alias="telemetryDelay",
        description="Seconds before the rack's power reading reaches the pump controller",
    ),
    case: str = Query(CASE_FULL, description="full (60 to 264 kW) or light (60 to 75 kW)"),
) -> TransientResponse:
    """One load step under one pump strategy, a sample a second (DCI-248).
    A model with estimated constants, not Dell's controller: see /api/loadstep."""
    if strategy not in STRATEGIES:
        raise HTTPException(404, f"unknown strategy {strategy!r}; one of {', '.join(STRATEGIES)}")
    if case not in CASES:
        raise HTTPException(404, f"unknown case {case!r}; one of {', '.join(CASES)}")
    if telemetry_delay not in TELEMETRY_DELAYS_S:
        raise HTTPException(
            404,
            f"unknown telemetryDelay {telemetry_delay!r}; one of "
            + ", ".join(f"{d:g}" for d in TELEMETRY_DELAYS_S),
        )
    return transient_response(strategy, telemetry_delay, case)


@app.get("/api/loadstep", response_model=LoadStepResponse)
def get_loadstep(level: int = Level) -> LoadStepResponse:
    """The load-step page: its prose, every constant with where it came from,
    the tuning table and each strategy's summary."""
    return leveled(loadstep_response(), level)
